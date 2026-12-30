"""Run in an empty, isolated Linux network namespace as an unprivileged user."""
import asyncio as aio
import json
import os
from pathlib import Path
import socket
import subprocess as sp
import sys
import tempfile
import threading
from contextlib import suppress
ROOT,BINS=map(lambda x:Path(x).resolve(),sys.argv[1:3])
sys.path[:0]=[str(ROOT/'Setup'),str(ROOT/'vendor')]
import carriers,resume,stream_lab

def ports(count):
    sockets=[stream_lab.listen() for _ in range(count)]
    try:return [s.getsockname()[1] for s in sockets]
    finally:
        for sock in sockets:sock.close()

class PrivateSSH:
    """Disposable public-key-only peer. No shell, command, file transfer or external destination."""
    def __init__(self,root,control):
        import paramiko
        self.listener=stream_lab.listen()
        self.listener.settimeout(8)
        self.port=self.listener.getsockname()[1]
        self.host=paramiko.RSAKey.generate(2048)
        self.key=paramiko.RSAKey.generate(2048)
        self.identity=root/'testkey'
        self.known=root/'known'
        self.key.write_private_key_file(str(self.identity))
        self.known.write_text(f'[127.0.0.1]:{self.port} {self.host.get_name()} {self.host.get_base64()}\n')
        self.known.chmod(0o600)
        self.control=control
        self.transport=None
        self.opened=0
        self.closed=threading.Event()
        peer=self
        class OnlyControl(paramiko.ServerInterface):
            def check_auth_publickey(self,username,key):
                if username=='lab' and key==peer.key:return paramiko.AUTH_SUCCESSFUL
                return paramiko.AUTH_FAILED
            def get_allowed_auths(self,username):return 'publickey'
            def check_channel_direct_tcpip_request(self,chanid,origin,destination):
                if destination==('127.0.0.1',peer.control):return paramiko.OPEN_SUCCEEDED
                return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED
        def serve():
            conn,_=self.listener.accept()
            with paramiko.Transport(conn) as tr:
                self.transport=tr
                tr.add_server_key(self.host)
                tr.start_server(server=OnlyControl())
                while tr.is_active() and not self.closed.is_set():
                    chan=tr.accept(.2)
                    if chan is None:continue
                    try:dest=socket.create_connection(('127.0.0.1',control),3)
                    except OSError:
                        chan.close()
                        continue
                    dest.settimeout(None)
                    self.opened+=1
                    for a,b in [(chan,dest),(dest,chan)]:
                        threading.Thread(target=self.pump,args=(a,b),daemon=True).start()
        self.thread=threading.Thread(target=serve,daemon=True)
        self.thread.start()
    @staticmethod
    def pump(a,b):
        try:
            while data:=a.recv(65536):b.sendall(data)
        except (OSError,EOFError):pass
        finally:
            with suppress(Exception):a.close()
            with suppress(Exception):b.close()
    def close(self):
        self.closed.set()
        if self.transport:self.transport.close()
        self.listener.close()
        self.thread.join(timeout=3)

