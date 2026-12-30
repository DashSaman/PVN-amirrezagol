"""Offline Bot API envelopes, real manager. No Internet or production accounts."""
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
ROOT=Path(sys.argv.pop(1)).resolve()
sys.path[:0]=[str(ROOT/'Setup'),str(ROOT/'vendor')]
import bot,bindings,operations,engine,linux_support

class BotTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.env=patch.dict(os.environ,STATE_DIRECTORY=str(self.root))
        self.env.start()
        self.no_net=patch.object(bot.http.client,'HTTPSConnection',side_effect=AssertionError('no external calls'))
        self.no_net.start()
        class Catalog:
            def read(self,force=False):
                return {k:dict(fresh=True,country='DE',mode='single',port=21000+i) for i,k in enumerate(['a','b'])}
            def open(self,*_):raise OSError()
        self.no_profile=patch.object(bindings,'protected_profile',return_value=None)
        self.no_profile.start()
        self.m=bindings.Manager()
        self.m.catalog=Catalog()
        self.t=1800000000
        self.seq=0
        self.config=dict(token='123456:'+secrets.token_urlsafe(27),admin=[1001,1002],viewer=[2001],
                         epoch=secrets.token_hex(16),since=self.t-100)
        self.control=bot.Controller(self.m,threading.Lock(),self.config,lambda:self.t)
        self.m.handle('ha-bind',dict(port=23872,confirmed=True,revision='new',targets=['a','b'],
            options={'customer':'PrivateName','expires':int(time.time())+86400}),None)
    def tearDown(self):
        for b in self.m.bindings.values():b.remove()
        self.m.close()
        self.no_profile.stop()
        self.no_net.stop()
        self.env.stop()
        self.temp.cleanup()
    def event(self,text,user=1001,kind='private',delay=0,button=False):
        self.t+=1
        self.seq+=1
        msg=dict(chat=dict(id=user,type=kind),date=self.t-delay)
        actor=dict(id=user,is_bot=False)
        if button:return dict(update_id=self.seq,callback_query={'id':'callback','from':actor,'data':text,'message':msg})
        msg.update({'from':actor,'text':text})
        return dict(update_id=self.seq,message=msg)
    def send(self,*args,**kw):return self.control.dispatch(self.event(*args,**kw))
    def confirm(self,text):
        r=self.send(text)
        return r['reply_markup']['inline_keyboard'][0][0]['callback_data']
    def apply(self,text):
        value=self.confirm(text)
        self.assertIn('انجام شد',self.send(value,button=True)['text'])
    def test_identity_privacy_and_staleness(self):
        for e in [self.event('/start',3001),self.event('/paths',kind='group'),self.event('/mode 23872 least',delay=200)]:
            self.assertIsNone(self.control.dispatch(e))
        bad=self.event('/paths')
        bad['message']['chat']['id']=1002
        self.assertIsNone(self.control.dispatch(bad))
        other=self.event('/paths')
        other['message']['forward_origin']={}
        self.assertIsNone(self.control.dispatch(other))
        for name in ['start','inputs','events','paths','cluster','health','traffic','show 23872','customers']:
            r=self.send('/'+name,2001)
            self.assertTrue(r['protect_content'])
            self.assertNotIn('PrivateName',str(r))
            self.assertNotIn(self.config['token'],str(r))
        self.assertFalse(self.control.pending)
        self.assertIn('مشاهده',self.send('/pause 23872',2001)['text'])
        self.assertIn('PrivateName',self.send('/customers')['text'])
    def test_nontransferable_one_time_and_expiry(self):
        b=self.m.bindings[23872]
        code=self.confirm('/pause 23872')
        self.send(code,user=1002,button=True)
        self.assertIsNone(b.blocked())
        self.send(code,button=True)
        self.assertEqual(b.blocked(),'paused')
        rev=b.rev
        self.send(code,button=True)
        self.assertEqual(b.rev,rev)
        code=self.confirm('/resume 23872')
        self.t+=121
        self.send(code,button=True)
        self.assertEqual(b.blocked(),'paused')
        code=self.confirm('/resume 23872')
        self.send('/cancel')
        self.send(code,button=True)
        self.assertEqual(b.blocked(),'paused')
        self.apply('/resume 23872')
        self.assertIsNone(b.blocked())
    def test_stale_revision_and_limits(self):
        b=self.m.bindings[23872]
        code=self.confirm('/pause 23872')
        self.m.handle('ha-intake',dict(revision=b.rev,port=23872,paused=False,confirmed=True),None)
        self.assertIn('پذیرفته نشد',self.send(code,button=True)['text'])
        self.assertIsNone(b.blocked())
        before=b.policy.options['expires']
        for cmd in ('renew 23872 7','quota 23872 80','max 23872 5','rate 23872 333','primary 23872 2','mode 23872 least'):
            self.apply('/'+cmd)
        o=b.policy.options
        self.assertEqual((o['limitMiB'],o['maxOpen'],o['rateKiB'],o['strategy'],o['expires']),
                         (80,5,333,'least',before+7*86400))
        self.assertEqual(b.keys,('b','a'))
        self.assertEqual(operations.snapshot()['events'][0][1:],['bot-change',200])
        for bad in ['max 23872 21','quota 23872 -1','mirror 23872 on','restart-all','api','shell']:
            self.send('/'+bad)
            self.assertFalse(self.control.pending)
    def test_create_and_remove_owned_empty_input(self):
        self.apply('/add 23873 socks 1 2')
        self.assertEqual(self.m.bindings[23873].keys,('a','b'))
        self.apply('/remove 23873')
        self.assertNotIn(23873,self.m.bindings)
    def test_customer_watch_and_encrypted_policy_rollback(self):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        b=self.m.bindings[23872]
        with patch.object(linux_support,'seal',return_value=AESGCM(os.urandom(32))):
            self.apply('/save 23872')
            saved=self.root/'policy-23872.bin'
            self.assertNotIn(b'PrivateName',saved.read_bytes())
            self.apply('/customer 23872 تست')
            expected_expiry=self.t+1+10*86400
            self.apply('/expiry 23872 10')
            self.apply('/watch 23872 15 50 42')
            self.apply('/quiet 23872 21 5')
            self.apply('/paths_for 23872 2 1')
            row=b.policy.options
            self.assertEqual((row['customer'],row['expires'],row['quietFrom'],row['budget'],b.keys),
                             ('تست',expected_expiry,21,42,('b','a')))
            self.apply('/restore 23872')
            self.assertEqual(b.policy.options['customer'],'PrivateName')
            self.assertEqual(b.keys,('a','b'))
            saved.write_bytes(saved.read_bytes()[:-1])
            self.assertIn('پذیرفته نشد',self.send('/restore 23872')['text'])
            self.assertFalse(self.control.pending)
    def test_revocation_and_event_write_error(self):
        item=self.event('/pause 23872')
        self.assertIsNone(self.control.dispatch(item,lambda:False))
        self.assertFalse(self.control.pending)
        with patch.object(operations,'record',side_effect=OSError()):
            self.apply('/pause 23872')
        self.assertEqual(self.m.bindings[23872].blocked(),'paused')
    def test_scoped_alerts_and_diagnostics(self):
        import alerts
        self.send('/alerts on',2001)
        other=bot.Controller(self.m,threading.Lock(),self.config,lambda:self.t)
        self.assertEqual(other.subscribers,{2001})
        self.assertIn('بدون پشتیبان',self.send('/doctor',2001)['text'])
        self.assertIn('text',self.send('/history 23872',2001))
        sent=[]
        def notify():
            self.control.notify(lambda:True,lambda cfg,method,body:sent.append(body))
        with patch.object(alerts,'totals',return_value=(0,1,0,0)):
            notify()
            self.assertFalse(sent)
            notify()
            notify()
            self.assertEqual([x['chat_id'] for x in sent],[2001])
            self.assertNotIn('PrivateName',str(sent))
        self.t+=65
        with patch.object(alerts,'totals',return_value=(0,0,0,0)):
            notify()
            notify()
            self.assertIn('بازیابی',sent[-1]['text'])
        self.send('/alerts off',2001)
        self.assertFalse(self.control.subscribers)
    def test_update_offset_before_execution_and_no_replay(self):
        event=self.event('/inputs')
        calls=[]
        def fake(cfg,method,query):
            calls.append(method)
            return [event,event] if method=='getUpdates' else True
        offset=bot.cycle(self.control,0,calls.append,lambda:True,fake)
        self.assertEqual(calls,['getUpdates',event['update_id']+1,'sendMessage'])
        bot.cycle(self.control,offset,calls.append,lambda:True,fake)
        self.assertEqual(calls.count('sendMessage'),1)
        self.assertEqual(bot.cycle(self.control,0,calls.append,lambda:False,fake),0)
    def test_encrypted_pairing_and_role_validation(self):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        key=os.urandom(32)
        (self.root/'.vault').write_text(json.dumps({'seal':key.hex()}))
        with patch.object(bot,'ROOT',self.root),patch.object(bot,'CONFIG',self.root/'bot.sealed'),patch.object(
                linux_support,'seal',return_value=AESGCM(key)):
            bot.save(self.config)
            self.assertEqual(bot.read(),self.config)
            self.assertNotIn(self.config['token'].encode(),bot.CONFIG.read_bytes())
            with self.assertRaises(FileExistsError):bot.save(self.config)
            with self.assertRaises(ValueError):bot.validate(dict(self.config,viewer=[1001]))
            data=bot.CONFIG.read_bytes()
            bot.CONFIG.write_bytes(data[:-1]+bytes([data[-1]^1]))
            with self.assertRaises(Exception):bot.read()
if __name__=='__main__':unittest.main(verbosity=2)
