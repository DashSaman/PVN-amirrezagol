"""Disposable Linux network namespace integration test. Never runs on the initial network."""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess as sp
import sys
import tempfile
import time
from unittest.mock import patch

ROOT=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(ROOT/'Setup'),str(ROOT/'vendor')]
import bindings,protect,resume

def cmd(*args):
    sp.run(args,check=True,timeout=8,stdout=sp.DEVNULL)

def wait(fn,timeout=7):
    until=time.monotonic()+timeout
    while not fn():
        if time.monotonic()>until:raise TimeoutError('expected lab state')
        time.sleep(.025)

def receive(sock,n):
    buf=bytearray()
    while len(buf)<n:
        b=sock.recv(n-len(buf))
        if not b:raise EOFError('open stream ended')
        buf.extend(b)
    return bytes(buf)

ECHO="""
import socket,hashlib,sys,json
from pathlib import Path
p=Path(sys.argv[1])
s=socket.socket()
s.bind(('127.0.0.1',26118))
s.listen()
print('echo ready',flush=True)
c,_=s.accept()
total=0
h=hashlib.sha256()
while data:=c.recv(65536):
    h.update(data)
    total+=len(data)
    c.sendall(data)
c.shutdown(socket.SHUT_WR)
c.close()
s.settimeout(.35)
try:s.accept()
except TimeoutError:pass
else:raise RuntimeError('second connection')
p.write_text(json.dumps([total,h.hexdigest()]))
"""
class Nodes:
    def __init__(self):
        self.all=[]
        self.hosts={}
        self.jobs={}
    def start(self,args):
        child=sp.Popen(args,stdin=sp.DEVNULL,stdout=sp.PIPE)
        self.all.append(child)
        return child
    def in_net(self,name):
        return ['nsenter','-t',str(self.hosts[name].pid),'-n','--']
    def build(self):
        # A loaded GRE kernel module supplies three inactive fallback devices in every new netns.
        if os.stat('/proc/self/ns/net').st_ino==os.stat('/proc/1/ns/net').st_ino:
            raise RuntimeError('run under a fresh unshare -n with loopback only')
        links=json.loads(sp.check_output(['ip','-j','address','show']))
        for link in links:
            if link['ifname']=='lo':continue
            if (link['ifname'] not in {'gre0','gretap0','erspan0'} or 'UP' in link['flags']
                or link.get('addr_info')):raise RuntimeError('lab not isolated')
        cmd('ip','link','set','lo','up')
        cmd('ip','link','add','pvnlab','type','bridge','stp_state','0','forward_delay','0')
        cmd('ip','addr','add','10.201.0.1/24','dev','pvnlab')
        cmd('ip','link','set','pvnlab','up')
        for n,name in enumerate(['edge-1','edge-2','relay-1','relay-2','service'],2):
            h=self.start(['unshare','-n','sleep','300'])
            self.hosts[name]=h
            path='/proc/'+str(h.pid)+'/ns/net'
            wait(lambda:os.stat(path).st_ino!=os.stat('/proc/self/ns/net').st_ino)
            a,b='ln'+str(n),'vn'+str(n)
            cmd('ip','link','add',a,'type','veth','peer','name',b)
            cmd('ip','link','set',a,'master','pvnlab')
            cmd('ip','link','set',a,'up')
            cmd('ip','link','set',b,'netns',str(h.pid))
            args=self.in_net(name)
            cmd(*args,'ip','link','set','lo','up')
            cmd(*args,'ip','link','set',b,'name','private0')
            cmd(*args,'ip','addr','add','10.201.0.'+str(n)+'/24','dev','private0')
            cmd(*args,'ip','link','set','private0','up')
    def child(self,name,args):
        import select
        p=self.start(self.in_net(name)+list(args))
        if not select.select([p.stdout],[],[],8)[0] or b'ready' not in p.stdout.readline():
            raise RuntimeError('component did not start '+name)
        return p
    def spawn(self,name,d):
        self.jobs[name]=self.child(name,[sys.executable,'-I','-B',ROOT/'Setup/protect.py',
                   'service' if name=='service' else 'hop',d/(name+'.json')])
    def close(self):
        for p in reversed(self.all):
            if p.poll() is None:p.kill()
            p.wait(timeout=4)
            p.stdout.close()

