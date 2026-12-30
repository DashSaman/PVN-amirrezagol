"""Fifty independent protected clients in a disposable network namespace.
Each file is striped over the same connections in both directions. Each end
writes and reads every byte in a real tmpfs file then releases the processed
ranges. Identical seeded data is regenerated on download and compared with
the original upload digest. The test deliberately excludes disk performance.
"""
import contextlib
import ctypes
import hashlib
import math
import os
from pathlib import Path
import random
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT))
import test_load as lab
from test_load import mesh, exact, clock

PART = 250000
RELEASE = 2000000
GB = 10**9
CLIENTS = int(sys.argv[3])
MODE = sys.argv[4]
HOURS = {'hour50':1,'day50':24}.get(MODE,0)
HOUR = HOURS>0
FILES = [n * GB for n in (1, 10, 50, 10, 1)] * HOURS if HOUR else [CLIENTS * 4_000_000]
LENGTH = sum(FILES) * 2
LIB = ctypes.CDLL(None, use_errno=True)
LIB.fallocate.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_longlong, ctypes.c_longlong]
LIB.fallocate.restype = ctypes.c_int


def need(ok, what):
    if not ok:
        raise AssertionError(what)


def release(fd, offset, size):
    # FALLOC_FL_KEEP_SIZE | FALLOC_FL_PUNCH_HOLE, for this run's tmpfs file only.
    if LIB.fallocate(fd, 3, offset, size):
        raise OSError(ctypes.get_errno(), 'cannot release completed range')


def deadline(total):
    if not HOUR:
        return total / 40e6
    cycles, tail = divmod(total, 4_800_000_000)
    return 120 * cycles + min(tail, 1_800_000_000) / 30e6 + max(0, tail - 1_800_000_000) / 50e6


def transfer(s, fd, i, number, sending, base=0, start=0, progress=None):
    total = FILES[number]
    size = total // CLIENTS
    offset = size * i
    digest = hashlib.sha256()
    rng = random.Random((number + 1) * 100000 + i)
    for pos in range(0, size, PART):
        block = rng.randbytes(PART) if sending else exact(s, PART)
        need(os.pwrite(fd, block, offset + pos) == PART, 'short file write')
        data = os.pread(fd, PART, offset + pos)
        need(data == block, 'file data')
        digest.update(data)
        if sending:
            delay = start + deadline(base + pos * CLIENTS + (i + 1) * PART) - clock()
            if delay > 0:
                time.sleep(delay)
            s.sendall(data)
        if progress is not None:
            progress[i] += PART
        if (pos + PART) % RELEASE == 0:
            release(fd, offset + pos + PART - RELEASE, RELEASE)
    need(os.fstat(fd).st_size == total, 'logical size changed')
    return digest.digest()


def files(stack):
    result = []
    for total in FILES:
        need(total % (RELEASE * CLIENTS) == 0, 'unaligned file')
        f = stack.enter_context(tempfile.TemporaryFile(dir='/dev/shm'))
        os.ftruncate(f.fileno(), total)
        result.append(f.fileno())
    return result


def backend():
    with contextlib.ExitStack() as stack, socket.socket() as listener:
        storage = files(stack)
        seen = set()
        lock = threading.Lock()
        listener.bind(('127.0.0.1', 26118))
        listener.listen(80)
        listener.settimeout(80)
        print('ready', flush=True)

        def serve(s):
            with s:
                s.settimeout(80)
                i = int.from_bytes(exact(s, 2), 'big')
                with lock:
                    need(0 <= i < CLIENTS and i not in seen, 'invalid range')
                    seen.add(i)
                s.sendall(b'K')
                for k, fd in enumerate(storage):
                    digest = transfer(s, fd, i, k, False)
                    s.sendall(digest)
                    base, start = struct.unpack('!Qd', exact(s, 16))
                    back = transfer(s, fd, i, k, True, base, start)
                    need(digest == back, 'regeneration')
                    s.sendall(back)
                need(exact(s, 1) == b'Q', 'end')
                s.sendall(b'K')
                need(not s.recv(1), 'extra data')
                s.shutdown(socket.SHUT_WR)

        with ThreadPoolExecutor(CLIENTS) as pool:
            jobs = [pool.submit(serve, listener.accept()[0]) for _ in range(CLIENTS)]
            for job in jobs:
                job.result()
        listener.settimeout(.2)
        try:
            listener.accept()[0].close()
        except TimeoutError:
            return
        raise AssertionError('unexpected backend connection')


def pss(pid):
    with open(f'/proc/{pid}/smaps_rollup') as src:
        return int(next(l for l in src if l.startswith('Pss:')).split()[1]) / 1024


def p95(values):
    return sorted(values)[math.ceil(.95 * len(values)) - 1]


def throttle(cg):
    fields = dict(l.split() for l in (cg/'cpu.stat').read_text().splitlines())
    return int(fields['throttled_usec']), int(fields['nr_throttled'])


