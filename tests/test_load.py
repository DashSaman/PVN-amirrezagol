"""Linux-only protected TCP load test. One fresh network namespace, no outside routes.

Usage in a DISPOSABLE lab only: unshare -n -- python3 -I -B test_load.py
  EXTRACTED_LAB_ROOT NEW_REPORT_PATH [baseline|hour|idle|mirror|unpaced|crowd|crowd-hour] [EDGE_DELAY_MS].
The root must be a temporary copy with a complete Setup, vendor and verified
Signed tree, without any real configuration, credentials or other users.
"""
import contextlib,hashlib,json,os,secrets,shutil,socket,struct,subprocess as sp,sys,tempfile,threading,time
from pathlib import Path
import urllib.request as url
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(ROOT/'Setup'),str(ROOT/'vendor'),str(Path(__file__).resolve().parent)]
import test_mesh as mesh
import protect
from nacl import pwhash

BLOCK=262144
BLANK=bytes(BLOCK)
GB=10**9
clock=time.monotonic
def exact(s,n):
    buf=bytearray()
    while len(buf)<n:
        v=s.recv(n-len(buf))
        if not v:raise EOFError('load stream ended')
        buf+=v
    return bytes(buf)

def pace(start,amount,rate):
    if rate:
        left=amount/(rate*1e6)-(clock()-start)
        if left>0:time.sleep(left)

def upload(s,f,n,rate,progress=None):
    f.seek(0)
    digest=hashlib.sha256()
    start=clock()
    off=0
    while off<n:
        data=f.read(min(BLOCK,n-off))
        if not data:raise EOFError('truncated source')
        digest.update(data)
        off+=len(data)
        pace(start,off,rate)
        s.sendall(data)
        if progress:progress(off)
    if f.read(1):raise ValueError('long source')
    return digest.digest()

def receive(s,f,n,progress=None):
    digest=hashlib.sha256()
    off=0
    while off<n:
        data=exact(s,min(BLOCK,n-off))
        digest.update(data)
        if f:
            if data==BLANK:f.seek(len(data),os.SEEK_CUR)
            else:f.write(data)
        off+=len(data)
        if progress:progress(off)
    if f:
        f.truncate(n)
        f.flush()
        if os.fstat(f.fileno()).st_size!=n:raise AssertionError('file size')
    return digest.digest()

def backend():
    with socket.socket() as l:
        l.bind(('127.0.0.1',26118))
        l.listen()
        print('ready',flush=True)
        s,_=l.accept()
        with s:
            s.settimeout(45)
            while True:
                n,rate=struct.unpack('!QI',exact(s,12))
                if not n:break
                if n>50*GB or rate>1000:raise ValueError('lab bounds')
                with tempfile.TemporaryFile(dir='/dev/shm') as dest:
                    digest=receive(s,dest,n)
                    s.sendall(digest)
                    if exact(s,1)!=b'G':raise ValueError('synchronization')
                    returned=upload(s,dest,n,rate)
                    if returned!=digest:raise ValueError('stored upload changed')
                    s.sendall(returned)
            s.shutdown(socket.SHUT_WR)
        l.settimeout(.18)
        try:l.accept()
        except TimeoutError:return
        raise AssertionError('unexpected second backend socket')

def stats(pid):
    cpu=Path('/proc',str(pid),'stat').read_text().split()
    rss=Path('/proc',str(pid),'status').read_text().splitlines()
    kb={l.split(':')[0]:int(l.split()[1]) for l in rss if l.startswith(('VmRSS:','VmHWM:'))}
    return ((int(cpu[13])+int(cpu[14]))/os.sysconf('SC_CLK_TCK'),kb['VmRSS']/1024,kb['VmHWM']/1024)