def run(top,d,mirror):
    service=top.child('service',[sys.executable,'-I','-B','-c',ECHO,d/'receipt'])
    manager=bindings.Manager()
    class Empty:
        def read(self,force=False):return {}
    manager.catalog=Empty()
    profile=resume.Profile(protect.read_private(d/'panel.json'),False)
    digest=hashlib.sha256()
    total=0
    results=[]
    b=None
    with patch.object(bindings,'protected_profile',return_value=profile):
        try:
            result=manager.handle('ha-bind',dict(port=23570,targets=['mesh-1','mesh-2'],confirmed=True,
                 revision='new',options={'protected':True,'mirror':mirror,'customer':'Lab'}),None)
            b=manager.bindings[23570]
            def redundant():return b.snapshot()['readyStreams']==1
            def switch(n):
                wait(lambda:b.snapshot()['migrations']>=n)
                snap=b.snapshot()
                assert snap['migrations']==n and snap['streams']=={'mesh-'+str(1+n%2):1}
            with socket.create_connection(('127.0.0.1',23570),timeout=10) as c:
                original=c.getsockname()
                def exchange(tag,size=131072,action=None):
                    nonlocal total
                    block=os.urandom(size)
                    c.sendall(block)
                    head=receive(c,2048)
                    start=time.monotonic()
                    if action:action()
                    if head+receive(c,len(block)-len(head))!=block:raise ValueError('payload mismatch')
                    c.sendall(block[:8192])
                    if receive(c,8192)!=block[:8192]:raise ValueError('subsequent echo mismatch')
                    elapsed=round((time.monotonic()-start)*1000,2)
                    assert original==c.getsockname()
                    results.append([tag,elapsed])
                    digest.update(block);digest.update(block[:8192])
                    total+=len(block)+8192
                wait(redundant)
                exchange('initial')
                def kill_relay():
                    target=top.jobs['relay-1']
                    target.kill()
                    assert target.wait(timeout=3)==-9
                exchange('relay-1 SIGKILL',1048576,kill_relay)
                switch(1)
                top.spawn('relay-1',d)
                wait(redundant)
                def edge_link(op):
                    cmd(*top.in_net('edge-2'),'ip','link','set','private0',op)
                exchange('edge-2 NIC down',1048576,lambda:edge_link('down'))
                switch(2)
                edge_link('up')
                wait(redundant)
                top.jobs['edge-1'].kill()
                top.jobs['edge-1'].wait(timeout=3)
                exchange('edge-1 process exit')
                switch(3)
                top.spawn('edge-1',d)
                wait(redundant)
                exchange('restored')
                c.shutdown(socket.SHUT_WR)
                assert c.recv(1)==b''
            assert service.wait(timeout=5)==0 and json.loads((d/'receipt').read_text())==[total,digest.hexdigest()]
            wait(lambda:b.snapshot()['open']==0)
            report=b.snapshot()
            assert report['bytes']==total*2 and not report['interrupted'] and report['migrations']==3
            print(json.dumps(dict(isolatedLinuxLab=True,networkNamespaces=6,mirror=mirror,
                sameClientSocket=True,backendConnections=1,bytesEachWay=total,matched=True,
                migrations=report['migrations'],interruptions=report['interrupted'],
                remainingTransferAndNextEchoMs=results)),flush=True)
        finally:
            manager.close()
            if b and not b.handling:b.remove()

if __name__=='__main__':
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as loc:
        d=Path(loc)/'mesh'
        top=Nodes()
        try:
            top.build()
            cmd(sys.executable,'-B','-I',ROOT/'Setup/protect.py','mesh',d,'--controller','10.201.0.1',
                '--origin','10.201.0.6','--country','DE','--port','26117','--service','26118',
                '--edge-port','26119','--relay-port','26120',
                '--lane','10.201.0.2,10.201.0.4','--lane','10.201.0.3,10.201.0.5')
            for name in top.hosts:top.spawn(name,d)
            run(top,d,'--mirror' in sys.argv)
        finally:top.close()
