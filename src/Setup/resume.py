"""PV Network continuity for opt-in fixed-service TCP inputs.

Each authenticated link carries both directions of one stream. Only the original
OPEN creates a backend socket. JOIN cannot create a session or change its target.
"""
import asyncio as aio
from collections import OrderedDict
from contextlib import suppress
import ipaddress
import json
from pathlib import Path
import re
import secrets
import socket
import ssl
import struct
import tempfile
import threading
import time

HEADER=struct.Struct('!cQH')
LEGACY_BLOCK=16384
MAX_BLOCK=65535
WINDOW=16
BULK_WINDOW=128
# A busy path may borrow just under 7 MiB of replay space. Do not reserve buffers
# up front or let every long-lived connection claim an expanded window.
BULK_SLOTS=threading.BoundedSemaphore(3)
BULK_ALPN='pvn2-bulk-1'
# All active streams of one controller share its event-loop thread. A relay
# behaves the same. Never hold a cross-thread lock in the packet path.
LOAD=threading.local()

def crowded():
    return getattr(LOAD,'streams',0)>=3

def negotiated_block(writer):
    # Old peers advertise no ALPN. Every JOIN must match the initial OPEN,
    # including on a replay after loss of the first path.
    tls=writer.get_extra_info('ssl_object')
    return MAX_BLOCK if tls.selected_alpn_protocol()==BULK_ALPN else LEGACY_BLOCK
BEAT=.35
DEAD=1.6
GRACE=8
SETUP=5
HELLO=b'PVN2'
EMPTY=bytes(32)
NAME='protected-input.sealed'
LABEL=b'PVNetwork/Community/protected-input/v1'
ROOT=Path(__file__).resolve().parents[1]
SESSION_LIMIT=50
# Share 300 normal frames per event loop. Previously borrowed bulk slots
# drain by ACK and are never truncated when other sessions join.
SHARED_FRAMES=300

def stop(w):
    if w is not None:
        with suppress(Exception):w.transport.abort()

def valid_port(value):
    return type(value) is int and 1024<=value<=65535

class Profile:
    def __init__(self,data,server):
        self.server=server
        if data['role']!=('relay' if server else 'panel'):raise ValueError('role')
        self.country=data['country']
        if not re.fullmatch('[A-Z]{2}',self.country) or self.country in ('IR','XX','ZZ'):
            raise ValueError('country')
        import fabric
        self.mesh=fabric.paths(data.get('mesh'))
        self.peers=frozenset(map(fabric.address,data.get('peers',[])))
        if self.mesh and server or self.peers and not server:raise ValueError('role')
        self.port=data['port']
        address=ipaddress.ip_address(data['host'])
        if address.is_multicast or address.is_unspecified or getattr(address,'scope_id',None):
            raise ValueError('single relay address required')
        self.host=str(address)
        self.backend=data.get('backend') if server else None
        ports=data.get('forwards',[]) if not server else []
        if not isinstance(ports,list) or len(ports)>8 or any(not valid_port(n) for n in ports) or len(set(ports))!=len(ports):
            raise ValueError('forward ports')
        self.forwards={'forward-'+str(n):n for n in ports}
        self.labels=data.get('labels',{})
        if not isinstance(self.labels,dict) or not set(self.labels)<=self.forwards.keys() or any(
            not isinstance(v,str) or not re.fullmatch(r'[\w .+\-\u200c]{1,28}',v) or not v.strip()
            for v in self.labels.values()):
            raise ValueError('invalid forward label')
        if not valid_port(self.port) or server and (not valid_port(self.backend) or self.backend==self.port):
            raise ValueError('port')
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
        ctx.minimum_version=ssl.TLSVersion.TLSv1_3
        ctx.verify_mode=ssl.CERT_REQUIRED
        ctx.set_alpn_protocols([BULK_ALPN])
        ctx.load_verify_locations(cadata=data['ca'])
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'id.pem'
            with open(f,'x') as out:out.write(data['cert']+data['key'])
            ctx.load_cert_chain(f)
        self.ctx=ctx

# One immutable TLS context for the current enrolled profile. Always
# authenticate the sealed file before reuse, even if its length is unchanged.
_profile_lock=threading.Lock()
_cached=None

