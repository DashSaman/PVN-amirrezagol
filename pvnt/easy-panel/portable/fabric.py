"""Independent fixed TCP hops. Session state and credentials stay at the two endpoints."""
import asyncio as aio
from contextlib import suppress
import ipaddress
import json
import signal
import socket

NETWORKS=tuple(map(ipaddress.ip_network,['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','127.0.0.0/8','fc00::/7','::1/128']))

def address(value):
    ip=ipaddress.ip_address(value)
    if type(value)!=str or getattr(ip,'scope_id',None) or not any(ip in net for net in NETWORKS):
        raise ValueError('specific private unicast address required')
    return str(ip)

def port(n):
    if type(n)!=int or not 1024<=n<=65535:raise ValueError('port')
    return n

def paths(config):
    if not config:return {}
    if set(config)!={'source','edges','port'}:raise ValueError('mesh fields')
    edges=config['edges']
    source=address(config['source'])
    if type(edges)!=list or not 2<=len(edges)<=8:raise ValueError('lane count')
    ips=list(map(address,edges))
    if len(set(ips+[source]))!=len(ips)+1:raise ValueError('separate nodes required')
    if any((':' in ip)!=(':' in source) for ip in ips):raise ValueError('address family')
    return {'mesh-'+str(i+1):(ip,port(config['port']),source) for i,ip in enumerate(ips)}

def generate(directory,controller,origin,remote_port,service,country,edge_port,relay_port,lanes):
    import protect
    edges,relays=[],[]
    for text in lanes:
        edge,relay=text.split(',')
        edges.append(address(edge))
        relays.append(address(relay))
    controller,origin=address(controller),address(origin)
    nodes=[controller,origin]+edges+relays
    if len(set(nodes))!=len(nodes) or len(set(':' in ip for ip in nodes))!=1:
        raise ValueError('independent endpoints and intermediaries required')
    opts=dict(source=controller,edges=edges,port=port(edge_port))
    paths(opts)
    client,server=protect.generate(origin,port(remote_port),port(service),country)
    client['mesh']=opts
    server['peers']=relays
    docs={'panel':client,'service':server}
    for i,(edge,relay) in enumerate(zip(edges,relays),1):
        docs['edge-'+str(i)]=dict(role='edge',listen=edge,port=edge_port,peer=controller,
                                 next=relay,nextPort=port(relay_port))
        docs['relay-'+str(i)]=dict(role='transit',listen=relay,port=relay_port,peer=edge,
                                  next=origin,nextPort=remote_port)
    directory.mkdir(mode=0o700)
    for name,value in docs.items():
        path=directory/(name+'.json')
        with path.open('x') as out:json.dump(value,out)
        path.chmod(0o600)
    print('PV Network · separate files ready ·',len(lanes),'independent lanes',flush=True)

class Hop:
    def __init__(self,doc):
        if doc['role'] not in ('edge','transit'):raise ValueError('hop role')
        self.host,self.peer,self.next=map(address,(doc['listen'],doc['peer'],doc['next']))
        if len({self.host,self.peer,self.next})!=3:raise ValueError('hop loop')
        self.inport,self.outport=port(doc['port']),port(doc['nextPort'])
        self.jobs=set()

    async def accept(self,reader,writer):
        second=None
        jobs=[]
        task=aio.current_task()
        try:
            if writer.get_extra_info('peername')[0]!=self.peer or len(self.jobs)>=20:return
            self.jobs.add(task)
            upstream,second=await aio.wait_for(aio.open_connection(
                self.next,self.outport,local_addr=(self.host,0),limit=131072),4)
            async def pump(src,dst):
                while block:=await src.read(131072):
                    dst.write(block)
                    await dst.drain()
            jobs=[aio.create_task(pump(reader,second)),aio.create_task(pump(upstream,writer))]
            await aio.wait(jobs,return_when=aio.FIRST_COMPLETED)
        except (OSError,ValueError,RuntimeError,aio.TimeoutError):pass
        finally:
            for job in jobs:job.cancel()
            for dst in (writer,second):
                if dst:
                    with suppress(Exception):dst.transport.abort()
            await aio.gather(*jobs,return_exceptions=True)
            self.jobs.discard(task)

    async def run(self):
        stop=aio.Event()
        for sig in (signal.SIGINT,signal.SIGTERM):
            aio.get_running_loop().add_signal_handler(sig,stop.set)
        srv=await aio.start_server(self.accept,self.host,self.inport,limit=131072,backlog=32)
        print('PV Network · fixed hop ready',flush=True)
        try:await stop.wait()
        finally:
            srv.close()
            tasks=list(self.jobs)
            for job in tasks:job.cancel()
            await aio.gather(*tasks,return_exceptions=True)
            await srv.wait_closed()
