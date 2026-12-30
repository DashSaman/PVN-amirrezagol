"""Fifty active echo clients. Only disrupt the isolated test network."""
import contextlib
import os
from pathlib import Path
import socket
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0,str(ROOT))
import test_load as lab
from test_load import mesh, exact, clock

N = 50
SIZE = 62500


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def isolated():
    need(ROOT.parent==Path('/tmp') and (ROOT/'pvn-lab-only').is_file(), 'lab only')
    need(os.stat('/proc/self/ns/net').st_ino!=os.stat('/proc/1/ns/net').st_ino, 'isolated network required')


def backend():
    isolated()

    def echo(s):
        with s:
            s.settimeout(45)
            while data:=s.recv(131072):
                s.sendall(data)
            s.shutdown(socket.SHUT_WR)

    with socket.socket() as listener, ThreadPoolExecutor(N) as pool:
        listener.bind(('127.0.0.1',26118))
        listener.listen(80)
        listener.settimeout(90)
        print('ready',flush=True)
        jobs=[pool.submit(echo,listener.accept()[0]) for _ in range(N)]
        for job in jobs:
            job.result()
        listener.settimeout(.2)
        try:
            listener.accept()[0].close()
        except TimeoutError:
            return
        raise AssertionError('unexpected new backend')


def percentiles(values):
    data=sorted(values)
    need(data,'no samples')
    return {f'p{p}':round(data[(len(data)*p+99)//100-1],2) for p in (50,95,99,100)}


def run(top,cg,folder,out):
    isolated()
    backend_process=top.child('service',[sys.executable,'-I','-B',__file__,ROOT,'backend'])
    for name in top.hosts:
        top.spawn(name,folder)
    panel,api,_=lab.launch(top,folder,cg)
    api('ha-bind',port=23570,targets=['mesh-1','mesh-2'],confirmed=True,revision='new',
        options={'protected':True,'mirror':False})

    def status():
        return api('ha-status')['inputs'][0]

    def connect(i):
        s=socket.create_connection(('127.0.0.1',23570),timeout=30)
        try:
            s.sendall(bytes([i]))
            need(exact(s,1)==bytes([i]),'hello')
            return s
        except BaseException:
            s.close()
            raise

    events=[]
    samples=[[] for _ in range(N)]
    stopped=threading.Event()
    meter=lab.Meter({'entry':panel},out,cg)
    with ThreadPoolExecutor(N) as pool, contextlib.ExitStack() as stack:
        sockets=[]
        for start in range(0,N,5):
            for s in pool.map(connect,range(start,start+5)):
                sockets.append(stack.enter_context(s))
        stack.callback(stopped.set)
        mesh.wait(lambda:status()['readyStreams']==N,30)
        initial=status()
        need(initial['streams']=={'mesh-1':N},'nonuniform initial route')
        started=clock()
        meter.begin()

        def feed(i):
            s=sockets[i]
            body=os.urandom(SIZE-8)
            count=0
            next_at=started+.003125*i
            while not stopped.is_set():
                if stopped.wait(max(0,next_at-clock())):
                    break
                msg=count.to_bytes(8,'big')+body
                t=clock()
                s.sendall(msg)
                need(exact(s,SIZE)==msg,'corrupt, missing or repeated bytes')
                now=clock()
                samples[i].append((t-started,now-started,1000*(now-t)))
                count+=1
                next_at=max(now,next_at+.15625)
                if i==0:
                    meter.progress=(sum(map(len,samples))*SIZE*2,'bidirectional')
            s.shutdown(socket.SHUT_WR)
            need(not s.recv(1),'end of stream')

        jobs=[pool.submit(feed,i) for i in range(N)]

        def shift(label,step,action,restore):
            before=status()
            need(before['readyStreams']==N and before['migrations']==(step-1)*N,'premature switch')
            t=clock()-started
            action()
            try:
                mesh.wait(lambda:status()['streams']=={'mesh-'+str(1+step%2):N},20)
                changed=clock()-started
                mesh.wait(lambda:all(rs and rs[-1][0]>changed for rs in samples),20)
                recovery=[1000*(next(end for begin,end,_ in rs if begin>=t)-t) for rs in samples]
                info=status()
                need(info['migrations']==N*step and info['open']==N and not info['interrupted'],'unexpected switch')
            finally:
                restore()
            mesh.wait(lambda:status()['readyStreams']==N,55)
            event=dict(fault=label,at=round(t,3),allSwitchedMs=round((changed-t)*1000,2),
                       firstSuccessfulPostFaultEchoMs=percentiles(recovery),
                       bothPathsReadyMs=round((clock()-started-changed)*1000,2))
            events.append(event)
            out.log(event)
            print(label,event,flush=True)

        def drop(percent):
            mesh.cmd(*top.in_net('edge-1'),'tc','qdisc','change','dev','private0','root',
                     'netem','delay',sys.argv[6]+'ms','loss',percent,'limit','8000')

        def die():
            proc=top.jobs['relay-2']
            proc.kill()
            need(proc.wait(timeout=3)==-9,'relay termination')
            proc.stdout.close()

        try:
            mesh.wait(lambda:min(map(len,samples))>=40,30)
            shift('silent-edge-loss',1,lambda:drop('100%'),lambda:drop('0%'))
            time.sleep(6)
            shift('relay-process-exit',2,die,lambda:top.spawn('relay-2',folder))
            time.sleep(6)
            stopped.set()
            for job in jobs:
                job.result()
            usage=meter.finish()
        finally:
            meter.stop.set()
            stopped.set()

    seconds=clock()-started
    mesh.wait(lambda:status()['open']==0,30)
    info=status()
    amount=sum(map(len,samples))*SIZE
    need(backend_process.wait(10)==0 and info['migrations']==2*N and not info['interrupted'],'final continuity')
    need(info['uploaded']==amount+N and info['downloaded']==amount+N,'accounting')
    out.finish(dict(verified=True,clients=N,backendConnections=N,bytes=2*amount,seconds=round(seconds,3),
                    MBps=round(2*amount/seconds/1e6,3),migrations=info['migrations'],interruptions=info['interrupted'],
                    entry=usage['entry'],events=events,echoMs=percentiles([v for rows in samples for _,_,v in rows]),
                    bundle=sys.argv[5],delayMs=int(sys.argv[6])))
    api('logout')


if __name__=='__main__' and sys.argv[2]=='backend':
    backend()
