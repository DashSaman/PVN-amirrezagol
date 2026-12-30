"""Synthetic fixtures only. No running tunnel or root account required."""
import json, sys, unittest, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv.pop(1)).resolve()/'Setup'))
import inventory as inv

def fixture():
    cfg=dict(role='edge',status_listen='127.0.0.1:30801',endpoints=[
        dict(id='one',country='DE',mode='mtls',address='192.0.2.1:5000'),
        dict(id='two',country='DE',mode='mtls',address='192.0.2.2:5000')],
        routes=[dict(id='DE',country='DE',service='socks',listen='127.0.0.1:30001',
                     socks5=True,endpoint_ids=['one','two'],multipath='best-path')])
    status=[dict(id='DE',connections=0,opened=9,active='two',paths=[
        dict(id=which,state='healthy',probe_observed_at_ms=99000,probe_rtt_ms=rtt,
             probe_jitter_ms=1.38,probe_failure_ratio=0,consecutive_failures=0)
        for which,rtt in [('one',72),('two',54)]])]
    return cfg,status

class TestInventory(unittest.TestCase):
    def setUp(self):
        self.cfg,self.rows=fixture()
        self.plan=inv.describe(self.cfg, {})
    def observe(self):
        return inv.read_routes(self.plan,self.rows,100000)[0]
    def test_selected(self):
        r=self.observe()
        self.assertEqual((r['port'],r['healthy'],r['connections'],r['rtt'],r['jitter'],r['loss']),(30001,2,0,54,1.38,0))
        self.assertTrue(r['fresh'])
        self.assertNotIn('192.0.2.',json.dumps(r))
        self.assertNotIn('"two"',json.dumps(r))
    def test_stale_future_and_invalid_metrics(self):
        x=self.rows[0]['paths'][1]
        for field,value in [('probe_observed_at_ms',84000),('probe_observed_at_ms',100001),
                            ('probe_rtt_ms',float('nan')),('probe_failure_ratio',.06),('consecutive_failures',1)]:
            old=x[field];x[field]=value
            r=self.observe()
            self.assertFalse(r['fresh']);self.assertEqual(r['healthy'],1)
            json.dumps(r,allow_nan=False);x[field]=old
    def test_drift(self):
        self.rows[0]['paths'][1]['id']='one'
        with self.assertRaises(ValueError):self.observe()
        self.rows[0]['paths'][1]['id']='two'
        self.rows[0]['opened']=-1
        with self.assertRaises(ValueError):self.observe()
    def test_country_and_bindings(self):
        for key,value in [('country','TR'),('mode','plaintext')]:
            c,_=fixture();c['endpoints'][0][key]=value
            with self.assertRaises(ValueError):inv.describe(c,{})
        self.cfg['status_listen']='192.0.2.3:8000'
        with self.assertRaises(ValueError):inv.describe(self.cfg,{})
    def test_missing_active(self):
        self.rows[0]['active']=''
        r=self.observe()
        self.assertFalse(r['fresh']);self.assertIsNone(r['rtt'])
    def test_failed_service_isolated(self):
        stamp=dict(unit='pvnt.service',identity={'pid':'64'},version='1.0.0-rc.15',plan=self.plan)
        other=dict(stamp,unit='pvnt-debest.service')
        def identity(unit):return {'pid':'64' if unit==stamp['unit'] else '65'}
        calls=[]
        result=inv.collect([stamp,other],identity,lambda port:calls.append(port) or self.rows)
        self.assertEqual([x['state'] for x in result],['observed','unavailable'])
        self.assertEqual(calls,[30801]);self.assertEqual(result[1]['routes'],[])
    def test_changed_during_read(self):
        replies=iter([{'pid':'1'},{'pid':'2'}])
        stamp=dict(unit='pvnt.service',identity={'pid':'1'},version='1.0.0-rc.15',plan=self.plan)
        result=inv.collect([stamp],lambda unit:next(replies),lambda _:self.rows)
        self.assertEqual(result[0]['state'],'unavailable')
        self.assertFalse(result[0]['routes'])
    def test_enrolled_process_and_listener(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            for sub in ('77','net','sys/kernel/random'):(root/sub).mkdir(parents=True)
            (root/'77/cgroup').write_text('0::/system.slice/pvnt.service\n')
            (root/'77/stat').write_text('77 (net runner) S '+'0 '*18+'1629 0')
            (root/'sys/kernel/random/boot_id').write_text('d498f042-f549-4ac8-96f8-31721f3efc10')
            tcp=root/'net/tcp'
            def put(addr,inode):
                tcp.write_text('header\n0: '+addr+':7851 00000000:0000 0A 0 0 0 0 0 '+inode+'\n')
            def read():return inv.process_proof('pvnt.service','77',30801,root)
            put('0100007F','341')
            seen=read()
            self.assertEqual((seen['start'],seen['inode']),('1629','341'))
            put('0100007F','342')
            self.assertNotEqual(seen,read())
            put('00000000','341')
            with self.assertRaises(ValueError):read()
            put('0100007F','341')
            (root/'77/cgroup').write_text('0::/system.slice/other.service\n')
            with self.assertRaises(ValueError):read()

if __name__=='__main__':unittest.main()
