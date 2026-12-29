"""Two-lane continuity experiment. Only paired local test sockets are created.

The sender retains one outstanding record per direction. The receiver commits a
sequence number once, even when its ACK disappears. This is a bounded test of
a cooperative relay, not a way to resume arbitrary third-party TCP sessions.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, suppress
import os
import socket
import struct
import threading
import time

HEADER=struct.Struct('!II')
ACK=struct.Struct('!I')
CHUNK=8192
ROUNDS=6
MAX_SECONDS=2
_lock=threading.Lock()
_last=-100.0

def read_exact(sock,n):
    out=bytearray()
    while len(out)<n:
        chunk=sock.recv(n-len(out))
        if not chunk:raise EOFError()
        out.extend(chunk)
    return bytes(out)

def pair(stack):
    """The peer must match the connector we just created, including its port."""
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as listener:
        listener.settimeout(MAX_SECONDS)
        listener.bind(('127.0.0.1',0))
        listener.listen(1)
        client=stack.enter_context(socket.create_connection(listener.getsockname(),timeout=MAX_SECONDS))
        peer,addr=listener.accept()
        stack.enter_context(peer)
        if addr!=client.getsockname() or peer.getsockname()!=client.getpeername():
            raise ConnectionError('unpaired')
    for s in (client,peer):
        s.settimeout(MAX_SECONDS)
        s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
    return client,peer

def drop(sock):
    with suppress(OSError):sock.shutdown(socket.SHUT_RDWR)

class Direction:
    """One bounded, ordered sender and two receive lanes for a single direction."""
    def __init__(self,source,sink,links,cut):
        self.source,self.sink,self.links,self.cut=source,sink,links,cut
        self.lock=threading.Lock()
        self.next=0
        self.closed=False
        self.switched=0
        self.duplicates=0
        self.resume_ms=None

    def send(self):
        seq=0
        lane=0
        while True:
            payload=self.source.recv(CHUNK)
            frame=HEADER.pack(seq,len(payload))+payload
            start=time.monotonic()
            while True:
                conn=self.links[lane][0]
                try:
                    conn.sendall(frame)
                    if ACK.unpack(read_exact(conn,ACK.size))[0]!=seq:raise ConnectionError('wrong ack')
                    if lane and self.resume_ms is None:
                        self.resume_ms=round((time.monotonic()-start)*1000,3)
                    break
                except (OSError,EOFError):
                    drop(conn)
                    if lane+1==len(self.links):raise ConnectionError('all test lanes closed') from None
                    lane+=1
                    self.switched+=1
            if not payload:return
            seq+=1

    def receive(self,lane):
        conn=self.links[lane][1]
        try:
            while True:
                seq,size=HEADER.unpack(read_exact(conn,HEADER.size))
                if size>CHUNK:raise ValueError('oversize')
                payload=read_exact(conn,size)
                with self.lock:
                    if seq==self.next and not self.closed:
                        if payload:self.sink.sendall(payload)
                        else:
                            self.sink.shutdown(socket.SHUT_WR)
                            self.closed=True
                        self.next+=1
                    elif seq==self.next-1:
                        self.duplicates+=1
                    else:raise ValueError('out of order')
                # Lose the first lane after delivery, before the sender gets its ACK.
                if lane==0 and seq==self.cut:
                    drop(conn)
                    return
                conn.sendall(ACK.pack(seq))
                if not payload:return
        except (OSError,EOFError):
            drop(conn)
            if lane==len(self.links)-1 and not self.closed:raise

def experiment():
    with ExitStack() as stack:
        app,left=pair(stack)
        right,service=pair(stack)
        up=Direction(left,right,[pair(stack),pair(stack)],2)
        down=Direction(right,left,[pair(stack),pair(stack)],3)
        sent=os.urandom(CHUNK*ROUNDS)
        with ThreadPoolExecutor(max_workers=6,thread_name_prefix='pvn-loop') as pool:
            jobs=[pool.submit(d.receive,i) for d in (up,down) for i in (0,1)]
            jobs.extend(pool.submit(d.send) for d in (up,down))
            try:
                for pos in range(0,len(sent),CHUNK):
                    block=sent[pos:pos+CHUNK]
                    app.sendall(block)
                    request=read_exact(service,len(block))
                    if request!=block:raise ValueError('changed request')
                    service.sendall(request[::-1])
                    if read_exact(app,len(block))!=block[::-1]:raise ValueError('changed reply')
                app.shutdown(socket.SHUT_WR)
                if service.recv(1):raise ValueError('extra request')
                service.shutdown(socket.SHUT_WR)
                if app.recv(1):raise ValueError('extra reply')
                for task in jobs:task.result(timeout=MAX_SECONDS)
            finally:
                for s in (app,left,right,service):drop(s)
                for d in (up,down):
                    for a,b in d.links:drop(a);drop(b)
        if not all(d.closed and d.switched==d.duplicates==1 and d.resume_ms is not None for d in (up,down)):
            raise ValueError('incomplete failover')
        return dict(scope='loopback',verified=True,eachWay=len(sent),switches=2,duplicatesSuppressed=2,
                    resumeMs=[up.resume_ms,down.resume_ms],rounds=ROUNDS)

def run():
    global _last
    with _lock:
        if time.monotonic()-_last<10:return None
        _last=time.monotonic()
        import asyncio, stream_lab
        result=asyncio.run(asyncio.wait_for(stream_lab.exercise(),12))
        check=experiment()
        result['duplicatesSuppressed']=check['duplicatesSuppressed']
        result['ackTestBytes']=check['eachWay']
        return result
