"""Run with the integrated Linux ZIP. Uses synthetic loopback peers only."""
import contextlib
import os
from pathlib import Path
import socket
import socketserver
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import zipfile

class Echo(socketserver.BaseRequestHandler):
    def handle(self):
        try:
            self.request.settimeout(4)
            if ingress.exact(self.request,3)!=b'\x05\x01\x00' or self.server.fault:return
            self.request.sendall(b'\x05\x00')
            head=ingress.exact(self.request,10)
            if head!=b'\x05\x01\x00\x01'+bytes(6):return
            self.request.sendall(b'\x05\x00\x00\x01'+bytes(6))
            while data:=self.request.recv(1024):self.request.sendall(self.server.tag+data)
        except (OSError,EOFError):return

class Peer(socketserver.ThreadingTCPServer):
    daemon_threads=True
    def __init__(self,name,cc='DE'):
        super().__init__(('127.0.0.1',0),Echo)
        self.host=name
        self.country=cc
        self.tag=name.encode()
        self.port=self.server_address[1]
        self.fault=False
        self.client=self
        self.registered=time.monotonic()
        threading.Thread(target=self.serve_forever,args=(.05,),daemon=True).start()
    def probe(self):return not self.fault
    def open(self):return bindings.handshake(self.port,lambda:None)
    def get_transport(self):return self
    def is_active(self):return True
    def close(self):self.shutdown();self.server_close()

class Peers:
    def __init__(self,items):self.items=items
    def read(self,force=False):
        return {p.host:dict(country=p.country,port=p.port,mode='single',fresh=not p.fault) for p in self.items}
    def open(self,key,cc):
        p=next(x for x in self.items if x.host==key and x.country==cc)
        return p.open()

class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.items=[Peer('a'),Peer('b'),Peer('c'),Peer('d','FI')]
        self.manager=bindings.Manager()
        self.manager.catalog=Peers(self.items)
        self.sockets=[]
        self.free=[]
        for port in range(23000,24000):
            with socket.socket() as test:
                try:test.bind(('127.0.0.1',port))
                except OSError:continue
            self.free.append(port)
            if len(self.free)==3:break
        self.port,self.other,self.used=self.free
    def tearDown(self):
        for s in self.sockets:s.close()
        for row in self.manager.bindings.values():
            for _ in range(100):
                if not row.handling:break
                time.sleep(.01)
            row.remove()
        self.manager.close()
        for item in self.items:item.close()
    def cmd(self,op,**kw):
        return self.manager.handle('ha-'+op,dict(confirmed=True,**kw),None)
    def bind(self,*keys,port=None,revision='new'):
        return self.cmd('bind',port=port or self.port,targets=list(keys),revision=revision)
    def connect(self,port=None,code=0):
        s=socket.create_connection(('127.0.0.1',port or self.port),timeout=2)
        self.sockets.append(s)
        s.sendall(b'\x05\x01\x00')
        self.assertEqual(ingress.exact(s,2),b'\x05\x00')
        s.sendall(b'\x05\x01\x00\x01'+bytes(6))
        self.assertEqual(ingress.exact(s,10)[1],code)
        return s
    def echo(self,s,tag):
        s.sendall(b'ping')
        self.assertEqual(ingress.exact(s,5),tag+b'ping')
    def test_change_only_future_sessions_independent_ports(self):
        version=self.bind('a','b')['inputs'][0]['revision']
        self.bind('c',port=self.other)
        old=self.connect()
        self.echo(old,b'a')
        self.bind('b','a',revision=version)
        self.echo(self.connect(),b'b')
        self.echo(self.connect(self.other),b'c')
        self.echo(old,b'a')
        with self.assertRaises(engine.SetupError):self.bind('a',revision=version)
        entry=self.manager.bindings[self.port]
        with self.assertRaises(engine.SetupError):self.cmd('unbind',port=self.port,revision=entry.rev)
        self.echo(old,b'a')
    def test_fail_closed_and_fallback(self):
        self.bind('a','b','c')
        self.items[0].fault=True
        self.echo(self.connect(),b'b')
        self.items[1].fault=True
        self.echo(self.connect(),b'c')
        self.items[2].fault=True
        self.connect(code=3)
    def test_country_collision_revision_and_confirmation(self):
        for keys in [(),('a','d'),('a','a'),('not-a-target',)]:
            with self.assertRaises(engine.SetupError):self.bind(*keys)
        with self.assertRaises(engine.SetupError):self.bind('a',port=443)
        with self.assertRaises(engine.SetupError):
            self.manager.handle('ha-bind',dict(port=self.port,targets=['a'],revision='new'),None)
        with socket.socket() as taken:
            taken.bind(('127.0.0.1',self.used))
            taken.listen(1)
            with self.assertRaises(engine.SetupError):self.bind('a',port=self.used)
            self.assertTrue(taken.getsockopt(socket.SOL_SOCKET,socket.SO_ACCEPTCONN))
        rev=self.bind('a')['inputs'][0]['revision']
        with self.assertRaises(engine.SetupError):self.bind('d',revision=rev)
        self.cmd('unbind',port=self.port,revision=rev)
        self.assertFalse(self.manager.bindings)
    def test_real_three_member_controller(self):
        self.manager.waiting=self.items[:3]
        with self.assertRaises(engine.SetupError):
            self.cmd('reorder',before=list('abc'),hosts=list('aba'))
        self.cmd('reorder',before=list('abc'),hosts=list('bac'))
        self.cmd('start',mode='local',port=0,hosts=list('bac'))
        rt=self.manager.runtime
        self.bind('iran-auto')
        old=self.connect()
        self.echo(old,b'b')
        self.items[1].fault=True
        rt.check();rt.check()
        self.echo(self.connect(),b'a')
        self.items[0].fault=True
        self.echo(self.connect(),b'c')
        self.echo(old,b'b')
        with self.assertRaises(engine.SetupError):self.cmd('stop')
        self.items[1].fault=False
        rt.check();rt.check()
        self.assertEqual(rt.status()['active'],2)
        with patch.object(rt.selector,'clock',return_value=time.monotonic()+31):
            rt.check()
        self.echo(self.connect(),b'b')
    def test_primary_cannot_be_controller(self):
        import types,hashlib
        local=hashlib.sha256(Path('/etc/machine-id').read_bytes().strip()).hexdigest()
        wizard=types.SimpleNamespace(pair=types.SimpleNamespace(plan={'checks':{'edge':{'machine':local}}}))
        with self.assertRaisesRegex(engine.SetupError,'مستقل'):
            self.manager.handle('ha-add',{'confirmed':True},wizard)
    def test_replaced_data_socket_is_rejected(self):
        catalog=bindings.Catalog()
        catalog.rows={'p':dict(fresh=True,country='DE',unit='test',port=self.items[0].port,
                               proof={'pid':'10','inode':'1'})}
        catalog.until=time.monotonic()+10
        with patch('inventory.process_proof',return_value={'pid':'10','inode':'2'}),patch('socket.create_connection') as connect:
            with self.assertRaises(OSError):catalog.open('p','DE')
            connect.assert_not_called()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as name:
        with zipfile.ZipFile(sys.argv.pop(1)) as z:z.extractall(name)
        sys.path[:0]=[str(Path(name)/'Setup'),str(Path(name)/'vendor')]
        import bindings,ingress,engine
        unittest.main(verbosity=2)
