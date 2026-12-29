"""Run in the isolated lab with the unpacked panel and pinned Python libraries."""
import importlib.util
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
import unittest

ROOT=Path(sys.argv.pop(1)).resolve()
sys.path[:0]=[str(ROOT/'Setup'),str(ROOT/'vendor'),str(ROOT)]
import edition,operations,second_factor as otp,recovery,engine
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from nacl.exceptions import CryptoError

class CommunityTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.key=secrets.token_bytes(32)
        self.cipher=AESGCM(self.key)
    def test_feature_boundary(self):
        self.assertTrue(edition.permit('apply'))
        self.assertEqual('community',engine.Pair._licensed(None)['state'])
        self.assertFalse(edition.current().allowed('unknown'))
        current=edition.current
        try:
            edition.current=lambda:edition.Plan('test',frozenset())
            self.assertFalse(edition.permit('apply'))
            self.assertFalse(edition.permit('ha-bind'))
            self.assertFalse(edition.permit('ha-start'))
            self.assertFalse(edition.permit('ha-attach'))
            self.assertFalse(edition.permit('continuity'))
            self.assertTrue(edition.permit('ha-detach'))
            self.assertTrue(edition.permit('ha-stop'))
            self.assertTrue(edition.permit('operations'))
            self.assertFalse(engine.Pair._licensed(None)['management_allowed'])
        finally:
            edition.current=current
    def test_continuity_and_rate_guard(self):
        import continuity
        from unittest.mock import patch
        with patch.object(continuity,'_last',-100):
            result=continuity.run()
            self.assertTrue(result['verified'])
            self.assertEqual(result['scope'],'loopback')
            self.assertEqual(result['eachWay'],196608)
            self.assertEqual(result['backendConnections'],1)
            self.assertEqual(result['ackTestBytes'],49152)
            self.assertTrue(result['mutualTLS'])
            self.assertEqual(result['switches'],2)
            self.assertEqual(result['duplicatesSuppressed'],2)
            self.assertIsNone(continuity.run())
    def test_continuity_rejects_bad_frame_and_missing_standby(self):
        import continuity as c
        from contextlib import ExitStack
        with ExitStack() as stack:
            source,writer=c.pair(stack)
            reader,sink=c.pair(stack)
            lane=c.pair(stack)
            direction=c.Direction(source,sink,[lane],1)
            lane[0].sendall(c.HEADER.pack(0,c.CHUNK+1))
            with self.assertRaises(ValueError):direction.receive(0)
            c.drop(lane[1])
            writer.sendall(b'x')
            with self.assertRaises(ConnectionError):direction.send()
    def test_factor(self):
        self.assertTrue(otp.accepted(None,self.cipher,self.root,self.root))
        seed=secrets.token_bytes(20)
        file=self.root/otp.NAME
        file.write_bytes(otp.protect(seed,self.cipher))
        now=1800000000
        code=otp.TOTP(seed,6,otp.hashes.SHA1(),30).generate(now).decode()
        self.assertFalse(otp.accepted('',self.cipher,self.root,self.root,now))
        self.assertTrue(otp.accepted(code,self.cipher,self.root,self.root,now))
        self.assertFalse(otp.accepted(code,self.cipher,self.root,self.root,now))
        file.write_bytes(b'bad')
        self.assertFalse(otp.accepted(code,self.cipher,self.root,self.root,now))
    def test_encrypted_backup(self):
        key='abcdef0123'
        vault=self.root/'.vault'
        vault.write_text(json.dumps({'seal':self.key.hex()}))
        vault.chmod(0o600)
        n=secrets.token_bytes(12)
        plan={'country':'TEST','token':secrets.token_hex(16)}
        file=self.root/(key+'.sealed')
        file.write_bytes(n+self.cipher.encrypt(n,json.dumps(plan).encode(),key.encode()))
        file.chmod(0o600)
        plans=recovery.capture(self.root,self.root)
        pw=secrets.token_urlsafe(27)
        data=recovery.seal(plans,pw)
        self.assertNotIn(plan['token'].encode(),data)
        self.assertEqual({key:plan},recovery.unseal(data,pw))
        with self.assertRaises(CryptoError):recovery.unseal(data,pw+'X')
        with self.assertRaises(CryptoError):recovery.unseal(data[:-1]+bytes([data[-1]^1]),pw)
        file.chmod(0o644)
        with self.assertRaises(ValueError):recovery.capture(self.root,self.root)
    def test_events(self):
        old=os.environ.get('STATE_DIRECTORY')
        os.environ['STATE_DIRECTORY']=str(self.root)
        try:
            operations.record('never record request contents',400)
            for i in range(80):
                operations.record('login',403)
            rows=operations.snapshot()['events']
            self.assertEqual(len(rows),60)
            self.assertTrue(all(r[1:]==['login',403] for r in rows))
            self.assertNotIn(b'never record',(self.root/'events.jsonl').read_bytes())
        finally:
            if old is None:del os.environ['STATE_DIRECTORY']
            else:os.environ['STATE_DIRECTORY']=old
    def test_aggregate_alerts_off_until_enrolled_and_rate_limited(self):
        from unittest.mock import patch
        import alerts,linux_support
        cfg=self.root/'alerts.sealed'
        row=dict(lanes={'a':dict(up=False),'b':dict(up=True)},protected=True,
                 open=1,readyStreams=0,blocked='expired',customer='Never send this',port=23123)
        sample=alerts.totals([row])
        self.assertEqual(sample,(0,1,1,1))
        (self.root/'.vault').write_text(json.dumps({'seal':self.key.hex()}))
        watch=alerts.Watch()
        auth={'chat':'12345','token':'123456:'+secrets.token_urlsafe(27)}
        with patch.object(alerts,'ROOT',self.root),patch.object(alerts,'CONFIG',cfg),patch.object(
                linux_support,'seal',return_value=self.cipher),patch.object(alerts.http.client,'HTTPSConnection') as transport:
            watch.process(sample,10)
            transport.assert_not_called()
            self.assertEqual(alerts.status(),'off')
            alerts.enable(auth)
            self.assertNotIn(auth['token'].encode(),cfg.read_bytes())
            with self.assertRaises(FileExistsError):alerts.enable(auth)
            response=transport.return_value.getresponse.return_value
            response.status=200
            response.read.return_value=b'{"ok":true}'
            watch.process(sample,11)
            transport.assert_not_called()
            watch.process(sample,16)
            watch.process(sample,96)
            self.assertEqual(transport.call_count,1)
            message=json.loads(transport.return_value.request.call_args.args[2])
            self.assertEqual(message['chat_id'],auth['chat'])
            for word in (auth['token'],row['customer'],str(row['port'])):
                self.assertNotIn(word,message['text'])
            self.assertEqual(watch.status,'ok')
            for n in (97,102):watch.process((0,0,0,0),n)
            self.assertEqual(transport.call_count,2)
            transport.return_value.request.side_effect=OSError()
            for n in (104,105):watch.process(sample,n)
            self.assertEqual(transport.call_count,2)
            watch.process(sample,170)
            self.assertEqual(watch.status,'failed')
            self.assertEqual(watch.sent,(0,0,0,0))
            cfg.unlink()
            watch.process(sample,250)
            self.assertEqual(watch.status,'idle')
            self.assertEqual(transport.call_count,3)
    def test_release(self):
        self.assertTrue(engine.verify_binary())
        self.assertFalse((ROOT/'Studio').exists())
        self.assertFalse((ROOT/'public.host').exists())
        self.assertEqual((ROOT/'approved.json').read_text().strip(),'{"edges":[]}')

if __name__=='__main__':unittest.main(verbosity=2)
