"""Independent fixed TCP hops. Session state and credentials stay at the two endpoints."""
import json
from transit import address as address, port as port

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