class Samples:
    def __init__(self, jobs, cg, progress, status, out):
        self.jobs, self.cg, self.counts, self.status, self.out = jobs, cg, progress, status, out
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.sample, daemon=True)
        self.rows = []
        self.failure = None

    def snapshot(self):
        return {key: lab.stats(p.pid) for key, p in self.jobs.items()}

    def begin(self):
        self.first = self.prev = self.snapshot()
        self.t0 = throttle(self.cg)
        self.start = self.last = clock()
        self.previous = 0
        self.phase = 'start'
        self.thread.start()

    def sample(self):
        try:
            while not self.stop.wait(2 if HOUR else .5):
                step = len(self.rows)
                values = self.snapshot()
                n = sum(self.counts)
                now = clock()
                delay = now - self.last
                cpu = {k: round((v[0]-self.prev[k][0])*100/delay, 3) for k,v in values.items()}
                rss = {k: round(v[1], 2) for k,v in values.items()}
                row = dict(t=round(now-self.start, 3), phase=self.phase, bytes=n,
                           MBps=round((n-self.previous)/1e6/delay, 3), cpu=cpu, rss=rss,
                           currentMiB=round(int((self.cg/'memory.current').read_text())/2**20, 2))
                if step % (5 if HOUR else 3) == 0:
                    row['pss'] = {k: round(pss(p.pid), 2) for k,p in self.jobs.items()}
                    info = self.status()
                    row.update({k:info[k] for k in ('open','readyStreams','migrations','interrupted')})
                    row['throttle'] = [v-b for v,b in zip(throttle(self.cg), self.t0)]
                    need(info['open'] == CLIENTS and info['interrupted'] == 0, 'clients lost')
                self.rows.append(row)
                self.out.log(row)
                self.prev, self.previous, self.last = values, n, now
        except BaseException as exc:
            self.failure = exc

    def finish(self):
        self.stop.set()
        self.thread.join()
        if self.failure:
            raise self.failure
        last = self.snapshot()
        elapsed = clock() - self.start
        data = {}
        for role in [*self.jobs, 'total']:
            keys = list(self.jobs) if role == 'total' else [role]
            cpu = [sum(row['cpu'][k] for k in keys) for row in self.rows]
            rss = [sum(row['rss'][k] for k in keys) for row in self.rows]
            ps = [sum(row['pss'][k] for k in keys) for row in self.rows if 'pss' in row]
            data[role] = dict(avgPctCore=round(sum(last[k][0]-self.first[k][0] for k in keys)*100/elapsed, 3),
                              p95PctCore=round(p95(cpu), 3), peakPctCore=round(max(cpu), 3),
                              maxRssMiB=round(max(rss), 2), peakPssMiB=round(max(ps), 2),
                              startMiB=round(sum(self.first[k][1] for k in keys), 2),
                              endMiB=round(sum(last[k][1] for k in keys), 2))
        info = [r for r in self.rows if 'open' in r]
        return dict(seconds=round(elapsed, 4), MBps=round(LENGTH / elapsed / 1e6, 3),
                    measurements=data, samples=len(self.rows), statusChecks=len(info),
                    minReady=min(r['readyStreams'] for r in info), minOpen=min(r['open'] for r in info),
                    throttleUsec=throttle(self.cg)[0]-self.t0[0],
                    entryPeakCgroupMiB=round(int((self.cg/'memory.peak').read_text())/2**20, 2),
                    entryEvents=dict((k,int(v)) for k,v in (l.split() for l in (self.cg/'memory.events').read_text().splitlines())))

