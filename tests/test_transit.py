"""Exercise the actual fixed-hop CLI over loopback, with no external route."""
import json
import os
from pathlib import Path
import select
import socket
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(sys.argv.pop(1)).resolve()

class RelayTest(unittest.TestCase):
    def setUp(self):
        if os.stat('/proc/self/ns/net').st_ino==os.stat('/proc/1/ns/net').st_ino:
            self.fail('requires unshare -n with loopback up')
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        server=socket.socket()
        self.addCleanup(server.close)
        server.settimeout(4)
        server.bind(('127.0.0.3',0))
        server.listen()
        self.server=server
        with socket.socket() as test:
            test.bind(('127.0.0.2',0))
            self.addr=test.getsockname()
        cfg=Path(tmp.name)/'hop.json'
        cfg.write_text(json.dumps(dict(role='edge',listen=self.addr[0],peer='127.0.0.1',
                    next='127.0.0.3',port=self.addr[1],nextPort=server.getsockname()[1])))
        cfg.chmod(0o600)
        self.child=subprocess.Popen([sys.executable,'-I','-B',ROOT/'Setup/protect.py','hop',cfg],stdout=subprocess.PIPE)
        self.addCleanup(self.stop)
        self.assertTrue(select.select([self.child.stdout],[],[],5)[0])
        self.assertIn(b'ready',self.child.stdout.readline())
    def stop(self):
        self.child.terminate()
        try:self.child.wait(3)
        except subprocess.TimeoutExpired:
            self.child.kill()
            self.child.wait()
            self.fail('delayed shutdown')
        finally:self.child.stdout.close()

    def pair(self):
        c=socket.create_connection(self.addr,5,source_address=('127.0.0.1',0))
        self.addCleanup(c.close)
        s,peer=self.server.accept()
        self.addCleanup(s.close)
        self.assertEqual('127.0.0.2',peer[0])
        s.settimeout(5)
        return c,s

    @staticmethod
    def read(sock,total):
        data=bytearray()
        while len(data)<total:
            block=sock.recv(min(131072,total-len(data)))
            if not block:raise EOFError('short read at '+str(len(data)))
            data.extend(block)
        return data

    def test_half_close_then_delayed_response(self):
        c,s=self.pair()
        c.sendall(b'request')
        c.shutdown(socket.SHUT_WR)
        self.assertEqual(b'request',self.read(s,7))
        self.assertEqual(b'',s.recv(1))
        s.sendall(b'final result')
        s.shutdown(socket.SHUT_WR)
        self.assertEqual(b'final result',self.read(c,12))
        self.assertEqual(b'',c.recv(1))

    def test_backpressure_and_concurrent_peer(self):
        import concurrent.futures
        c,s=self.pair()
        c2,s2=self.pair()
        payload=os.urandom(8<<20)
        with concurrent.futures.ThreadPoolExecutor(1) as pool:
            future=pool.submit(c.sendall,payload)
            s2.sendall(b'ok')
            self.assertEqual(self.read(c2,2),b'ok')
            self.assertEqual(self.read(s,len(payload)),payload)
            future.result(timeout=3)
    def test_reject_other_peer(self):
        with socket.create_connection(self.addr,2,source_address=('127.0.0.4',0)) as c:
            self.assertEqual(c.recv(1),b'')
        self.assertFalse(select.select([self.server],[],[],.15)[0])

if __name__=='__main__':unittest.main(verbosity=2)