class Meter:
    def __init__(self,jobs,output,cgroup):
        self.jobs=jobs
        self.output=output
        self.cg=cgroup
        self.stop=threading.Event()
        self.rows=[]
        self.progress=(0,'idle')
        self.thread=threading.Thread(target=self.sample,daemon=True)
        self.error=None
    def point(self):
        return {k:stats(p.pid) for k,p in self.jobs.items()}
    def sample(self):
        try:
            while not self.stop.wait(2):
                new=self.point()
                now=clock()
                n,phase=self.progress
                elapsed=now-self.last
                cpu={k:round((v[0]-self.prev[k][0])*100/elapsed,2) for k,v in new.items()}
                rss={k:round(v[1],2) for k,v in new.items()}
                row=dict(s=round(now-self.start,3),phase=phase,bytes=n,MBps=round((n-self.previous)/1e6/elapsed,2),
                         cpu=cpu,rssMiB=rss)
                self.rows.append(row)
                self.prev=new
                self.previous=n
                self.last=now
                if len(self.rows)%5==0:self.output.log(row)
        except Exception as e:self.error=e
    def begin(self):
        self.first=self.prev=self.point()
        self.start=self.last=clock()
        self.previous=0
        self.thread.start()
    def finish(self):
        self.stop.set()
        self.thread.join()
        if self.error:raise self.error
        last=self.point()
        seconds=clock()-self.start
        out={}
        for k,v in last.items():
            first=self.first[k]
            samples=sorted(row['cpu'][k] for row in self.rows)
            mem=[row['rssMiB'][k] for row in self.rows]
            out[k]=dict(cpuAvgPctCore=round(100*(v[0]-first[0])/seconds,2),
                        p95PctCore=samples[int(.95*len(samples))] if samples else None,
                        maxPctCore=max(samples,default=None),startMiB=round(first[1],2),endMiB=round(v[1],2),
                        sampledMaxMiB=max(mem,default=None),peakIncludingStartupMiB=round(v[2],2))
        return out

CLIENTS=6
def crowd_destination(size):
    def echo(s):
        with s:
            s.settimeout(45)
            count=0
            while data:=s.recv(BLOCK):
                s.sendall(data)
                count+=len(data)
            s.shutdown(socket.SHUT_WR)
            if count!=size:raise AssertionError('short echo')
    with socket.socket() as l,ThreadPoolExecutor(CLIENTS) as pool:
        l.bind(('127.0.0.1',26118))
        l.listen()
        l.settimeout(50)
        print('ready',flush=True)
        jobs=[pool.submit(echo,l.accept()[0]) for _ in range(CLIENTS)]
        for job in jobs:job.result()
        l.settimeout(.18)
        try:l.accept()
        except TimeoutError:return
        raise AssertionError('unexpected backend connection')