async def exercise():
    if os.getuid()==0 or os.stat('/proc/self/ns/net').st_ino==int(os.environ['PVN_INIT_NET']):
        raise RuntimeError('unprivileged isolated test only')
    if any(link['ifname']!='lo' and 'UP' in link['flags'] for link in json.loads(sp.check_output(['ip','-j','link']))):raise RuntimeError('loopback only')
    if sp.check_output(['ip','route','show','default']):raise RuntimeError('unexpected network route')
    jobs=[]
    ssh=None
    with tempfile.TemporaryDirectory() as loc:
        async with stream_lab.Lab() as lab:
            try:
                local=Path(loc)
                values=ports(17)
                pairs={}
                for i,(name,proto) in enumerate([('tls','tcp'),('reverse','tcp'),('fixed','tcp'),('reverse','tcpmux'),
                                    ('tls','websocket'),('reverse','ws'),('tls','ssh'),('reverse','wsmux')]):
                    path=local/(name+proto)
                    entry,control=values[2*i:2*i+2]
                    group={}
                    via=None
                    if proto=='ssh':
                        via=values[-1]
                        ssh=PrivateSSH(local,control)
                        process=sp.Popen([sys.executable,'-I','-B',ROOT/'Setup/carriers.py','ssh',
                            '--host','127.0.0.1','--port',str(ssh.port),'--control',str(control),'--via',str(via),
                            '--user','lab','--known-hosts',ssh.known,'--identity',ssh.identity],
                            cwd=local,stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
                        group['ssh']=process
                        jobs.append(process)
                        await stream_lab.until(lambda ssh=ssh:ssh.transport and ssh.transport.is_authenticated(),8)
                    carriers.create(path,name,entry,control,lab.profile.port,via=via,transport='tcp' if via else proto)
                    for role in (['service','ingress'] if name=='fixed' else ['ingress','service']):
                        process=sp.Popen([sys.executable,'-I','-B',ROOT/'Setup/carriers.py','run',name,path,
                             role,'--bin-dir',BINS],cwd=path,stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
                        group[role]=process
                        jobs.append(process)
                        if role=='ingress' and name=='tls':
                            def ready(control=control):
                                lines=Path('/proc/net/tcp').read_text().splitlines()[1:]
                                return any(l.split()[1]==f'0100007F:{control:04X}' and l.split()[3]=='0A' for l in lines)
                            await stream_lab.until(ready,5)
                        else:await aio.sleep(.32)
                    key='forward-'+str(entry)
                    pairs[key]=(group,name,proto)
                    lab.profile.forwards[key]=entry
                    client=resume.Client(lab.profile,None,[key])
                    for j in range(18):
                        if any(p.poll() is not None for p in group.values()):
                            raise RuntimeError('engine exited '+name+' '+proto+' '+str([p.poll() for p in group.values()]))
                        try:
                            if all(await aio.wait_for(client.check(),4)):break
                        except aio.TimeoutError:raise RuntimeError('mTLS stalled '+name+' '+proto) from None
                        await aio.sleep(.2)
                    else:raise RuntimeError('mTLS failed '+name+' '+proto)
                    if via:assert ssh.opened>0
                    print('PASS authenticated path',name,proto,flush=True)
                def open_local():
                    listener=stream_lab.listen()
                    return listener
                for index in range(4):
                    a,b=list(pairs)[index*2:index*2+2]
                    events=[]
                    start=lab.bytes
                    owner=resume.Client(lab.profile,None,[a,b],lambda *e,events=events:events.append(e),mirror=True)
                    listener=open_local()
                    r,w=await aio.open_connection(*listener.getsockname())
                    accepted,_=await aio.get_running_loop().sock_accept(listener)
                    listener.close()
                    task=aio.create_task(owner.run(accepted))
                    try:
                        await stream_lab.until(lambda owner=owner:owner.stream and len(owner.stream.links)==2,12)
                        payload=os.urandom(524288)
                        w.write(payload)
                        await w.drain()
                        head=await aio.wait_for(r.readexactly(4096),8)
                        proc=pairs[a][0]['ssh' if pairs[a][2]=='ssh' else 'ingress']
                        proc.kill()
                        assert proc.wait(timeout=3)==-9
                        assert head+await aio.wait_for(r.readexactly(len(payload)-4096),10)==payload
                        w.write(b'live')
                        await w.drain()
                        assert await aio.wait_for(r.readexactly(4),4)==b'live'
                        await stream_lab.until(lambda owner=owner:owner.stream.swaps==1)
                        w.write_eof()
                        assert not await aio.wait_for(r.read(1),5)
                        await aio.wait_for(task,5)
                        assert lab.accepts==index+1 and lab.bytes-start==len(payload)+4
                        print('PASS open socket',pairs[a][1:],pairs[b][1:],lab.bytes-start,'bytes each way',flush=True)
                    finally:
                        w.close()
                        if not task.done():task.cancel()
                        await aio.gather(task,return_exceptions=True)
            finally:
                for p in reversed(jobs):
                    if p.poll() is None:p.kill()
                    p.wait(timeout=3)
                if ssh:ssh.close()
if __name__=='__main__':aio.run(aio.wait_for(exercise(),80))
