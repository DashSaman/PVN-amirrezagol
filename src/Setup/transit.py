"""Bounded TCP forwarding for an explicitly paired private edge or transit hop."""
import errno
import ipaddress
import json
import os
from pathlib import Path
import selectors
import signal
import socket
import stat
import time

NETWORKS=tuple(map(ipaddress.ip_network,['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','127.0.0.0/8','fc00::/7','::1/128']))

def address(value):
    ip=ipaddress.ip_address(value)
    if type(value)!=str or getattr(ip,'scope_id',None) or not any(ip in net for net in NETWORKS):
        raise ValueError('specific private unicast address required')
    return str(ip)

def port(n):
    if type(n)!=int or not 1024<=n<=65535:raise ValueError('port')
    return n

def read_private(path):
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        mode=os.fstat(f.fileno())
        if not stat.S_ISREG(mode.st_mode) or mode.st_uid!=os.geteuid() or mode.st_mode&0o077:
            raise ValueError('private profile required')
        data=f.read(16385)
        if len(data)>16384:raise ValueError('profile too large')
        return json.loads(data)

READ,WRITE=selectors.EVENT_READ,selectors.EVENT_WRITE
MAX_PAIRS=20
CHUNK=131072

class End:
    __slots__=('sock','peer','pending','eof','mask','pair')
    def __init__(self,sock,pair):
        self.sock=sock
        self.pair=pair
        self.pending=None
        self.mask=0
        self.eof=False

    def watch(self,loop,mask):
        if self.mask==mask:return
        if not mask:loop.unregister(self.sock)
        elif not self.mask:loop.register(self.sock,mask,self)
        else:loop.modify(self.sock,mask,self)
        self.mask=mask

    def interest(self,loop):
        # At most one short write is retained per direction. Stop reading its
        # source until this destination has flushed it, leaving the reverse live.
        mask=WRITE if self.pending else 0
        if not self.eof and not self.peer.pending:mask|=READ
        self.watch(loop,mask)

    def transfer(self,mask,scratch):
        if mask&WRITE and self.pending:
            try:sent=self.sock.send(self.pending)
            except BlockingIOError:return
            if not sent:raise ConnectionError('write stalled')
            self.pending=self.pending[sent:] or None
        if mask&READ and not self.eof and not self.peer.pending:
            try:n=self.sock.recv_into(scratch)
            except BlockingIOError:return
            if not n:
                self.eof=True
                self.peer.sock.shutdown(socket.SHUT_WR)
                return
            try:sent=self.peer.sock.send(scratch[:n])
            except BlockingIOError:sent=0
            if sent<n:self.peer.pending=memoryview(bytes(scratch[sent:n]))

class Pair:
    def __init__(self,client,remote):
        self.left=End(client,self)
        self.right=End(remote,self)
        self.left.peer,self.right.peer=self.right,self.left
        self.connecting=time.monotonic()+4
        self.closed=False

    def close(self,loop,live):
        if self.closed:return
        self.closed=True
        live.discard(self)
        for end in (self.left,self.right):
            end.watch(loop,0)
            end.sock.close()
            end.pending=None
            end.pair=end.peer=None

    def dispatch(self,loop,live,end,mask,scratch):
        if self.connecting:
            if self.right.sock.getsockopt(socket.SOL_SOCKET,socket.SO_ERROR):
                raise ConnectionError('upstream unavailable')
            self.connecting=None
        else:end.transfer(mask,scratch)
        if self.left.eof and self.right.eof:
            self.close(loop,live)
        else:
            self.left.interest(loop)
            self.right.interest(loop)

def run(doc):
    if doc['role'] not in ('edge','transit'):raise ValueError('hop role')
    host,peer,target=map(address,(doc['listen'],doc['peer'],doc['next']))
    if len({host,peer,target})!=3 or len({':' in a for a in (host,peer,target)})!=1:
        raise ValueError('distinct addresses in the same family required')
    public,remote=port(doc['port']),port(doc['nextPort'])
    family=socket.AF_INET6 if ':' in host else socket.AF_INET
    live=set()
    scratch=memoryview(bytearray(CHUNK))
    stopping=False
    def stop(*_):
        nonlocal stopping
        stopping=True
    with socket.socket(family) as listener, selectors.DefaultSelector() as loop:
        for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,stop)
        listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        listener.setblocking(False)
        listener.bind((host,public))
        listener.listen(32)
        loop.register(listener,READ,None)
        print('PV Network · fixed hop ready',flush=True)
        sweep=0.0
        try:
            while not stopping:
                for key,mask in loop.select(.5):
                    end=key.data
                    if end is None:
                        try:client,addr=listener.accept()
                        except (ConnectionAbortedError,BlockingIOError):continue
                        if addr[0]!=peer or len(live)>=MAX_PAIRS:
                            client.close()
                            continue
                        upstream=None
                        try:
                            upstream=socket.socket(family)
                            for sock in (client,upstream):
                                sock.setblocking(False)
                                sock.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
                            upstream.bind((host,0))
                            rc=upstream.connect_ex((target,remote))
                            if rc not in (0,errno.EINPROGRESS,errno.EWOULDBLOCK,errno.EINTR):
                                raise ConnectionError('upstream unavailable')
                            pair=Pair(client,upstream)
                            pair.right.watch(loop,WRITE)
                            live.add(pair)
                        except OSError:
                            client.close()
                            if upstream is not None:upstream.close()
                    elif end.pair is not None:
                        pair=end.pair
                        try:pair.dispatch(loop,live,end,mask,scratch)
                        except OSError:pair.close(loop,live)
                now=time.monotonic()
                if now<sweep:continue
                sweep=now+.25
                for pair in tuple(live):
                    if pair.connecting and now>=pair.connecting:pair.close(loop,live)
        finally:
            for pair in tuple(live):pair.close(loop,live)

def main(path):
    os.umask(0o077)
    run(read_private(Path(path)))
