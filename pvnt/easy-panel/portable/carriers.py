"""Generate private fixed-service config pairs. No host configuration or lifecycle changes."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import secrets
import sys
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fabric

PINS={"frpc":"60c63c44c710ebd4bd19f2797e97d95ddc6d648db650549e56ab786a81fd7810","frps":"01ecfb0f2f0ad785c9ff9135b471a85d60af149a801739e3214393d192dbdbbb","backhaul":"7f1b1439d7fe1d15ae0b376e15614fe13d8a12f6e07a90263e310ea2a9d601fb","xray":"1c5640ac2686869b34620ced0677c46482279bd371fb290dc4bade4a5fec7fcd"}
ROLES={'frp':('frps','frpc'),'backhaul':('backhaul','backhaul'),'xray':('xray','xray')}

def configs(engine,entry,control,service,listen='127.0.0.1',via=None,transport='tcp'):
    """Controller-local TCP input and an immutable destination on the service side."""
    if engine not in ROLES:raise ValueError('engine')
    for n in (entry,control,service):fabric.port(n)
    if len({entry,control,service})!=3:raise ValueError('distinct ports required')
    host=fabric.address(listen)
    if ':' in host:raise ValueError('use a private IPv4 transport')
    if via is not None:
        if engine!='frp' or fabric.port(via) in {entry,control,service}:raise ValueError('control forward')
        endpoint,remote='127.0.0.1',via
    else:endpoint,remote=host,control
    if transport not in {'frp':['tcp','websocket'],'backhaul':['tcp','tcpmux','ws','wsmux'],'xray':['tcp']}[engine]:raise ValueError('transport')
    token=secrets.token_hex(32)
    if engine=='frp':
        common=f'auth.method = "token"\nauth.token = "{token}"\nlog.level = "error"\n'
        inbound=(f'bindAddr = "{host}"\nbindPort = {control}\nproxyBindAddr = "127.0.0.1"\n'
                 f'allowPorts = [{{ single = {entry} }}]\ntransport.tls.force = true\n'+common)
        outbound=(f'serverAddr = "{endpoint}"\nserverPort = {remote}\ntransport.protocol = "{transport}"\ntransport.tls.enable = true\n'+common+
                  f'[[proxies]]\nname = "pvn-lab"\ntype = "tcp"\nlocalIP = "127.0.0.1"\n'
                  f'localPort = {service}\nremotePort = {entry}\n')
    elif engine=='backhaul':
        common=(f'transport = "{transport}"\ntoken = "{token}"\nnodelay = true\nsniffer = false\n'
                'web_port = 0\nskip_optz = true\nlog_level = "error"\n')
        inbound=(f'[server]\nbind_addr = "{host}:{control}"\n'+common+
                 f'accept_udp = false\nports = ["127.0.0.1:{entry}=127.0.0.1:{service}"]\n')
        outbound=(f'[client]\nremote_addr = "{endpoint}:{remote}"\n'+common+
                  'connection_pool = 2\naggressive_pool = false\nretry_interval = 2\n')
    else:
        # No general outbound proxy. Both ends are locked to a single local test service.
        ident=str(uuid.uuid4())
        def side(port,proto,ins,out,outs):
            return json.dumps(dict(log={'loglevel':'error'},
                 inbounds=[dict(listen=host if proto=='vless' else '127.0.0.1',port=port,protocol=proto,settings=ins)],
                 outbounds=[dict(protocol=out,settings=outs)]),indent=2)
        inbound=side(entry,'dokodemo-door',dict(address='127.0.0.1',port=service,network='tcp'),
                     'vless',dict(address=host,port=control,id=ident,encryption='none'))
        outbound=side(control,'vless',dict(clients=[dict(id=ident)],decryption='none'),
                      'freedom',dict(redirect=f'127.0.0.1:{service}',firewall=[
                          dict(action='allow',ip=['127.0.0.1/32'],port=service,network='tcp'),
                          dict(action='block',network='tcp,udp',delay=0)]))
    ext='json' if engine=='xray' else 'toml'
    return {'ingress.'+ext:inbound,'service.'+ext:outbound}

def create(directory,*args,**kw):
    files=configs(*args,**kw)
    directory.mkdir(mode=0o700)
    for name,value in files.items():
        dest=directory/name
        with dest.open('x') as out:out.write(value)
        dest.chmod(0o600)
    return list(files)

def argv(folder,engine,side,bin_dir):
    name=ROLES[engine][('ingress','service').index(side)]
    binary=bin_dir/name
    if binary.is_symlink() or not binary.is_file() or hashlib.sha256(binary.read_bytes()).hexdigest()!=PINS[name]:
        raise ValueError('unverified binary')
    path=folder/(side+('.json' if engine=='xray' else '.toml'))
    if (path.is_symlink() or not path.is_file() or path.stat().st_mode&0o077
            or path.stat().st_uid!=os.geteuid()):raise ValueError('private settings required')
    return [str(binary.resolve())]+(['run'] if engine=='xray' else [])+['-c',str(path.resolve())]

def ssh_command(host,port,user,identity,known_hosts,control,via):
    """Fixed FRP control connection over a dedicated OpenSSH account."""
    if not re.fullmatch('[a-z_][a-z0-9_-]{0,30}',user):raise ValueError('account')
    if not 1<=port<=65535 or fabric.port(control)==fabric.port(via) or port in (control,via):
        raise ValueError('distinct ports required')
    for f in (identity,known_hosts):
        if (f.is_symlink() or not f.is_file() or f.stat().st_uid!=os.geteuid()
                or f.stat().st_mode&0o077 or not re.fullmatch('[A-Za-z0-9_/.-]+',str(f.resolve()))):
            raise ValueError('private SSH files required')
    return ['/usr/bin/ssh','-NT','-F','/dev/null','-p',str(port),'-l',user,
            '-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','IdentityAgent=none',
            '-o','ForwardAgent=no','-o','UpdateHostKeys=no','-o','StrictHostKeyChecking=yes',
            '-o','GlobalKnownHostsFile=/dev/null','-o','UserKnownHostsFile='+str(known_hosts.resolve()),
            '-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=2',
            '-o','ConnectTimeout=5','-i',str(identity.resolve()),'-L',f'127.0.0.1:{via}:127.0.0.1:{control}',
            fabric.address(host)]

def main():
    os.umask(0o077)
    cli=argparse.ArgumentParser(prog='pvnetwork engine')
    sub=cli.add_subparsers(dest='action',required=True)
    ssh=sub.add_parser('ssh',help='Private FRP control forward via a pinned OpenSSH account')
    ssh.add_argument('--host',required=True)
    ssh.add_argument('--user',required=True)
    ssh.add_argument('--port',type=int,default=22)
    for k in ('identity','known-hosts'):ssh.add_argument('--'+k,type=Path,required=True)
    for k in ('control','via'):ssh.add_argument('--'+k,type=int,required=True)
    create_cmd=sub.add_parser('create',help='Generate an independent pair of private configurations')
    run=sub.add_parser('run',help='Run one foreground component using verified, preinstalled binaries')
    for parser in (create_cmd,run):
        parser.add_argument('engine',choices=ROLES)
        parser.add_argument('directory',type=Path)
    for p in ('entry','control','service'):create_cmd.add_argument('--'+p,type=int,required=True)
    create_cmd.add_argument('--listen',default='127.0.0.1')
    create_cmd.add_argument('--via',type=int,help='FRP client connects through an existing private local control forward')
    create_cmd.add_argument('--transport',choices=('tcp','tcpmux','websocket','ws','wsmux'),default='tcp')
    run.add_argument('side',choices=('ingress','service'))
    run.add_argument('--bin-dir',type=Path,required=True)
    args=cli.parse_args()
    if args.action=='create':
        create(args.directory,args.engine,args.entry,args.control,args.service,args.listen,args.via,args.transport)
        print('PV Network · private configuration pair created · no service started')
    else:
        if os.geteuid()==0:sys.exit('Run as an unprivileged dedicated user.')
        if args.action=='ssh':
            command=ssh_command(args.host,args.port,args.user,args.identity,args.known_hosts,args.control,args.via)
            home='/nonexistent'
        else:
            command=argv(args.directory,args.engine,args.side,args.bin_dir)
            home=str(args.directory.resolve())
        os.execve(command[0],command,dict(PATH='/usr/bin:/bin',HOME=home,GOMAXPROCS='2'))
if __name__=='__main__':
    try:main()
    except Exception as e:sys.exit('Operation refused · '+type(e).__name__)