def crowd(top,d,cg,output,mode):
    long=mode=='crowd-hour'
    size=12*GB if long else GB
    # In a long run, each one-minute rate applies to up plus down across
    # six clients. 30 cycles of (150 + 250) MB per client and direction.
    phases=[(0,GB//2,30),(GB//2,GB,50)]
    if long:
        phases=[]
        for i in range(30):
            offset=i*400000000
            middle=offset+150000000
            phases.extend([(offset,middle,30),(middle,offset+400000000,50)])
    dest=top.child('service',[sys.executable,'-I','-B',str(Path(__file__).resolve()),ROOT,'crowd-long' if long else 'crowd-dest'])
    for name in top.hosts:top.spawn(name,d)
    panel,api,reauth=launch(top,d,cg)
    api('ha-bind',port=23570,targets=['mesh-1','mesh-2'],confirmed=True,revision='new',
        options={'protected':True,'mirror':False,'maxOpen':CLIENTS})
    def status():return api('ha-status')['inputs'][0]
    meter=Meter(dict(panel=panel,**top.jobs),output,cg)
    counts=[0]*CLIENTS
    def send(i,s):
        digest=hashlib.sha256()
        payload=secrets.token_bytes(BLOCK)
        for start,stop,rate in phases:
            tick=clock()
            while counts[i]<stop:
                data=payload[:min(BLOCK,stop-counts[i])]
                digest.update(data)
                pace(tick,2*(counts[i]-start+len(data)),rate/CLIENTS)
                s.sendall(data)
                counts[i]+=len(data)
                meter.progress=(sum(counts)*2,'echo-'+str(rate))
        s.shutdown(socket.SHUT_WR)
        return digest.digest()
    def read(s):
        digest=receive(s,None,size)
        if s.recv(1):raise AssertionError('surplus echo')
        return digest
    with ThreadPoolExecutor(2*CLIENTS) as pool,contextlib.ExitStack() as stack:
        sockets=[stack.enter_context(socket.create_connection(('127.0.0.1',23570),timeout=45)) for _ in counts]
        def unblock():
            for s in sockets:
                with contextlib.suppress(OSError):s.shutdown(socket.SHUT_RDWR)
        stack.callback(unblock)
        mesh.wait(lambda:status()['readyStreams']==CLIENTS,25)
        with socket.create_connection(('127.0.0.1',23570),timeout=8) as extra:
            try:rejected=not extra.recv(1)
            except ConnectionResetError:rejected=True
            if not rejected:raise AssertionError('seventh stream admitted')
        output.log(dict(begin=time.time(),mode=mode,clients=CLIENTS,simulatedRttMs=2*delay_ms))
        meter.begin()
        try:
            jobs=[(pool.submit(send,i,s),pool.submit(read,s)) for i,s in enumerate(sockets)]
            mesh.wait(lambda:min(counts)>=125000000,180)
            mesh.cmd(*top.in_net('edge-1'),'ip','link','set','private0','down')
            mesh.wait(lambda:status()['migrations']>=CLIENTS,14)
            mesh.cmd(*top.in_net('edge-1'),'ip','link','set','private0','up')
            mesh.wait(lambda:status()['readyStreams']==CLIENTS,30)
            mesh.wait(lambda:min(counts)>=650000000,400)
            mesh.cmd(*top.in_net('relay-2'),'ip','link','set','private0','down')
            mesh.wait(lambda:status()['migrations']>=CLIENTS*2,14)
            mesh.cmd(*top.in_net('relay-2'),'ip','link','set','private0','up')
            for tx,rx in jobs:
                if tx.result()!=rx.result():raise AssertionError('digest')
            usage=meter.finish()
        finally:meter.stop.set()
    duration=clock()-meter.start
    if long:
        if duration<3600:raise AssertionError('short sustained test')
        reauth()
    mesh.wait(lambda:status()['open']==0,20)
    s=status()
    if dest.wait(6) or s['interrupted'] or s['migrations']<CLIENTS*2:raise AssertionError('continuity')
    if s['uploaded']!=size*CLIENTS or s['downloaded']!=size*CLIENTS:raise AssertionError('counts')
    output.finish(dict(mode=mode,clients=CLIENTS,simulatedRttMs=2*delay_ms,verified=True,seconds=round(duration,3),
        bytes=2*size*CLIENTS,MBps=round(2*size*CLIENTS/1e6/duration,3),interruptions=s['interrupted'],migrations=s['migrations'],
        memoryAndCPU=usage,rejectedExtra=rejected,samples=len(meter.rows)))
    api('logout')

class Isolated(mesh.Nodes):
    def start(self,args):
        if args[:3]==['unshare','-n','sleep']:args=args[:3]+['108000']
        return super().start(args)

class Output:
    def __init__(self,path):
        self.path=path
        self.logfile=path.with_suffix('.jsonl').open('x')
    def log(self,data):
        print(json.dumps(data,separators=(',',':')),file=self.logfile,flush=True)
    def finish(self,data):
        self.logfile.close()
        with self.path.open('x') as out:json.dump(data,out,indent=2)
        print(json.dumps(data),flush=True)

def launch(top,folder,cg):
    secret=secrets.token_urlsafe(27)
    vault=dict(user='admin',verifier=pwhash.argon2id.str(secret.encode(),opslimit=pwhash.argon2id.OPSLIMIT_INTERACTIVE,
        memlimit=pwhash.argon2id.MEMLIMIT_INTERACTIVE).decode(),seal=os.urandom(32).hex())
    for name in ['vault','.vault']:
        with (ROOT/name).open('x') as out:json.dump(vault,out)
    (ROOT/'approved.json').write_text('{"edges":[]}')
    state=ROOT/'state'
    state.mkdir()
    protect.install(protect.read_private(folder/'panel.json'),ROOT)
    env=dict(os.environ,CREDENTIALS_DIRECTORY=str(ROOT),STATE_DIRECTORY=str(state))
    for k,v in {'cpu.max':'20000 100000','memory.high':str(160<<20),'memory.max':str(256<<20)}.items():
        (cg/k).write_text(v)
    def budget():
        (cg/'cgroup.procs').write_text(str(os.getpid()))
        os.nice(15)
    p=sp.Popen([sys.executable,'-I','-B',ROOT/'Setup/console.py'],stdin=sp.DEVNULL,
               stdout=sp.PIPE,env=env,preexec_fn=budget)
    top.all.append(p)
    token=''
    def api(op,**kw):
        r=url.Request('http://127.0.0.1:32128/action',data=json.dumps(dict(op=op,**kw)).encode(),
          headers={'Origin':'http://127.0.0.1:32128','Content-Type':'application/json','X-Session':token})
        with url.build_opener(url.ProxyHandler({})).open(r,timeout=20) as res:return json.load(res)
    def started():
        if p.poll() is not None:raise RuntimeError('console failed to start')
        try:
            with socket.create_connection(('127.0.0.1',32128),.2):return True
        except OSError:return False
    mesh.wait(started,18)
    def reauth():
        nonlocal token
        token=api('login',username='admin',password=secret)['session']
    reauth()
    if (cg/'cpu.max').read_text().strip()!='20000 100000':raise RuntimeError('CPU cap')
    return p,api,reauth

def run(top,d,cg,output,mode):
    dest=top.child('service',[sys.executable,'-I','-B',str(Path(__file__).resolve()),ROOT,'backend'])
    for name in top.hosts:top.spawn(name,d)
    panel,api,reauth=launch(top,d,cg)
    jobs={'panel':panel,**top.jobs}
    mirror=mode=='mirror'
    api('ha-bind',port=23570,targets=['mesh-1','mesh-2'],confirmed=True,revision='new',
        options={'protected':True,'mirror':mirror})
    def status():return api('ha-status')['inputs'][0]
    plan=[(1,50),(10,50),(50,50),(10,30),(10,40)] if mode=='hour' else [(.25,0 if mode=='unpaced' else 50)]
    if mode=='idle':plan=[]
    meter=Meter(jobs,output,cg)
    rows=[]
    total=0
    start=time.time()
    with socket.create_connection(('127.0.0.1',23570),timeout=45) as sock:
        mesh.wait(lambda:status()['readyStreams']==1)
        original=sock.getsockname()
        output.log(dict(begin=time.time(),mode=mode,simulatedRttMs=2*delay_ms,quota=(cg/'cpu.max').read_text().strip(),plan=plan))
        meter.begin()
        try:
            if mode=='idle':time.sleep(30)
            for size,rate in plan:
                n=int(size*GB)
                with tempfile.TemporaryFile(dir='/dev/shm') as f:
                    if shutil.disk_usage('/dev/shm').free<900*1024**2:raise RuntimeError('lab storage low')
                    f.truncate(n)
                    for i in range(0,n,128*1024*1024):
                        f.seek(i)
                        f.write(os.urandom(min(n-i,BLOCK)))
                    f.flush()
                    allocation=os.fstat(f.fileno()).st_blocks*512
                    for direction in ['upload','download']:
                        tag=direction+'-'+str(size)
                        def progress(v,total=total,tag=tag):meter.progress=(total+v,tag)
                        progress(0)
                        before=meter.point()
                        tick=clock()
                        if direction=='upload':
                            sock.sendall(struct.pack('!QI',n,rate))
                            digest=upload(sock,f,n,rate,progress)
                        else:
                            sock.sendall(b'G')
                            if receive(sock,None,n,progress)!=digest:raise AssertionError('download digest')
                        if exact(sock,32)!=digest:raise AssertionError('destination digest')
                        duration=clock()-tick
                        after=meter.point()
                        total+=n
                        item=dict(direction=direction,bytes=n,targetMBps=rate,seconds=round(duration,4),
                            MBps=round(n/1e6/duration,3),sha256=digest.hex(),allocation=allocation,
                            cpuPctCore={k:round((v[0]-before[k][0])*100/duration,2) for k,v in after.items()})
                        if original!=sock.getsockname():raise AssertionError('client socket changed')
                        output.log(item)
                        rows.append(item)
            usage=meter.finish()
        finally:meter.stop.set()
        seconds=clock()-meter.start
        sock.sendall(struct.pack('!QI',0,0))
        if sock.recv(1):raise AssertionError('unexpected extra data')
    if dest.wait(6)!=0:raise RuntimeError('backend did not exit')
    if mode=='hour':reauth()
    mesh.wait(lambda:status()['open']==0)
    s=status()
    if s['interrupted'] or s['bytes']!=total+len(plan)*77+12:
        raise AssertionError(('continuity',s['interrupted'],s['bytes'],total))
    if s['uploaded']!=total//2+len(plan)*13+12 or s['downloaded']!=total//2+len(plan)*64:
        raise AssertionError('directional accounting')
    if mode=='hour' and (seconds<3600 or total!=162*GB):raise AssertionError('load duration or volume')
    output.finish(dict(mode=mode,simulatedRttMs=2*delay_ms,unixStart=start,seconds=round(seconds,3),bytes=total,MBps=round(total/seconds/1e6,3),
        oneClientAndBackend=True,interruptions=s['interrupted'],migrations=s['migrations'],samples=len(meter.rows),
        memoryAndCPU=usage,files=rows,cpuBudget=(cg/'cpu.max').read_text().strip(),
        cgroupStats=(cg/'cpu.stat').read_text().splitlines(),panelBytes=s['bytes'],uploaded=s['uploaded'],downloaded=s['downloaded']))
    api('logout')

if __name__=='__main__':
    os.umask(0o077)
    if ROOT.parent!=Path('/tmp') or not (ROOT/'pvn-lab-only').is_file():sys.exit('disposable lab root required')
    if os.stat('/proc/self/ns/net').st_ino==os.stat('/proc/1/ns/net').st_ino:raise RuntimeError('unshare -n required')
    if sys.argv[2] in ('backend','crowd-dest','crowd-long'):
        if sys.argv[2]=='backend':backend()
        else:crowd_destination(12*GB if sys.argv[2]=='crowd-long' else GB)
        sys.exit()
    mode=sys.argv[3]
    delay_ms=int(sys.argv[4]) if len(sys.argv)>4 else 0
    if not 0<=delay_ms<=200:raise ValueError('invalid delay')
    if mode not in ('baseline','idle','hour','mirror','unpaced','crowd','crowd-hour'):raise ValueError('mode')
    d=ROOT/'mesh'
    out=Output(Path(sys.argv[2]))
    top=Isolated()
    cg=Path(tempfile.mkdtemp(prefix='pvn-load-',dir='/sys/fs/cgroup'))
    try:
        top.build()
        if delay_ms:
            for edge in ('edge-1','edge-2'):
                # Only a child veth egress in the freshly created isolated namespace.
                mesh.cmd(*top.in_net(edge),'tc','qdisc','add','dev','private0','root',
                         'netem','delay',str(delay_ms)+'ms','limit','8000')
        mesh.cmd(sys.executable,'-B','-I',ROOT/'Setup/protect.py','mesh',d,'--controller','10.201.0.1',
                '--origin','10.201.0.6','--country','DE','--port','26117','--service','26118',
                '--edge-port','26119','--relay-port','26120',
                '--lane','10.201.0.2,10.201.0.4','--lane','10.201.0.3,10.201.0.5')
        if mode in ('crowd','crowd-hour'):crowd(top,d,cg,out,mode)
        else:run(top,d,cg,out,mode)
    finally:
        top.close()
        cg.rmdir()
