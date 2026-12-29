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
        for port in range(23000,23400):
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
    def assign(self,keys=('a','b'),**options):
        return self.cmd('bind',port=self.port,targets=list(keys),options=options,revision='new')['inputs'][0]

    def test_kernel_spread_and_normal_copy(self):
        self.assign(strategy='spread')
        for tag in [b'a',b'b',b'a',b'b']:self.echo(self.connect(),tag)
        b=self.manager.bindings[self.port]
        snapshot=b.snapshot()
        self.assertEqual(snapshot['streams'],{'a':2,'b':2})
        if sys.platform.startswith('linux') and hasattr(os,'splice'):
            self.assertGreater(snapshot['kernelBytes'],0)
        self.cmd('bind',port=self.other,targets=['c'],revision='new',options={'fast':False})
        self.echo(self.connect(self.other),b'c')
        self.assertEqual(self.manager.bindings[self.other].snapshot()['kernelBytes'],0)

    def test_least_and_refusal_when_all_paths_are_down(self):
        self.assign(strategy='least')
        self.echo(self.connect(),b'a')
        self.echo(self.connect(),b'b')
        self.echo(self.connect(),b'a')
        self.items[1].fault=True
        self.echo(self.connect(),b'a')
        self.assertEqual(self.manager.bindings[self.port].snapshot()['streams'],{'a':3,'b':1})
        self.items[0].fault=True
        self.connect(code=3)

    def test_monitor_preserves_existing_stream_and_stops_only_cluster(self):
        self.assign(hold=5)
        b=self.manager.bindings[self.port]
        live=self.connect()
        self.echo(live,b'a')
        with bindings.ThreadPoolExecutor(max_workers=2) as pool:
            self.items[0].fault=True
            self.manager.sample(pool)
            self.assertEqual(b.snapshot()['selected'],'a')
            self.manager.sample(pool)
            self.assertEqual(b.snapshot()['selected'],'b')
            self.echo(self.connect(),b'b')
            self.echo(live,b'a')
            self.items[0].fault=False
            self.manager.sample(pool);self.manager.sample(pool)
            self.assertEqual(b.snapshot()['selected'],'b')
            with patch.object(b.policy,'clock',return_value=time.monotonic()+7):
                self.manager.sample(pool)
            self.assertEqual(b.snapshot()['selected'],'a')
            self.assertEqual([x['reason'] for x in b.snapshot()['events']],['preferred','outage'])
        self.cmd('stop')
        self.assertFalse(self.manager.stop_sampling.is_set())
        self.echo(live,b'a')

    def test_latency_quiet_time_budget_and_outage_override(self):
        now=[0]
        p=lanes.Policy(('a','b'),lanes.validate(dict(strategy='latency',hold=5,margin=20,budget=1,
                                                       quietFrom=22,quietTo=6)),lambda:now[0])
        for t in (0,1,6):
            now[0]=t;p.observe('a',100);p.observe('b',30);p.choose(23)
        self.assertEqual(p.active,'a')
        p.choose(3);self.assertEqual(p.active,'a')
        p.choose(6);self.assertEqual(p.active,'b')
        for _ in range(12):p.observe('a',10);p.observe('b',100);p.choose(10)
        self.assertEqual(p.active,'b')
        p.observe('b',None,True);p.choose(23)
        self.assertEqual(p.active,'a')
        p.observe('a',None,True);p.choose(23)
        self.assertEqual(p.order({}),[])
        p.observe('b',25);p.choose(23)
        self.assertEqual(p.order({}),[])
        p.observe('b',25);p.choose(23)
        self.assertEqual(p.order({}),['b'])

    def test_expiry_volume_and_concurrency_affect_new_admissions(self):
        self.assign(maxOpen=1,customer='آزمایش',limitMiB=1)
        stream=self.connect()
        self.echo(stream,b'a')
        self.connect(code=2)
        b=self.manager.bindings[self.port]
        b.account(1048576,False)
        self.assertEqual(b.snapshot()['blocked'],'volume')
        self.echo(stream,b'a')
        self.cmd('bind',port=self.other,targets=['c'],revision='new',options={'expires':1})
        self.connect(self.other,code=2)
        self.assertEqual(self.manager.bindings[self.other].snapshot()['blocked'],'expired')

    def test_renewal_retains_health_budget_and_quiet_period(self):
        p=lanes.Policy(('a','b'),lanes.validate(dict(hold=5)))
        for ms in [10,20,25,None,30]:p.observe('a',ms)
        p.change('b','preferred')
        newer=lanes.Policy(('a','b'),lanes.validate(dict(customer='Test',expires=4102444700)))
        newer.inherit(p)
        self.assertEqual(len(newer.changes),1)
        self.assertEqual(newer.active,'b')
        self.assertEqual(newer.metrics('a')['jitter'],7.5)
        self.assertEqual(newer.metrics('a')['failed'],1)
        for _ in range(90):newer.observe('a',11)
        self.assertEqual(newer.metrics('a')['samples'],60)
        self.assertEqual(newer.metrics('a')['failed'],0)

    def test_renew_does_not_rebind_reset_quota_or_duplicate_a_request(self):
        row=self.assign(customer='Unit',expires=1,limitMiB=1)
        b=self.manager.bindings[self.port]
        b.account(7654,False)
        self.connect(code=2)
        args=dict(port=self.port,revision=row['revision'],days=30)
        status=self.cmd('renew',**args)['inputs'][0]
        self.assertAlmostEqual(status['options']['expires'],time.time()+30*86400,delta=2)
        self.assertEqual(status['bytes'],7654)
        self.assertIs(b,self.manager.bindings[self.port])
        self.echo(self.connect(),b'a')
        with self.assertRaises(engine.SetupError):self.cmd('renew',**args)
        with self.assertRaises(engine.SetupError):self.cmd('renew',port=self.port,revision=status['revision'],days=366)

    def test_customer_affinity_survives_reordering_and_recovers_after_hold(self):
        with self.assertRaises(ingress.Refused):lanes.validate(dict(strategy='sticky'))
        now=[0]
        opts=lanes.validate(dict(strategy='sticky',customer='Lab',hold=5))
        initial=lanes.Policy(('a','b','c'),opts,lambda:now[0])
        alternate=lanes.Policy(('c','a','b'),opts)
        order=initial.order({})
        self.assertEqual(order,alternate.order({'a':2,'b':1}))
        first=order[0]
        initial.observe(first,None,True)
        initial.choose()
        self.assertEqual(initial.order({}),order[1:])
        initial.observe(first,20)
        initial.observe(first,20)
        initial.choose()
        self.assertEqual(initial.active,order[1])
        now[0]+=6
        initial.choose()
        self.assertEqual(initial.active,first)
    def test_invalid_options(self):
        for opt in [dict(strategy='pro'),dict(quietTo=22),dict(quietFrom=0,quietTo=0),
                    dict(maxOpen=True),dict(hold=-1),dict(fast=1),dict(customer='<html>'),
                    dict(limitMiB=-1),dict(mirror=True),dict(protected='on'),dict(role='owner'),dict(rateKiB=2**31)]:
            with self.assertRaises(engine.SetupError):self.assign(**opt)

    def test_plan_enrollment_needs_review_country_and_no_dependents_on_removal(self):
        import types
        peer=self.items[0]
        peer.slug='012345abcd'
        peer.country='XX'
        pair=types.SimpleNamespace(plan={'checks':{}},preview={'nodes':{'edge':{'state':'active'}}},
             licensed=lambda:dict(management_allowed=True),clients={'edge':peer},test_existing=lambda:dict(country='IR'))
        wizard=types.SimpleNamespace(pair=pair,confirmation='ticket',deadline=time.monotonic()+60,reset=lambda:None)
        def attach(code):
            return self.manager.handle('ha-attach',dict(confirmed=True,confirmation=code),wizard)
        with patch.object(bindings.hubs,'PlanHub',return_value=peer):
            with self.assertRaises(engine.SetupError):attach('wrong')
            with self.assertRaises(engine.SetupError):attach('ticket')
            pair.test_existing=lambda:dict(country='DE')
            status=attach('ticket')
        key='plan-'+peer.slug
        self.assertEqual(status['targets'][key]['country'],'DE')
        self.assertNotIn('edge',pair.clients)
        self.assign((key,'b'))
        with self.assertRaises(engine.SetupError):self.cmd('detach',key=key)
        self.echo(self.connect(),b'a')
        self.cmd('stop')
        self.assertIn(key,self.manager.sources)

    def test_rate_limit_and_half_close(self):
        self.items[0].tag=b''
        self.assign(rateKiB=8)
        client=self.connect()
        start=time.monotonic()
        client.sendall(b'x'*8192)
        client.shutdown(socket.SHUT_WR)
        self.assertEqual(ingress.exact(client,8192),b'x'*8192)
        self.assertEqual(client.recv(1),b'')
        # At 8 KiB/s allow the bounded 125 ms burst plus clock tolerance.
        self.assertGreaterEqual(time.monotonic()-start,.85)
        self.assertEqual(self.manager.bindings[self.port].snapshot()['kernelBytes'],0)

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
        import bindings,ingress,engine,lanes
        unittest.main(verbosity=2)