def current():
    global _cached
    import linux_support
    with _profile_lock:
        try:blob=(ROOT/NAME).read_bytes()
        except FileNotFoundError:
            _cached=None
            return None
        try:
            if len(blob)>16412:raise ValueError('oversized profile')
            decoded=linux_support.seal().decrypt(blob[:12],blob[12:],LABEL)
            if _cached is None or _cached[0]!=blob:
                _cached=(blob,Profile(json.loads(decoded),False))
            return _cached[1]
        except Exception:
            _cached=None
            raise

class Link:
    def __init__(self,key,reader,writer):
        self.key=key
        self.reader=reader
        self.writer=writer
        self.last=time.monotonic()
        self.pending_ping=None
        self.ack_timer=None
        self.ack_count=0
        self.rtt=.1
        self.task=None

    def send(self,kind,seq=0,payload=b''):
        if self.writer.is_closing() or self.writer.transport.get_write_buffer_size()>MAX_BLOCK*(BULK_WINDOW+2):
            raise ConnectionError('backpressure')
        self.writer.write(HEADER.pack(kind,seq,len(payload))+payload)

class Stream:
    def __init__(self,source,sink,notify=None,rate=0,mirror=False,block=LEGACY_BLOCK):
        self.block=block
        self.mirror=mirror
        self.source,self.sink=source,sink
        self.notify=notify or (lambda *args:None)
        self.rate=rate
        self.next_send=self.next_recv=0
        self.unacked=OrderedDict()
        self.window=WINDOW
        self.links={}
        self.primary=None
        self.last_primary=None
        self.stalled=time.monotonic()
        self.wake=aio.Event()
        self.repair=aio.Event()
        self.relay_side=notify is None
        self.closed=aio.Event()
        self.receive_lock=aio.Lock()
        self.local_fin=self.peer_fin=False
        self.clean=False
        self.swaps=self.duplicates=0
        self.finish_at=None
        self.recovery=None
        self.last_ack=time.monotonic()
        self.last_switch=0.
        self.retry_after={}

    def full(self):
        if crowded():
            # Shrinking changes admission only. Outstanding sequences stay
            # available for replay until a valid cumulative ACK releases them.
            if len(self.unacked)>=min(WINDOW,SHARED_FRAMES//LOAD.streams):return True
            self.shrink()
            return False
        if len(self.unacked)<self.window:return False
        if self.block==MAX_BLOCK and self.window==WINDOW and BULK_SLOTS.acquire(False):
            self.window=BULK_WINDOW
            return False
        return True

    def shrink(self):
        if self.window!=WINDOW:
            self.window=WINDOW
            BULK_SLOTS.release()

    def attach(self,lane):
        if self.closed.is_set() or self.finish_at is not None or lane.key in self.links or len(self.links)>=2:
            raise ConnectionError('session unavailable')
        self.links[lane.key]=lane
        lane.task=aio.create_task(self.listen(lane))
        if self.primary is None:self.promote()
        elif self.mirror:
            try:
                for seq,(kind,data) in self.unacked.items():lane.send(kind,seq,data)
            except (OSError,RuntimeError):
                self.remove(lane)
                raise
        self.wake.set()

    def promote(self):
        while self.links:
            lane=next(iter(self.links.values()))
            try:
                if self.last_primary is not None:
                    lane.send(b'S')
                    self.last_switch=self.last_ack=time.monotonic()
                for seq,(kind,payload) in self.unacked.items():lane.send(kind,seq,payload)
            except (OSError,RuntimeError):
                self.cancel_ack(lane)
                self.links.pop(lane.key,None)
                stop(lane.writer)
                continue
            self.primary=lane
            self.stalled=None
            if self.last_primary is not None:
                self.swaps+=1
                self.notify('switch',self.last_primary,lane.key)
            self.last_primary=lane.key
            self.wake.set()
            return
        if self.stalled is None:self.stalled=time.monotonic()

    def remove(self,lane):
        if self.links.get(lane.key) is not lane:return
        self.cancel_ack(lane)
        del self.links[lane.key]
        self.repair.set()
        now=time.monotonic()
        self.retry_after={k:t for k,t in self.retry_after.items() if t>now}
        if len(self.retry_after)<16:self.retry_after[lane.key]=now+.6
        self.notify("ready",len(self.links))
        stop(lane.writer)
        if lane is self.primary:
            self.primary=None
            # Both FIN records have been acknowledged. A peer may close its
            # first TLS connection before our drain timer expires.
            if self.finish_at is None and not self.closed.is_set():
                self.recovery=time.monotonic()
                self.promote()
        self.wake.set()

    def check_done(self):
        if self.peer_fin and self.local_fin and not self.unacked and self.finish_at is None:
            self.finish_at=time.monotonic()+.5

    @staticmethod
    def cancel_ack(lane):
        if lane.ack_timer is not None:
            lane.ack_timer.cancel()
            lane.ack_timer=None
        lane.ack_count=0

    def flush_ack(self,lane):
        self.cancel_ack(lane)
        if self.closed.is_set() or self.links.get(lane.key) is not lane:return
        try:lane.send(b'A',self.next_recv)
        except (OSError,RuntimeError):self.remove(lane)

    def acknowledge(self,lane,size):
        # Cumulative ACKs only cover bytes already accepted by the sink.
        # Small exchanges, legacy peers and FIN keep immediate replies.
        if self.block==MAX_BLOCK and size>=16384 and lane.ack_count<3:
            lane.ack_count+=1
            if lane.ack_timer is None:
                lane.ack_timer=aio.get_running_loop().call_later(.008,self.flush_ack,lane)
        else:self.flush_ack(lane)

    async def accept(self,lane,kind,seq,payload):
        async with self.receive_lock:
            if seq<self.next_recv:
                self.duplicates+=1
                self.notify('duplicate',1)
            elif seq>self.next_recv or self.peer_fin:
                raise ValueError('gap or data after FIN')
            else:
                try:
                    if kind==b'F':
                        self.sink.write_eof()
                        self.peer_fin=True
                    else:
                        self.sink.write(payload)
                        if self.sink.is_closing() or self.sink.transport.get_write_buffer_size()>=65536:
                            await aio.wait_for(self.sink.drain(),30)
                        self.notify('bytes',len(payload),'down')
                    self.next_recv+=1
                except (OSError,RuntimeError,aio.TimeoutError):
                    self.closed.set()
                    return
            self.acknowledge(lane,len(payload))
            self.check_done()

    async def listen(self,lane):
        try:
            while not self.closed.is_set():
                kind,seq,n=HEADER.unpack(await lane.reader.readexactly(HEADER.size))
                if n>self.block or (kind==b'D')!=bool(n):raise ValueError('size')
                data=await lane.reader.readexactly(n) if n else b''
                if kind in (b'D',b'F'):
                    await self.accept(lane,kind,seq,data)
                elif kind==b'A':
                    if seq>self.next_send:raise ValueError('ack')
                    # Outstanding sequence numbers form one consecutive suffix.
                    # Delayed duplicate ACKs on the mirror do not advance it.
                    count=seq-(self.next_send-len(self.unacked))
                    if count<=0:continue
                    self.last_ack=time.monotonic()
                    if lane.pending_ping is None:lane.last=self.last_ack
                    for _ in range(count):self.unacked.popitem(last=False)
                    if len(self.unacked)<=WINDOW//2:self.shrink()
                    if self.recovery is not None and lane is self.primary:
                        self.notify('recovery',round(1000*(time.monotonic()-self.recovery),2))
                        self.recovery=None
                    self.wake.set()
                    self.check_done()
                elif kind==b'S':
                    if self.links.get(lane.key) is lane and self.primary and self.primary is not lane:
                        self.remove(self.primary)
                elif kind==b'P':
                    lane.send(b'R',seq)
                    if lane.pending_ping is None:lane.last=time.monotonic()
                elif kind==b'R':
                    if seq==lane.pending_ping:
                        lane.rtt=.75*lane.rtt+.25*((time.monotonic_ns()-seq)/1e9)
                        lane.last=time.monotonic()
                        lane.pending_ping=None
                else:raise ValueError('record')
                if kind==b'D' and seq%16==15:await aio.sleep(0)
        except (OSError,EOFError,ValueError,RuntimeError):pass
        finally:self.remove(lane)

    async def transmit(self):
        try:
            while not self.closed.is_set():
                while not self.primary or self.full():
                    self.wake.clear()
                    await self.wake.wait()
                data=await self.source.read(min(self.block,self.rate*128) if self.rate else self.block)
                if data and self.rate:await aio.sleep(len(data)/(self.rate*1024))
                kind=b'D' if data else b'F'
                seq=self.next_send
                self.next_send+=1
                if not self.unacked:self.last_ack=time.monotonic()
                self.unacked[seq]=(kind,data)
                if data:self.notify('bytes',len(data),'up')
                else:self.local_fin=True
                for lane in (tuple(self.links.values()) if self.mirror else (self.primary,)):
                    if lane is None:continue
                    try:lane.send(kind,seq,data)
                    except (OSError,RuntimeError):self.remove(lane)
                # Give TLS transports a chance to deliver close/error callbacks.
                if seq%16==15:await aio.sleep(0)
                if not data:
                    self.check_done()
                    return
        except (OSError,RuntimeError):self.closed.set()

    async def run(self):
        sending=aio.create_task(self.transmit())
        LOAD.streams=getattr(LOAD,'streams',0)+1
        try:
            while not self.closed.is_set():
                now=time.monotonic()
                if self.finish_at is not None and self.finish_at<=now:
                    self.clean=True
                    break
                if self.stalled is not None and now-self.stalled>GRACE:break
                # Stagger the two probes. With many paths a single timer
                # tick need not wake both ends of every standby connection.
                many=getattr(LOAD,'streams',0)>=12
                beat=(.8 if self.relay_side else .62) if many else BEAT
                # Stalled acknowledgments are actionable before idle heartbeat expiry.
                if (self.primary and self.unacked and len(self.links)==2 and now-self.last_switch>1
                    and now-self.last_ack>min(1.35,max(.85 if crowded() else .25,.08+4*self.primary.rtt))):
                    standby=next(link for link in self.links.values() if link is not self.primary)
                    if now-standby.last<.85:self.remove(self.primary)
                for lane in list(self.links.values()):
                    if lane.pending_ping is not None:
                        if now-lane.last>DEAD:self.remove(lane)
                    elif now-lane.last>=beat:
                        lane.pending_ping=time.monotonic_ns()
                        try:lane.send(b'P',lane.pending_ping)
                        except (OSError,RuntimeError):self.remove(lane)
                # No reason to poll an idle stream 20 times a second.
                # Preserve the short stall detector while traffic is outstanding.
                delay=.14 if many else .05
                if self.links and not self.unacked and self.finish_at is None:
                    deadlines=(l.last+(DEAD if l.pending_ping is not None else beat) for l in self.links.values())
                    delay=min(.32 if many else .15,max(.015,min(deadlines)-now))
                await aio.sleep(delay)
        finally:
            self.closed.set()
            LOAD.streams-=1
            sending.cancel()
            self.shrink()
            tasks=[sending]
            for lane in list(self.links.values()):
                self.cancel_ack(lane)
                tasks.append(lane.task)
                lane.task.cancel()
                stop(lane.writer)
            self.links.clear()
            await aio.gather(*tasks,return_exceptions=True)
            self.unacked.clear()
            if self.clean:self.sink.close()
            else:stop(self.sink)

class Relay:
    """One mTLS identity pair and exactly one loopback service per relay."""
    def __init__(self,profile):
        self.profile=profile
        self.sessions={}
        self.opening=0
        self.handlers=set()
        self.accepted=0

    async def start(self,address='127.0.0.1',sock=None):
        addr=ipaddress.ip_address(address)
        if addr.is_multicast or addr.is_unspecified or getattr(addr,'scope_id',None):
            raise ValueError('listen on one specific interface')
        opts={'sock':sock} if sock else {'host':str(addr),'port':self.profile.port}
        self.server=await aio.start_server(self.handle,**opts,
            ssl=self.profile.ctx,ssl_handshake_timeout=SETUP,limit=MAX_BLOCK*2)
        return self

    async def serve(self,token,stream):
        try:await stream.run()
        finally:self.sessions.pop(token,None)

    async def handle(self,reader,writer):
        task=aio.current_task()
        self.handlers.add(task)
        try:
            if len(self.handlers)>SESSION_LIMIT+8:return
            if self.profile.peers and writer.get_extra_info('peername')[0] not in self.profile.peers:return
            msg=await aio.wait_for(reader.readexactly(37),SETUP)
            if msg[:4]!=HELLO:return
            op,token=msg[4:5],msg[5:]
            identity=writer.get_extra_info('ssl_object').getpeercert(binary_form=True)
            if not identity:return
            if op==b'T' and token==EMPTY:
                writer.write(b'Y'+EMPTY)
                await writer.drain()
                writer.close()
                writer=None
                return
            if op==b'O' and token==EMPTY:
                if len(self.sessions)+self.opening>=SESSION_LIMIT:return
                rate,mirror=struct.unpack('!IB',await aio.wait_for(reader.readexactly(5),SETUP))
                if mirror>1 or rate>1048576 or len(self.sessions)+self.opening>=SESSION_LIMIT:return
                self.opening+=1
                try:
                    src,dst=await aio.wait_for(aio.open_connection('127.0.0.1',self.profile.backend),SETUP)
                finally:self.opening-=1
                token=secrets.token_bytes(32)
                stream=Stream(src,dst,rate=rate,mirror=bool(mirror),block=negotiated_block(writer))
                self.sessions[token]=(identity,stream)
                self.accepted+=1
                stream.runner=aio.create_task(self.serve(token,stream))
            elif op==b'J' and token in self.sessions:
                owner,stream=self.sessions[token]
                if stream.block!=negotiated_block(writer):return
                if identity!=owner or stream.closed.is_set() or stream.finish_at is not None or len(stream.links)>=2:return
            else:return
            writer.write(b'Y'+token)
            stream.attach(Link(secrets.token_hex(8),reader,writer))
            writer=None
        except (OSError,aio.TimeoutError,EOFError,ValueError,RuntimeError):pass
        finally:
            stop(writer)
            self.handlers.discard(task)

    async def close(self):
        self.server.close()
        # On Python 3.12+ wait_closed waits for accepted connections as well.
        # Release active streams first, otherwise a healthy client can hold shutdown forever.
        jobs=list(self.handlers)+[s.runner for _,s in self.sessions.values()]
        for t in jobs:t.cancel()
        await aio.gather(*jobs,return_exceptions=True)
        await self.server.wait_closed()

async def handshake(reader,writer,op,token,rate=0,mirror=False):
    writer.write(HELLO+op+token+(struct.pack('!IB',rate,int(mirror)) if op==b'O' else b''))
    await writer.drain()
    reply=await reader.readexactly(33)
    if reply[:1]!=b'Y' or (op!=b'O' and reply[1:]!=token) or (op==b'O' and reply[1:]==EMPTY):
        raise ConnectionError('session rejected')
    return reply[1:]

def tunnel(opener,profile,key):
    """Use only the manager's already enrolled SOCKS endpoints. Never dial direct."""
    if key.startswith('mesh-'):
        host,port,source=profile.mesh[key]
        return socket.create_connection((host,port),timeout=SETUP,source_address=(source,0))
    if key.startswith('forward-'):
        return socket.create_connection(('127.0.0.1',profile.forwards[key]),timeout=SETUP)
    from ingress import exact
    remote=opener(key)
    try:
        remote.settimeout(SETUP)
        addr=ipaddress.ip_address(profile.host)
        atyp=b'\x01' if addr.version==4 else b'\x04'
        remote.sendall(b'\x05\x01\x00'+atyp+addr.packed+struct.pack('!H',profile.port))
        reply=exact(remote,4)
        if reply[:3]!=b'\x05\x00\x00':raise ConnectionError('relay not available')
        size={1:4,4:16}.get(reply[3])
        if reply[3]==3:size=exact(remote,1)[0]
        if not size:raise ConnectionError('wrong address')
        exact(remote,size+2)
        remote.settimeout(None)
        if type(remote) is socket.socket:return remote
        # A Paramiko channel is a byte stream, not a TCP file descriptor.
        import lanes
        a,b=socket.socketpair()
        def copy():
            with b,remote:
                lanes.relay(b,remote,lambda *_:None,{'rateKiB':0,'fast':False})
        threading.Thread(target=copy,daemon=True).start()
        return a
    except BaseException:
        remote.close()
        raise

class LocalEndpoint:
    """Plain local socket only. One writer, at most one frame awaiting drain.

    Read only when the replay window admits a frame. Avoid copying a large
    buffered plaintext queue into and back out of an asyncio StreamReader.
    The two network links still use independently authenticated TLS.
    """
    __slots__=('sock','loop','pending','transport')

    def __init__(self,sock):
        self.sock=sock
        self.loop=aio.get_running_loop()
        self.pending=None
        self.transport=self
        sock.setblocking(False)
        if sock.family in (socket.AF_INET,socket.AF_INET6):
            sock.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)

    def read(self,n):
        return self.loop.sock_recv(self.sock,n)

    def write(self,data):
        if self.pending is not None:raise RuntimeError('pending write')
        try:sent=self.sock.send(data)
        except (BlockingIOError,InterruptedError):sent=0
        if sent<len(data):self.pending=memoryview(data)[sent:]

    def get_write_buffer_size(self):
        # Any short write must invoke drain before accepting another frame.
        return 65536 if self.pending is not None else 0

    async def drain(self):
        if self.pending is not None:
            await self.loop.sock_sendall(self.sock,self.pending)
            self.pending=None

    def is_closing(self):
        return self.sock.fileno()<0

    def write_eof(self):
        self.sock.shutdown(socket.SHUT_WR)

    def close(self):
        self.sock.close()
        self.pending=None
        self.transport=None

    abort=close

