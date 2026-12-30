"""Independent first-hop selector. No changes to DNS or servers in local mode."""
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import contextlib
import socket
import socketserver
import threading
import time


class Refused(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise Refused(reason)


def exact(sock, length):
    data = b''
    while len(data) < length:
        chunk = sock.recv(length-len(data))
        if not chunk:
            raise EOFError()
        data += chunk
    return data


class Selector:
    """Priorities follow the supplied order. Never repurpose an existing stream."""
    def __init__(self, names, clock=time.monotonic, hold=30, fall=2, rise=2):
        require(2 <= len(names) <= 4 and len(set(names)) == len(names),
                'دو تا چهار سرور ایران با آدرس‌های مستقل لازم است.')
        self.names = list(names)
        self.clock, self.hold, self.fall, self.rise = clock, hold, fall, rise
        self.lock = threading.RLock()
        self.rows = [dict(healthy=False, good=0, bad=0, since=None, rtt=None,
                          open=0, accepted=0) for _ in names]
        self.active = None
        self.events = deque(maxlen=12)
        self.switched = 0

    def observe(self, results):
        with self.lock:
            now = self.clock()
            for row, ms in zip(self.rows, results, strict=True):
                row['rtt'] = ms
                if ms is None:
                    row['good'] = 0
                    row['since'] = None
                    row['bad'] += 1
                    if row['bad'] >= self.fall:
                        row['healthy'] = False
                else:
                    if row['since'] is None:
                        row['since'] = now
                    row['bad'] = 0
                    row['good'] += 1
                    if row['good'] >= self.rise:
                        row['healthy'] = True
            self.choose()

    def choose(self):
        old = self.active
        viable = [i for i,r in enumerate(self.rows) if r['healthy']]
        if old not in viable:
            # A member with a failed last probe is the last choice.
            new = next((i for i in viable if not self.rows[i]['bad']),viable[0] if viable else None)
        else:
            new = next((i for i in viable if i<old and self.rows[i]['since'] is not None
                        and self.clock()-self.rows[i]['since'] >= self.hold), old)
        if old != new:
            if old is not None and new is not None:
                self.switched += 1
            self.events.appendleft(dict(at=int(time.time()), before=old, after=new))
            self.active = new

    def dial_failed(self, index):
        # Only called before any application bytes have been forwarded.
        with self.lock:
            self.rows[index].update(healthy=False, good=0, bad=self.fall, since=None, rtt=None)
            self.choose()

    def candidates(self):
        with self.lock:
            return sorted((i for i,r in enumerate(self.rows) if r['healthy']),
                          key=lambda i:(i!=self.active, i))

    def status(self):
        with self.lock:
            return dict(active=self.active,switches=self.switched,events=list(self.events),
                        members=[dict(host=name,healthy=r['healthy'],rtt=r['rtt'],open=r['open'],
                                      accepted=r['accepted'],bad=r['bad'])
                                 for name,r in zip(self.names,self.rows)])


def probe(member):
    start=time.monotonic()
    try:
        if member.probe():
            return round((time.monotonic()-start)*1000,1)
    except Exception:
        pass
    return None


def relay(a,b):
    # Two independent directions handle half-closes and work with Paramiko on Windows.
    def copy(src,dst):
        try:
            while True:
                data=src.recv(65536)
                if not data:
                    break
                dst.sendall(data)
        except Exception:
            for stream in (src,dst):
                with contextlib.suppress(Exception):
                    stream.shutdown(socket.SHUT_RDWR)
        finally:
            with contextlib.suppress(Exception):
                dst.shutdown(socket.SHUT_WR)
    sender=threading.Thread(target=copy,args=(a,b),daemon=True)
    sender.start()
    copy(b,a)
    sender.join()


class LocalServer(socketserver.ThreadingTCPServer):
    daemon_threads=True
    allow_reuse_address=False
    request_queue_size=64

    def server_bind(self):
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()

    def process_request(self,request,address):
        with self.owner.admission:
            if self.owner.draining or not self.owner.limit.acquire(False):
                self.shutdown_request(request)
                return
            self.owner.handling+=1
        try:
            super().process_request(request,address)
        except BaseException:
            self.owner.release_slot()
            raise

    def process_request_thread(self,request,address):
        try:
            super().process_request_thread(request,address)
        finally:
            self.owner.release_slot()

    def handle_error(self,*_):
        pass


class Forward(socketserver.BaseRequestHandler):
    def handle(self):
        owner=self.server.owner
        client=self.request
        client.settimeout(8)
        # Accept only SOCKS5 CONNECT. Never advertise UDP forwarding over SSH.
        ver,n=exact(client,2)
        if ver!=5 or not n or 0 not in exact(client,n):
            client.sendall(b'\x05\xff')
            return
        client.sendall(b'\x05\x00')
        header=exact(client,4)
        if header[:3]!=b'\x05\x01\x00':
            client.sendall(b'\x05\x07\x00\x01'+bytes(6))
            return
        if header[3] not in (1,3,4):
            client.sendall(b'\x05\x08\x00\x01'+bytes(6))
            return
        for index in owner.selector.candidates():
            try:
                # The member completes the remote SOCKS5 greeting before returning.
                remote=owner.members[index].open()
            except Exception:
                owner.selector.dial_failed(index)
                continue
            with contextlib.closing(remote):
                with owner.selector.lock:
                    row=owner.selector.rows[index]
                    row['open']+=1
                    row['accepted']+=1
                try:
                    remote.settimeout(None)
                    client.settimeout(None)
                    remote.sendall(header)
                    relay(client,remote)
                finally:
                    with owner.selector.lock:
                        row['open']-=1
                return
        client.sendall(b'\x05\x03\x00\x01'+bytes(6))


class Runtime:
    def __init__(self,members,interval=5,hold=30,dns=None):
        self.members=list(members)
        self.selector=Selector([m.host for m in members],hold=hold)
        self.interval=interval
        self.stop_event=threading.Event()
        self.listener=None
        self.limit=threading.BoundedSemaphore(64)
        self.admission=threading.Lock()
        self.handling=0
        self.draining=False
        self.dns=dns
        self.worker=None
        self.last=0
        self.last_error=''
        self.next_write=0
        self.pool=ThreadPoolExecutor(max_workers=len(members),thread_name_prefix='PVNT-health')

    def release_slot(self):
        with self.admission:
            self.handling-=1
            self.limit.release()

    def drain_if_idle(self):
        with self.admission:
            if self.handling:
                return False
            self.draining=True
            return True

    def check(self):
        results=list(self.pool.map(probe,self.members))
        if not self.stop_event.is_set():
            self.selector.observe(results)
            self.last=int(time.time())

    def publish(self):
        state=self.selector.status()
        index=state['active']
        if self.dns is None or index is None or self.stop_event.is_set():
            return
        target=self.members[index].host
        if time.monotonic() < self.next_write or self.dns.current==target:
            return
        try:
            self.dns.point(target)
            self.last_error=''
        except Exception:
            self.last_error='به‌روزرسانی DNS تأیید نشد. مالکیت رکورد و دسترسی را بررسی کنید.'
            self.next_write=time.monotonic()+60

    def start(self,port=0):
        self.check()
        time.sleep(min(.5,self.interval))
        self.check()
        require(all(r['healthy'] for r in self.selector.status()['members']),
                'پیش از شروع باید همهٔ ورودی‌ها در دو بررسی متوالی پاسخ بدهند.')
        if self.dns is None:
            try:
                self.listener=LocalServer(('127.0.0.1',port),Forward)
            except OSError:
                raise Refused('پورت محلی در دسترس نیست. یک پورت آزاد انتخاب کنید.') from None
            self.listener.owner=self
            threading.Thread(target=self.listener.serve_forever,args=(.15,),daemon=True).start()
        else:
            self.dns.point(self.members[self.selector.active].host)
        self.worker=threading.Thread(target=self.loop,daemon=True)
        self.worker.start()

    def loop(self):
        while not self.stop_event.wait(self.interval):
            self.check()
            self.publish()

    def status(self):
        result=self.selector.status()
        result.update(running=True,checked=self.last,interval=self.interval,
                      hold=self.selector.hold,error=self.last_error,
                      mode='dns' if self.dns is not None else 'local')
        if self.dns is not None:
            result.update(domain=self.dns.domain,published=self.dns.current)
        elif self.listener:
            result['port']=self.listener.server_address[1]
        return result

    def close(self):
        self.stop_event.set()
        if self.listener:
            self.listener.shutdown()
            self.listener.server_close()
        if self.worker:
            self.worker.join()
        self.pool.shutdown(wait=True,cancel_futures=True)
        for member in self.members:
            member.close()
        if self.dns is not None:
            self.dns.close()
