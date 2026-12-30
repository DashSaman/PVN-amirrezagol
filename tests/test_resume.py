"""Isolated Linux only. Test through real panel listeners and two independent SOCKS relays."""
import asyncio as aio
import os
import socket
import time
import unittest
from unittest.mock import patch
from pathlib import Path
import sys
import tempfile
import json
import secrets

if __name__=='__main__':
    root=Path(sys.argv.pop(1)).resolve()
    sys.path[:0]=[str(root/'Setup'),str(root/'vendor')]
import resume,stream_lab,protect,bindings,engine

class ProtectionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        aio.get_running_loop().set_debug(False)
        self.lab=await stream_lab.Lab().__aenter__()
        self.manager=bindings.Manager()
        self.manager.catalog=self.lab
        self.patch=patch.object(bindings,'protected_profile',return_value=self.lab.profile)
        self.patch.start()
        self.clients=[]
        for port in range(23400,23700):
            with socket.socket() as sock:
                try:sock.bind(('127.0.0.1',port))
                except OSError:continue
            self.port=port
            break
    async def asyncTearDown(self):
        for r,w in self.clients:w.close()
        for b in self.manager.bindings.values():
            await stream_lab.until(lambda b=b:not b.handling,12)
            await aio.to_thread(b.remove)
        await aio.to_thread(self.manager.close)
        self.patch.stop()
        await self.lab.__aexit__()
    async def bind(self,keys=('a','b'),revision='new',**opts):
        body=dict(port=self.port,confirmed=True,revision=revision,targets=list(keys),
                  options={'protected':True,**opts})
        return await aio.to_thread(self.manager.handle,'ha-bind',body,None)
    async def start(self):
        pair=await aio.open_connection('127.0.0.1',self.port)
        self.clients.append(pair)
        return pair
    async def echo(self,pair,data):
        r,w=pair
        w.write(data)
        await w.drain()
        self.assertEqual(await aio.wait_for(r.readexactly(len(data)),6),data)
    async def finish(self,pair):
        r,w=pair
        w.write_eof()
        self.assertEqual(await aio.wait_for(r.read(1),5),b'')
    async def test_telegram_pause_drains_only_new_connections_while_standby_takes_over(self):
        import bot,threading,secrets
        await self.bind()
        pair=await self.start()
        await self.echo(pair,b'warm')
        b=self.manager.bindings[self.port]
        await stream_lab.until(lambda:b.snapshot()['readyStreams']==1)
        cfg=dict(token='123456:'+secrets.token_urlsafe(27),admin=[1234],viewer=[],
                 epoch=secrets.token_hex(16),since=int(time.time())-10)
        control=bot.Controller(self.manager,threading.Lock(),cfg)
        async def change(op):
            def action():
                req=control.command(1234,[op,str(self.port)],time.time())
                confirm=req['reply_markup']['inline_keyboard'][0][0]['callback_data'].split()
                return control.command(1234,confirm,time.time())
            self.assertIn('انجام شد',(await aio.to_thread(action))['text'])
        with tempfile.TemporaryDirectory() as state,patch.dict(os.environ,STATE_DIRECTORY=state):
            await change('/pause')
            self.assertEqual(b.blocked(),'paused')
            rejected,_=await self.start()
            self.assertEqual(await aio.wait_for(rejected.read(1),3),b'')
            self.lab.paths['a'].fail()
            await self.echo(pair,b'during pause')
            self.assertEqual(self.lab.accepts,1)
            await change('/resume')
            self.assertIsNone(b.blocked())
            await self.echo(pair,b'after resume')
            await self.finish(pair)
            self.assertEqual(self.lab.accepts,1)
            self.assertEqual(b.snapshot()['migrations'],1)
            self.lab.paths['a'].cut=False
            second=await self.start()
            await self.echo(second,b'new session')
            await self.finish(second)
            self.assertEqual(self.lab.accepts,2)
    async def test_close_after_both_fin_records_does_not_promote_idle_standby(self):
        class Writer:
            def __init__(self):self.transport=self
            def abort(self):pass
        stream=resume.Stream(None,None)
        live=resume.Link('a',None,Writer())
        spare=resume.Link('b',None,Writer())
        stream.links={'a':live,'b':spare}
        stream.last_primary='a'
        stream.primary=live
        stream.local_fin=stream.peer_fin=True
        stream.check_done()
        stream.remove(live)
        self.assertIsNone(stream.primary)
        self.assertEqual(stream.swaps,0)
        self.assertEqual(list(stream.links),['b'])
        with self.assertRaises(ConnectionError):stream.attach(live)
    async def test_real_listener_fails_over_mid_write_with_no_second_backend(self):
        await self.bind()
        b=self.manager.bindings[self.port]
        r,w=await self.start()
        await stream_lab.until(lambda:b.snapshot()['readyStreams']==1)
        data=os.urandom(2**21)
        w.write(data)
        await w.drain()
        first=await r.readexactly(4096)
        self.lab.paths['a'].fail()
        self.assertEqual(first+await aio.wait_for(r.readexactly(len(data)-len(first)),10),data)
        await self.echo((r,w),b'after fault')
        await self.finish((r,w))
        self.assertEqual(self.lab.accepts,1)
        self.assertEqual(self.lab.bytes,len(data)+11)
        self.assertEqual(b.snapshot()['migrations'],1)
        self.assertEqual(b.snapshot()['bytes'],2*(len(data)+11))
    async def test_silent_loss_and_repaired_standby(self):
        await self.bind()
        b=self.manager.bindings[self.port]
        pair=await self.start()
        await self.echo(pair,b'warm')
        await stream_lab.until(lambda:b.snapshot()['readyStreams']==1)
        self.lab.paths['a'].blackhole=True
        start=time.monotonic()
        await self.echo(pair,os.urandom(64000))
        elapsed=time.monotonic()-start
        self.lab.paths['a'].blackhole=False
        await stream_lab.until(lambda:b.snapshot()['readyStreams']==1)
        self.lab.paths['b'].fail()
        await self.echo(pair,b'back')
        self.assertLess(elapsed,1.3)
        self.assertEqual(b.snapshot()['migrations'],2)
        self.assertEqual(self.lab.accepts,1)
        await self.finish(pair)
    async def test_mirror_delivers_once_across_silent_and_hard_failures(self):
        await self.bind(mirror=True)
        binding=self.manager.bindings[self.port]
        pair=await self.start()
        await stream_lab.until(lambda:binding.snapshot()['readyStreams']==1)
        await self.echo(pair,os.urandom(65536))
        self.lab.paths['a'].blackhole=True
        await self.echo(pair,os.urandom(262144))
        await stream_lab.until(lambda:binding.snapshot()['migrations']==1)
        self.lab.paths['a'].blackhole=False
        await stream_lab.until(lambda:binding.snapshot()['readyStreams']==1)
        self.lab.paths['b'].fail()
        await self.echo(pair,os.urandom(65536))
        await stream_lab.until(lambda:binding.snapshot()['migrations']==2)
        await self.finish(pair)
        self.assertEqual(self.lab.accepts,1)
        self.assertEqual(self.lab.bytes,393216)
        self.assertEqual(binding.snapshot()['bytes'],2*self.lab.bytes)
        self.assertEqual(binding.snapshot()['interrupted'],0)
    async def test_gone_relay_must_never_open_a_second_backend(self):
        with patch.object(resume,'GRACE',.75):
            await self.bind(mirror=True)
            binding=self.manager.bindings[self.port]
            pair=await self.start()
            await self.echo(pair,b'once')
            await stream_lab.until(lambda:binding.snapshot()['readyStreams']==1)
            await aio.wait_for(self.lab.relay.close(),3)
            self.lab.relay=await resume.Relay(resume.Profile(self.lab.remote,True)).start()
            await stream_lab.until(lambda:binding.snapshot()['interrupted']==1,4)
            self.assertEqual(self.lab.accepts,1)
            self.assertEqual(self.lab.relay.accepted,0)
            self.assertEqual(await aio.wait_for(pair[0].read(1),1),b'')
    async def test_parallel_streams_are_isolated_and_live_edit_drains(self):
        rev=(await self.bind(strategy='spread'))['inputs'][0]['revision']
        b=self.manager.bindings[self.port]
        peers=[await self.start() for _ in range(3)]
        await stream_lab.until(lambda:b.snapshot()['readyStreams']==3)
        await aio.gather(*(self.echo(p,os.urandom(2000)) for p in peers))
        with self.assertRaises(engine.SetupError):await self.bind(revision=rev,protected=False)
        await self.bind(('b','a'),revision=rev,customer='edited')
        self.lab.paths['a'].fail()
        await aio.gather(*(self.echo(p,os.urandom(100000+i)) for i,p in enumerate(peers)))
        self.assertEqual(self.lab.accepts,3)
        await aio.gather(*(self.finish(p) for p in peers))
    async def test_temporary_loss_of_both_lanes_keeps_same_peer(self):
        await self.bind()
        b=self.manager.bindings[self.port]
        pair=await self.start()
        await self.echo(pair,b'initial')
        await stream_lab.until(lambda:b.snapshot()['readyStreams']==1)
        for p in self.lab.paths.values():p.fail()
        await aio.sleep(.35)
        self.lab.paths['b'].cut=False
        await self.echo(pair,b'new data after both went away')
        self.assertEqual(self.lab.accepts,1)
        await self.finish(pair)
    async def test_all_lost_deadline_fails_closed(self):
        with patch.object(resume,'GRACE',.6):
            await self.bind()
            b=self.manager.bindings[self.port]
            pair=await self.start()
            await self.echo(pair,b'before')
            await stream_lab.until(lambda:b.snapshot()['readyStreams']==1)
            for p in self.lab.paths.values():p.fail()
            await stream_lab.until(lambda:b.snapshot()['interrupted']==1,4)
            self.assertEqual(self.lab.accepts,1)
            self.assertEqual(await aio.wait_for(pair[0].read(1),1),b'')
    async def test_v6_relay_and_operator_labels(self):
        sock=socket.socket(socket.AF_INET6)
        with sock:
            sock.bind(('::1',0))
            port=sock.getsockname()[1]
        local,remote=protect.generate('::1',port,self.lab.remote['backend'],'DE')
        protect.register(local,['24321:Local A','24322:Local B'])
        profile=resume.Profile(local,False)
        self.assertEqual(profile.labels['forward-24321'],'Local A')
        with self.assertRaises(ValueError):protect.register(local,['24321:f','24321:g'])
        with self.assertRaises(ValueError):protect.register(local,['24321:<invalid>'])
        relay=resume.Relay(resume.Profile(remote,True))
        with self.assertRaises(ValueError):await relay.start('::')
        await relay.start('::1')
        try:
            r,w=await aio.open_connection('::1',port,ssl=profile.ctx,server_hostname='relay.pvn.invalid')
            try:self.assertEqual(await resume.handshake(r,w,b'T',resume.EMPTY),resume.EMPTY)
            finally:resume.stop(w)
            self.assertEqual(relay.accepted,0)
        finally:await relay.close()

    async def exercise_frames(self,size):
        await self.bind()
        pair=await self.start()
        blob=os.urandom(3*65535+17)
        await self.echo(pair,blob)
        binding=self.manager.bindings[self.port]
        await stream_lab.until(lambda:binding.snapshot()['readyStreams']==1)
        stream=next(iter(self.lab.relay.sessions.values()))[1]
        self.assertEqual(stream.block,size)
        self.lab.paths['a'].fail()
        await self.echo(pair,blob)
        await self.finish(pair)
        await stream_lab.until(lambda:not binding.handling)
        stats=binding.snapshot()
        self.assertEqual(stats['uploaded'],len(blob)*2)
        self.assertEqual(stats['downloaded'],len(blob)*2)
        self.assertEqual(stats['bytes'],len(blob)*4)
        self.assertEqual(self.lab.accepts,1)
        self.assertEqual(stats['interrupted'],0)
    async def test_shared_stream_worker_stops_at_last_release_and_reopens(self):
        group=self.manager.stream_loop
        with group.borrow() as first:
            with group.borrow() as second:
                self.assertIs(first,second)
                self.assertEqual(group.users,2)
                self.assertEqual(aio.run_coroutine_threadsafe(aio.sleep(.01,result=True),first).result(2),True)
            self.assertFalse(first.is_closed())
        self.assertTrue(first.is_closed())
        self.assertIsNone(group.worker)
        with group.borrow() as other:self.assertIsNot(first,other)
        self.assertTrue(other.is_closed())

    async def test_extra_replay_budget_is_bounded_and_reusable(self):
        streams=[resume.Stream(None,None,block=resume.MAX_BLOCK) for _ in range(4)]
        legacy=resume.Stream(None,None)
        try:
            for s in [legacy]+streams:
                self.assertFalse(s.full())
                self.assertEqual(s.window,resume.WINDOW)
                for seq in range(resume.WINDOW):s.unacked[seq]=(b'D',b'x')
            self.assertTrue(legacy.full())
            self.assertEqual([s.full() for s in streams],[False,False,False,True])
            streams[0].shrink()
            streams[0].shrink()
            self.assertFalse(streams[-1].full())
            self.assertTrue(streams[0].full())
        finally:
            for s in streams:s.shrink()
    async def test_crowding_drains_extra_frames_without_losing_replay(self):
        s=resume.Stream(None,None,block=resume.MAX_BLOCK)
        try:
            for seq in range(resume.WINDOW):s.unacked[seq]=(b'D',b'x')
            self.assertFalse(s.full())
            self.assertEqual(s.window,resume.BULK_WINDOW)
            s.unacked[resume.WINDOW]=(b'D',b'y')
            with patch.object(resume.LOAD,'streams',3,create=True):
                before=list(s.unacked.items())
                self.assertTrue(s.full())
                self.assertEqual(list(s.unacked.items()),before)
                for _ in range(2):s.unacked.popitem(last=False)
                self.assertFalse(s.full())
                self.assertEqual(s.window,resume.WINDOW)
        finally:s.shrink()
    async def test_negotiated_bulk_works_after_failover(self):
        await self.exercise_frames(65535)
    async def test_legacy_relay_limits_both_directions(self):
        self.lab.relay.profile.ctx.set_alpn_protocols([])
        await self.exercise_frames(16384)
    async def test_legacy_client_limits_both_directions(self):
        self.lab.profile.ctx.set_alpn_protocols([])
        await self.exercise_frames(16384)
    async def test_cancelled_connector_releases_late_socket(self):
        import threading
        start,release=threading.Event(),threading.Event()
        peer,late=socket.socketpair()
        def slow(*args):
            start.set()
            release.wait(2)
            return late
        with peer,late,patch.object(resume,'tunnel',side_effect=slow):
            c=resume.Client(self.lab.profile,self.lab.open,['a'])
            dialing=aio.create_task(c.dial('a',b'J'))
            await stream_lab.until(start.is_set)
            dialing.cancel()
            release.set()
            with self.assertRaises(aio.CancelledError):await dialing
            self.assertEqual(late.fileno(),-1)

    async def test_auth_and_country_fail_closed(self):
        with self.assertRaises(engine.SetupError):await self.bind(('a',))
        foreign,_=protect.generate('127.0.0.1',self.lab.profile.port,self.lab.remote['backend'],'DE')
        with patch.object(bindings,'protected_profile',return_value=resume.Profile(foreign,False)):
            with self.assertRaises(engine.SetupError):await self.bind()
        with patch.object(self.lab.profile,'country','FI'):
            with self.assertRaises(engine.SetupError):await self.bind()
        self.assertEqual(self.lab.accepts,0)
        self.assertFalse(self.manager.bindings)
    async def test_unknown_join_never_opens_service(self):
        c=resume.Client(self.lab.profile,self.lab.open,['a'])
        c.token=secrets.token_bytes(32)
        with self.assertRaises((OSError,EOFError)):await c.dial('a',b'J')
        self.assertEqual(self.lab.accepts,0)
    async def test_auth_profile_is_sealed_and_cannot_overwrite(self):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        import linux_support
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            key=os.urandom(32)
            (root/'.vault').write_text(json.dumps({'seal':key.hex()}))
            protect.install(self.lab.panel,root)
            with self.assertRaises(FileExistsError):protect.install(self.lab.panel,root)
            f=root/resume.NAME
            self.assertNotIn(b'PRIVATE KEY',f.read_bytes())
            with patch.object(resume,'ROOT',root),patch.object(linux_support,'seal',return_value=AESGCM(key)):
                self.assertEqual(resume.current().country,'DE')
                f.write_bytes(f.read_bytes()[:-1])
                with self.assertRaises(Exception):resume.current()

if __name__=='__main__':unittest.main(verbosity=2)