class Client:
    def __init__(self,profile,opener,keys,notify=None,rate=0,mirror=False):
        self.mirror=mirror
        self.profile=profile
        self.opener=opener
        self.keys=tuple(keys)
        self.notify=notify or (lambda *args:None)
        self.rate=rate
        self.token=None
        self.open_sent=False
        self.stream=None

    async def dial(self,key,op):
        # A blocking connector may finish after maintenance is cancelled. Retain
        # ownership until its socket has either been handed off or explicitly closed.
        opening=aio.create_task(aio.to_thread(tunnel,self.opener,self.profile,key))
        try:sock=await aio.shield(opening)
        except aio.CancelledError:
            with suppress(Exception):
                late=await opening
                late.close()
            raise
        w=None
        try:
            sock.setblocking(False)
            r,w=await aio.open_connection(sock=sock,ssl=self.profile.ctx,
                server_hostname='relay.pvn.invalid',ssl_handshake_timeout=2.5 if op==b'J' else SETUP,limit=MAX_BLOCK*2)
            if op==b'J' and self.stream is not None and self.stream.block!=negotiated_block(w):
                raise ConnectionError('incompatible path frame size')
            if op==b'O':
                self.stream.block=negotiated_block(w)
                self.open_sent=True
            result=await aio.wait_for(handshake(r,w,op,self.token or EMPTY,self.rate,self.mirror),SETUP)
            if op==b'O':self.token=result
            return Link(key,r,w)
        except BaseException:
            if w:stop(w)
            else:sock.close()
            raise

    async def check(self):
        async def test(k):
            try:
                link=await self.dial(k,b'T')
                stop(link.writer)
                return True
            except (OSError,ValueError,EOFError,aio.TimeoutError):return False
        return await aio.gather(*(test(k) for k in self.keys))

    async def maintain(self):
        s=self.stream
        retry={}
        while not s.closed.is_set():
            if s.finish_at is not None:return
            if len(s.links)<2:
                for k in self.keys:
                    if k in s.links or max(s.retry_after.get(k,0),retry.get(k,0))>time.monotonic():continue
                    lane=None
                    try:
                        lane=await self.dial(k,b'J')
                        s.attach(lane)
                        self.notify('ready',len(s.links))
                        retry.pop(k,None)
                    except (OSError,ValueError,EOFError,aio.TimeoutError,RuntimeError):
                        if lane:stop(lane.writer)
                        retry[k]=time.monotonic()+1.0
                        continue
                    if len(s.links)>=2:break
            if len(s.links)==2:
                s.repair.clear()
                await s.repair.wait()
            else:await aio.sleep(.25)

    async def run(self,sock):
        source=sink=LocalEndpoint(sock)
        s=self.stream=Stream(source,sink,self.notify,self.rate,self.mirror)
        keep=None
        try:
            for k in self.keys:
                try:
                    lane=await self.dial(k,b'O')
                    s.attach(lane)
                    self.notify('active',k)
                    self.notify('ready',1)
                    break
                except (OSError,EOFError,aio.TimeoutError):
                    if self.open_sent:raise
            else:raise ConnectionError('no verified lane')
            keep=aio.create_task(self.maintain())
            await s.run()
            if not s.clean:raise ConnectionError('relay session ended')
        finally:
            if keep:
                keep.cancel()
                await aio.gather(keep,return_exceptions=True)
            if not s.clean:stop(sink)