def drive(top, cg, folder, out):
    dest = top.child('service', [sys.executable, '-I','-B', __file__, ROOT, 'backend', str(CLIENTS), sys.argv[4]])
    for name in top.hosts:
        top.spawn(name,folder)
    panel, api, reauth = lab.launch(top, folder, cg)
    logged_in=clock()
    api('ha-bind', port=23570, targets=['mesh-1','mesh-2'], confirmed=True, revision='new',
        options={'protected':True,'mirror':False})

    def status():
        nonlocal logged_in
        if clock()-logged_in>7*3600:
            reauth()
            logged_in=clock()
        return api('ha-status')['inputs'][0]

    def open_one(i):
        s = socket.create_connection(('127.0.0.1',23570),timeout=60)
        try:
            s.sendall(i.to_bytes(2,'big'))
            need(exact(s,1)==b'K','session verification')
            return s
        except BaseException:
            s.close()
            raise

    counts = [0]*CLIENTS
    receipt = []
    meter = Samples(dict(entry=panel,**top.jobs),cg,counts,status,out)
    with ThreadPoolExecutor(CLIENTS) as pool, contextlib.ExitStack() as stack:
        storage = files(stack)
        sockets = []
        for j in range(0, CLIENTS, 5):
            for sock in pool.map(open_one,range(j,min(j+5,CLIENTS))):
                sockets.append(stack.enter_context(sock))
        def abort():
            for s in sockets:
                with contextlib.suppress(OSError):
                    s.shutdown(socket.SHUT_RDWR)
        stack.callback(abort)
        mesh.wait(lambda:status()['readyStreams']==CLIENTS,40)
        initial = status()
        need(initial['open']==CLIENTS and initial['interrupted']==0,'readiness')
        if CLIENTS==50:
            with socket.create_connection(('127.0.0.1',23570),timeout=8) as extra:
                try:
                    need(not extra.recv(1),'over capacity')
                except ConnectionResetError:
                    pass
        out.log(dict(start=time.time(),clients=CLIENTS,sizes=FILES,ready=initial['readyStreams']))
        print('READY', CLIENTS, 'connections', flush=True)
        meter.begin()
        try:
            base=0
            for number, (size, fd) in enumerate(zip(FILES,storage)):
                row=dict(size=size)
                for sending in (True,False):
                    name='up' if sending else 'down'
                    meter.phase=f'{number+1}-{name}'
                    t=clock()
                    def run(i, sending=sending, fd=fd, number=number, base=base):
                        s=sockets[i]
                        if not sending:
                            s.sendall(struct.pack('!Qd',base,meter.start))
                        digest=transfer(s,fd,i,number,sending,base,meter.start,counts)
                        need(exact(s,32)==digest,'peer digest')
                        return digest
                    results=list(pool.map(run,range(CLIENTS)))
                    if sending:
                        check=results
                    else:
                        need(results==check,'round trip mismatch')
                    elapsed=clock()-t
                    row[name]=dict(seconds=round(elapsed,4),MBps=round(size/1e6/elapsed,3),
                                   rangeDigest=hashlib.sha256(b''.join(results)).hexdigest())
                    base+=size
                    need(sum(counts)==base and not meter.failure,'progress')
                    out.log(dict(phase=meter.phase,elapsed=round(clock()-meter.start,3),done=base,result=row[name]))
                    print(meter.phase,base,row[name]['MBps'],flush=True)
                receipt.append(row)
            result=meter.finish()
        finally:
            meter.stop.set()
            meter.thread.join()
        final=status()
        need(final['open']==CLIENTS,'lost client')
        for s in sockets:
            s.sendall(b'Q')
        for s in sockets:
            need(exact(s,1)==b'K','final echo')
            s.shutdown(socket.SHUT_WR)
            need(not s.recv(1),'extra bytes')
    mesh.wait(lambda:status()['open']==0,30)
    info=status()
    need(dest.wait(10)==0 and info['interrupted']==0,'interrupted')
    need(info['uploaded']==LENGTH//2+CLIENTS*(3+16*len(FILES)),'upload accounting')
    need(info['downloaded']==LENGTH//2+CLIENTS*(2+64*len(FILES)),'download accounting')
    need(len(set(counts))==1 and sum(counts)==LENGTH,'client totals')
    need(not HOUR or result['seconds']>=3600*HOURS,'short test')
    result.update(files=receipt,bytes=LENGTH,clients=CLIENTS,perClient=counts[0],
                  migrations=info['migrations'],interruptions=info['interrupted'],verified=True,
                  mode=sys.argv[4],quota=(cg/'cpu.max').read_text().strip(),
                  bundle=sys.argv[5],delayMs=int(sys.argv[6]))
    api('logout')
    out.finish(result)


def main():
    os.umask(0o077)
    need(ROOT.parent==Path('/tmp') and (ROOT/'pvn-lab-only').is_file(), 'disposable lab')
    need(os.stat('/proc/self/ns/net').st_ino!=os.stat('/proc/1/ns/net').st_ino,'unshare')
    need(MODE in ('pilot','hour50','day50','switch50'),'mode')
    need(not sys.flags.optimize and CLIENTS in (6,12,24,50) and (MODE=='pilot' or CLIENTS==50), 'invalid mode')
    need(shutil.disk_usage('/dev/shm').free>2**30,'tmpfs space')
    if sys.argv[2]=='backend':
        return backend()
    delay=int(sys.argv[6])
    need(0<=delay<=200,'delay')
    out=lab.Output(Path(sys.argv[2]))
    top=lab.Isolated()
    cg=Path(tempfile.mkdtemp(prefix='pvn-load-',dir='/sys/fs/cgroup'))
    try:
        top.build()
        need(not subprocess.check_output(['ip','route','show','default']),'no external route')
        for edge in ('edge-1','edge-2'):
            mesh.cmd(*top.in_net(edge),'tc','qdisc','add','dev','private0','root',
                     'netem','delay',str(delay)+'ms','limit','8000')
        folder=ROOT/'mesh'
        mesh.cmd(sys.executable,'-I','-B',ROOT/'Setup/protect.py','mesh',folder,'--controller','10.201.0.1',
                 '--origin','10.201.0.6','--country','DE','--port','26117','--service','26118',
                 '--edge-port','26119','--relay-port','26120',
                 '--lane','10.201.0.2,10.201.0.4','--lane','10.201.0.3,10.201.0.5')
        if MODE=='switch50':
            import test_stress_switch
            test_stress_switch.run(top,cg,folder,out)
        else:
            drive(top,cg,folder,out)
    finally:
        top.close()
        for _ in range(50):
            if not (cg/'cgroup.procs').read_text().strip():
                break
            time.sleep(.1)
        cg.rmdir()


if __name__=='__main__':
    main()
