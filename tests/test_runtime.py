"""Regression checks against a disposable unpacked panel."""
import gzip
import http.client
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import patch

ROOT=Path(sys.argv.pop(1)).resolve()
sys.path[:0]=[str(ROOT/'Setup'),str(ROOT/'vendor')]
import server, engine, resume

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        http=server.Local(('127.0.0.1',0),server.Handler)
        t=threading.Thread(target=http.serve_forever,args=(.01,),daemon=True)
        t.start()
        self.http=http
        self.addCleanup(http.server_close)
        self.addCleanup(t.join)
        self.addCleanup(http.shutdown)

    def get(self,path,**headers):
        h=http.client.HTTPConnection(*self.http.server_address,timeout=3)
        try:
            h.request('GET',path,headers={'Host':server.LOCAL,**headers})
            r=h.getresponse()
            return r.status,r.headers,r.read()
        finally:h.close()

    def test_capacity_across_roles(self):
        import bindings, transit, lanes
        m=bindings.Manager()
        self.assertEqual(resume.SESSION_LIMIT,50)
        self.assertGreaterEqual(transit.MAX_PAIRS,52)
        self.assertEqual(lanes.validate({'maxOpen':50})['maxOpen'],50)
        for pool in (m.protected_limit,m.limit):
            self.assertTrue(all(pool.acquire(False) for _ in range(50)))
            self.assertFalse(pool.acquire(False))
            for _ in range(50):pool.release()

    def test_crowd_replay_bound(self):
        with patch.object(resume.LOAD,'streams',50,create=True):
            s=resume.Stream(None,None,block=resume.MAX_BLOCK)
            for i in range(6):s.unacked[i]=(b'D',b'x')
            self.assertTrue(s.full())
            self.assertEqual(len(s.unacked),6)

    def test_plain_socket_backpressure_and_eof(self):
        import asyncio, socket
        async def run():
            a,b=socket.socketpair()
            for sock in (a,b):sock.setblocking(False)
            a.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,4096)
            link=resume.LocalEndpoint(a)
            block=b'x'*65000
            try:
                link.write(block)
                self.assertGreaterEqual(link.get_write_buffer_size(),65536)
                async def consume():
                    result=bytearray()
                    while len(result)<len(block):
                        chunk=await asyncio.get_running_loop().sock_recv(b,8192)
                        if not chunk:break
                        result.extend(chunk)
                    self.assertEqual(bytes(result),block)
                await asyncio.wait_for(asyncio.gather(link.drain(),consume()),2)
                self.assertEqual(link.get_write_buffer_size(),0)
                link.write_eof()
                self.assertEqual(await asyncio.get_running_loop().sock_recv(b,16),b'')
                b.sendall(b'response')
                self.assertEqual(await link.read(8),b'response')
                b.shutdown(socket.SHUT_WR)
                self.assertEqual(await link.read(8),b'')
            finally:
                link.close()
                b.close()
        asyncio.run(run())

    def test_static_revalidation(self):
        for name in ['app.css','console.js','ingress.js','dashboard.js','app.js']:
            with self.subTest(file=name):
                path='/'+name
                raw=(ROOT/'Setup'/name).read_bytes()
                status,h,data=self.get(path,**{'Accept-Encoding':'br, gzip'})
                self.assertEqual(status,200)
                self.assertEqual(h.get('Content-Encoding'),'gzip')
                self.assertEqual(h['Vary'],'Accept-Encoding')
                self.assertEqual(gzip.decompress(data),raw)
                self.assertLess(len(data),len(raw)*.6)
                self.assertTrue(h['ETag'])
                status,r,empty=self.get(path,**{'If-None-Match':h['ETag'],'Accept-Encoding':'gzip'})
                self.assertEqual((status,empty),(304,b''))
                self.assertFalse(r.get('Content-Length'))
                status,r,plain=self.get(path,**{'If-None-Match':h['ETag'],'Accept-Encoding':'gzip;q=0, *;q=1'})
                self.assertEqual((status,plain),(200,raw))
                self.assertIsNone(r.get('Content-Encoding'))
                self.assertNotEqual(h['ETag'],r['ETag'])

    def test_no_private_cache(self):
        for path,expected in [('/',200),('/action',404),('/../.vault',404)]:
            status,h,_=self.get(path,**{'Accept-Encoding':'gzip'})
            self.assertEqual(status,expected)
            self.assertEqual(h['Cache-Control'],'no-store')
            self.assertIsNone(h.get('ETag'))
        status,h,_=self.get('/console.js',Host='invalid.example')
        self.assertEqual(status,403)
        self.assertIsNone(h.get('ETag'))

    def test_startup_verification_does_not_encode_payload(self):
        with patch.object(engine.legacy.base64,'b64encode',side_effect=AssertionError('encoding during boot')):
            self.assertIsNone(engine.verify_binary(payload=False))
        self.assertTrue(engine.verify_binary())

    def test_closed_stream_releases_outstanding_frames(self):
        import asyncio
        async def check():
            s=resume.Stream(None,None)
            s.unacked[0]=(b'D',b'x'*65535)
            s.closed.set()
            await s.run()
            self.assertEqual(len(s.unacked),0)
        asyncio.run(check())

    def test_profile_invalidation(self):
        import tempfile, os, json, protect, linux_support
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            key=os.urandom(32)
            (root/'.vault').write_text(json.dumps({'seal':key.hex()}))
            doc,_=protect.generate('127.0.0.1',24600,24601,'DE')
            protect.install(doc,root)
            with patch.object(resume,'ROOT',root),patch.object(linux_support,'seal',return_value=AESGCM(key)):
                p=resume.current()
                self.assertIs(p,resume.current())
                with patch.object(linux_support,'seal',return_value=AESGCM(os.urandom(32))):
                    with self.assertRaises(Exception):resume.current()
                path=root/resume.NAME
                path.write_bytes(path.read_bytes()[:-1])
                with self.assertRaises(Exception):resume.current()
                path.unlink()
                self.assertIsNone(resume.current())

    def test_bulk_ack_deadline_and_fin(self):
        import asyncio
        from unittest.mock import Mock
        async def check():
            w=Mock()
            w.is_closing.return_value=False
            w.transport.get_write_buffer_size.return_value=0
            s=resume.Stream(None,w,block=resume.MAX_BLOCK)
            lane=resume.Link('one',None,w)
            acks=[]
            lane.send=lambda kind,seq:acks.append((kind,seq))
            s.links[lane.key]=lane
            block=b'x'*resume.MAX_BLOCK
            for i in range(4):await s.accept(lane,b'D',i,block)
            self.assertEqual(acks,[(b'A',4)])
            await s.accept(lane,b'D',4,block)
            await asyncio.sleep(.035)
            self.assertEqual(acks[-1],(b'A',5))
            await s.accept(lane,b'D',5,b'ok')
            self.assertEqual(acks[-1],(b'A',6))
            await s.accept(lane,b'D',6,block)
            await s.accept(lane,b'F',7,b'')
            self.assertEqual(acks[-1],(b'A',8))
            await asyncio.sleep(.025)
            self.assertEqual(len(acks),4)
            self.assertEqual(w.write.call_count,7)
        asyncio.run(check())

    def test_bulk_ack_after_removal_does_not_touch_replacement(self):
        import asyncio
        from unittest.mock import Mock
        async def check():
            w=Mock()
            w.is_closing.return_value=False
            w.transport.get_write_buffer_size.return_value=0
            s=resume.Stream(None,w,block=resume.MAX_BLOCK)
            old=resume.Link('same',None,w)
            old.send=Mock()
            s.links[old.key]=old
            await s.accept(old,b'D',0,b'x'*resume.MAX_BLOCK)
            s.remove(old)
            fresh=resume.Link('same',None,w)
            fresh.send=Mock()
            s.links[fresh.key]=fresh
            await asyncio.sleep(.035)
            old.send.assert_not_called()
            fresh.send.assert_not_called()
        asyncio.run(check())

    def test_fragmented_probe_greeting(self):
        import node
        from unittest.mock import MagicMock
        import socket
        import io
        class ShortRead(io.BytesIO):
            def read(self,n=-1):return super().read(min(n,1))
        c=MagicMock()
        c.__enter__.return_value=c
        c.makefile.return_value=ShortRead(bytes.fromhex('0500050000017f0000012345'))
        udp=MagicMock()
        udp.__enter__.return_value=udp
        def respond(_):
            packet,dest=udp.sendto.call_args.args
            return packet[:12]+bytes.fromhex('81800001000100000000'),dest
        udp.recvfrom.side_effect=respond
        with patch.object(socket,'create_connection',return_value=c),patch.object(socket,'socket',return_value=udp),patch.object(sys,'argv',['probe','20001']):
            exec(node.DNS_TEST,{})
        udp.sendto.assert_called_once()

if __name__=='__main__':unittest.main(verbosity=2)
