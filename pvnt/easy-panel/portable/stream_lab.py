"""Short failover exercise on private loopback sockets. No caller-supplied destinations."""
import asyncio as aio
from contextlib import suppress
import os
import socket
import struct
import time
import protect
import resume

async def until(check,timeout=5):
    async def watch():
        while not check():await aio.sleep(.01)
    await aio.wait_for(watch(),timeout)

def listen():
    sock=socket.socket()
    # Match asyncio's Linux listener for a restart while old sockets are in TIME_WAIT.
    sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    sock.bind(('127.0.0.1',0))
    sock.listen()
    sock.setblocking(False)
    return sock

class Path:
    def __init__(self,target):
        self.target=target
        self.raw=False
        self.cut=False
        self.blackhole=False
        self.writers=set()
        self.tasks=set()

    async def start(self):
        self.server=await aio.start_server(self.handle,'127.0.0.1',0)
        self.port=self.server.sockets[0].getsockname()[1]
        return self

    def open(self):
        import bindings
        return bindings.handshake(self.port,lambda:None)

    async def handle(self,src,dst):
        t=aio.current_task()
        self.tasks.add(t)
        other=None
        jobs=[]
        self.writers.add(dst)
        async def copy(a,b):
            while data:=await a.read(16384):
                if not self.blackhole:b.write(data);await b.drain()
        try:
            if self.cut:return
            if not self.raw:
                if await src.readexactly(3)!=b'\x05\x01\x00':return
                dst.write(b'\x05\x00')
                head=await src.readexactly(10)
                # Even an accidental non-lab request can only reach this one local listener.
                if head!=b'\x05\x01\x00\x01\x7f\x00\x00\x01'+struct.pack('!H',self.target):return
            upstream,other=await aio.open_connection('127.0.0.1',self.target)
            self.writers.add(other)
            if not self.raw:dst.write(b'\x05\x00\x00\x01'+bytes(6))
            jobs=[aio.create_task(copy(src,other)),aio.create_task(copy(upstream,dst))]
            await aio.wait(jobs,return_when=aio.FIRST_COMPLETED)
        except (OSError,EOFError):pass
        finally:
            for j in jobs:j.cancel()
            await aio.gather(*jobs,return_exceptions=True)
            for w in (dst,other):
                resume.stop(w)
                self.writers.discard(w)
            self.tasks.discard(t)

    def fail(self):
        self.cut=True
        for w in list(self.writers):resume.stop(w)

    async def close(self):
        self.server.close()
        self.fail()
        await aio.gather(*list(self.tasks),return_exceptions=True)
        await self.server.wait_closed()

class Lab:
    def __init__(self):
        self.paths={}
        self.accepts=self.bytes=0
        self.live=set()
        self.server=self.relay=None
        self.peer_closed=aio.Event()

    async def echo(self,reader,writer):
        self.accepts+=1
        self.live.add(writer)
        try:
            while data:=await reader.read(16384):
                self.bytes+=len(data)
                writer.write(data)
                await writer.drain()
            writer.write_eof()
        except (OSError,RuntimeError):pass
        finally:
            self.peer_closed.set()
            writer.close()
            self.live.discard(writer)

    async def __aenter__(self):
        self.server=await aio.start_server(self.echo,'127.0.0.1',0)
        backend=self.server.sockets[0].getsockname()[1]
        sock=listen()
        try:
            port=sock.getsockname()[1]
            self.panel,self.remote=protect.generate('127.0.0.1',port,backend,'DE')
            self.profile=resume.Profile(self.panel,False)
            self.relay=resume.Relay(resume.Profile(self.remote,True))
            await self.relay.start(sock=sock)
            for k in ('a','b'):self.paths[k]=await Path(port).start()
            return self
        except BaseException:
            sock.close()
            await self.__aexit__()
            raise

    async def __aexit__(self,*_):
        for p in self.paths.values():await p.close()
        if self.relay and hasattr(self.relay,'server'):await self.relay.close()
        for w in list(self.live):resume.stop(w)
        self.server.close()
        await self.server.wait_closed()

    def open(self,key,cc='DE'):
        if cc!='DE':raise ConnectionError()
        return self.paths[key].open()

    def read(self,force=False):
        return {key:dict(country='DE',port=p.port,mode='single',fresh=not p.cut)
                for key,p in self.paths.items()}

async def exercise(silent=False,size=32768,mirror=False):
    async with Lab() as lab:
        events=[]
        client=resume.Client(lab.profile,lab.open,('a','b'),lambda *event:events.append(event),mirror=mirror)
        listener=listen()
        try:
            reader,writer=await aio.open_connection(*listener.getsockname())
            accepted,_=await aio.get_running_loop().sock_accept(listener)
        finally:listener.close()
        job=aio.create_task(client.run(accepted))
        try:
            await until(lambda:client.stream and len(client.stream.links)==2)
            elapsed=[]
            for n in range(6):
                payload=os.urandom(size)
                if n==2:
                    if silent:lab.paths['a'].blackhole=True
                    else:lab.paths['a'].fail()
                if n==3:
                    await until(lambda:client.stream.primary and client.stream.primary.key=='b')
                    lab.paths['a'].cut=False
                    lab.paths['a'].blackhole=False
                    await until(lambda:len(client.stream.links)==2)
                if n==4:lab.paths['b'].fail()
                start=time.monotonic()
                writer.write(payload)
                await writer.drain()
                if await aio.wait_for(reader.readexactly(len(payload)),6)!=payload:
                    raise ValueError('incorrect echo')
                if n in (2,4):elapsed.append(round(1000*(time.monotonic()-start),3))
            await until(lambda:client.stream.swaps==2)
            writer.write_eof()
            if await aio.wait_for(reader.read(1),5):raise ValueError('extra bytes')
            await aio.wait_for(job,5)
            if (lab.accepts!=1 or lab.relay.accepted!=1 or lab.bytes!=6*size or
                client.stream.swaps!=2 or not lab.peer_closed.is_set()):
                raise ValueError('unexpected stream count')
            return dict(scope='loopback',verified=True,eachWay=lab.bytes,switches=client.stream.swaps,
                        backendConnections=lab.accepts,resumeMs=elapsed,rounds=6,mutualTLS=True,silent=silent,mirror=mirror)
        finally:
            writer.close()
            if not job.done():job.cancel()
            await aio.gather(job,return_exceptions=True)
