"""Private Linux namespace only. Use both real FRP and Backhaul across kernel GRE."""
import asyncio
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
ROOT,BINS=map(lambda x:Path(x).resolve(),sys.argv[1:3])
sys.path[:0]=[str(ROOT/'Setup'),str(ROOT/'vendor'),str(Path(__file__).resolve().parent)]
import test_mesh as mesh
import carriers,bindings,protect,resume

def gre(top):
    for side,local,remote,tun in [([],1,6,1),(top.in_net('service'),6,1,2)]:
        mesh.cmd(*side,'ip','link','add','testgre','type','gre','local','10.201.0.'+str(local),
                 'remote','10.201.0.'+str(remote),'ttl','8')
        mesh.cmd(*side,'ip','address','add',f'10.202.0.{tun}/30','dev','testgre')
        mesh.cmd(*side,'ip','link','set','testgre','up')
        if sp.check_output(side+['ip','route','show','default']):raise ValueError('external route')

def run(top,d):
    class Empty:
        def read(self,force=False):return {}
    service=top.child('service',[sys.executable,'-I','-B','-c',mesh.ECHO,d/'receipt'])
    local,remote=protect.generate('127.0.0.1',26117,26118,'DE')
    profile=d/'endpoint.json'
    profile.write_text(json.dumps(remote))
    top.child('service',[sys.executable,'-I','-B',ROOT/'Setup/protect.py','relay',profile])
    keys=[]
    docs=[]
    for i,(engine,listen) in enumerate([('frp','10.202.0.1'),('backhaul','10.202.0.1'),('backhaul','10.201.0.1'),('xray','10.201.0.6')]):
        entry=26201+i
        docs.append(str(entry)+':'+engine+str(i))
        keys.append('forward-'+str(entry))
        path=d/('pair'+str(i))
        carriers.create(path,engine,entry,26301+i,26117,listen)
        for f in path.iterdir():os.chown(f,65534,65534)
        os.chown(path,65534,65534)
        for side in ['ingress','service']:
            prefix=[] if side=='ingress' else top.in_net('service')
            top.start(prefix+['setpriv','--reuid=65534','--regid=65534','--clear-groups','--no-new-privs',
                sys.executable,'-I','-B',ROOT/'Setup/carriers.py','run',engine,path,side,'--bin-dir',BINS])
            time.sleep(.25)
    protect.register(local,docs)
    profile=resume.Profile(local,False)
    manager=bindings.Manager()
    manager.catalog=Empty()
    with patch.object(bindings,'protected_profile',return_value=profile):
        try:
            def check():return all(asyncio.run(resume.Client(profile,None,keys).check()))
            mesh.wait(check,15)
            stats=json.loads(sp.check_output(['ip','-s','-j','link','show','testgre']))[0]['stats64']
            assert stats['tx']['packets']>0 and stats['rx']['packets']>0
            print('PASS FRP GRE and Backhaul GRE authenticated, private Backhaul and Xray endpoints',flush=True)
            manager.handle('ha-bind',dict(port=23571,targets=[keys[0],keys[2]],revision='new',confirmed=True,
                           options={'protected':True,'mirror':True}),None)
            b=manager.bindings[23571]
            with socket.create_connection(('127.0.0.1',23571),timeout=10) as c:
                mesh.wait(lambda:b.snapshot()['readyStreams']==1)
                data=os.urandom(524288)
                c.sendall(data)
                head=mesh.receive(c,2048)
                mesh.cmd('ip','link','set','testgre','down')
                assert head+mesh.receive(c,len(data)-2048)==data
                c.sendall(b'next')
                assert mesh.receive(c,4)==b'next'
                mesh.wait(lambda:b.snapshot()['migrations']==1)
                c.shutdown(socket.SHUT_WR)
                assert c.recv(1)==b''
            assert service.wait(timeout=5)==0
            assert json.loads((d/'receipt').read_text())==[len(data)+4,hashlib.sha256(data+b'next').hexdigest()]
            mesh.wait(lambda:b.snapshot()['open']==0)
            assert not b.snapshot()['interrupted']
            print('PASS GRE link down, same open socket, 524292 bytes each way, one backend',flush=True)
        finally:
            manager.close()
            for b in manager.bindings.values():
                if not b.handling:b.remove()

if __name__=='__main__':
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as loc:
        d=Path(loc)
        d.chmod(0o711)
        top=mesh.Nodes()
        try:
            top.build()
            gre(top)
            run(top,d)
        finally:top.close()
