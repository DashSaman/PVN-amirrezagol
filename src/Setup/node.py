DNS_TEST = r'''
import secrets, socket, struct, sys
with socket.create_connection(("127.0.0.1",int(sys.argv[1])),timeout=4) as c:
    with c.makefile("rb",buffering=0) as response:
        def exact(count):
            data=b""
            while len(data)<count:
                part=response.read(count-len(data))
                if not part:raise EOFError("short local reply")
                data+=part
            return data
        c.sendall(bytes.fromhex("050100"))
        if exact(2)!=bytes.fromhex("0500"):raise ValueError("unexpected greeting")
        c.sendall(bytes.fromhex("05030001000000000000"))
        b=exact(10)
    assert b[:4]==bytes.fromhex("05000001") and socket.inet_ntoa(b[4:8]) in ("127.0.0.1","0.0.0.0")
    relay=("127.0.0.1",struct.unpack("!H",b[8:])[0])
    target=bytes.fromhex("00000001010101010035")
    tx=secrets.token_bytes(2)
    query=tx+bytes.fromhex("01000001000000000000")+b"\x07example\x03com\x00\x00\x01\x00\x01"
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as data:
        data.settimeout(4)
        data.sendto(target+query,relay)
        answer, origin=data.recvfrom(1024)
        assert origin==relay and answer[:12]==target+tx and answer[12]&128
        assert answer[13]&15==0 and struct.unpack("!H",answer[16:18])[0]>0
'''



"""PV Network - isolated Linux service for one explicitly approved pair."""
import fcntl, os, sys, json, re, subprocess, socket, time, platform, hashlib, shutil, base64, ipaddress, urllib.request, tempfile
from pathlib import Path
def run(*a,timeout=22):
    p=subprocess.run(a,capture_output=True,timeout=timeout,text=True)
    if p.returncode:raise RuntimeError('command failed')
    return p.stdout.strip()
def ctl(*a):return run('systemctl',*a)
def check(test):
    if not test:raise RuntimeError('safety check')
def write(f,b,mode):
    with os.fdopen(os.open(f,os.O_WRONLY|os.O_CREAT|os.O_EXCL,mode),'wb') as stream:
        os.fchmod(stream.fileno(),mode);stream.write(b);stream.flush();os.fsync(stream.fileno())
def free(host,begin,end,avoid):
    for n in range(begin,end+1):
        if n in avoid:continue
        try:
            with socket.socket() as s:s.bind((host,n))
            return n
        except OSError:pass
    raise RuntimeError('port')
def render_config(a,home,u):
    side,slug=a['side'],a['id']
    ports=a['ports'];loop='127.0.0.1:'
    check(32230<=ports['status']<=32329 if side=='edge' else 32330<=ports['status']<=32429)
    check(32780<=a['remote']<=32799)
    address=str(ipaddress.IPv4Address(a['host']))+':'+str(a['remote'])
    cfg=dict(role=side,ca=str(home/'ca.crt'),cert=str(home/'node.crt'),key='/run/credentials/'+u+'.service/node.key',timeout_seconds=4,health_seconds=2,max_connections=1024,status_listen=loop+str(ports['status']))
    if side=='gateway':
        check(32090<=ports['egress']<=32189 and ports['port']==a['remote'])
        cfg.update(listen=address,egress_listen=loop+str(ports['egress']),services={'socks':loop+str(ports['egress'])},udp_egress=True)
    else:
        check(19200<=ports['port']<=19299)
        cfg.update(endpoints=[dict(id='peer-'+slug,country='XX',mode='mtls',address=address,server_name='gateway-'+slug+'.pvnt.internal')],routes=[dict(id='XX',country='XX',listen=loop+str(ports['port']),service='socks',endpoint_ids=['peer-'+slug],socks5=True,multipath='best-path')],tls_resume=True,live_counters=True,policy=dict(failure_threshold=2,recovery_threshold=3,better_rounds=2,hold_seconds=6,improvement_ms=8,improvement_ratio=.06,passive_cooldown_ms=1500))
        if 'pool' in a:
            pool=a['pool']
            members=pool['members']
            check(2<=len(members)<=4 and len(members)==len(pool['weights']))
            check(pool['mode'] in ('best-path','active-standby','active-active'))
            check(re.fullmatch('[A-Z]{2}',pool['country']) and pool['country'] not in ('IR','XX','ZZ'))
            endpoints=[]
            for i,member in enumerate(members):
                label='gateway' if i==0 else 'gateway'+str(i+1)
                check(member['name']==label and 32780<=member['port']<=32799)
                weight=pool['weights'][i]
                check(type(weight) is int and 1<=weight<=100)
                target=str(ipaddress.IPv4Address(member['host']))+':'+str(member['port'])
                endpoints.append(dict(id='peer-'+slug+'-'+str(i+1),country=pool['country'],
                                      address=target,mode='mtls',priority=i+1 if pool['mode']=='active-standby' else 1,multipath_weight=weight,
                                      server_name=label+'-'+slug+'.pvnt.internal'))
            check(len({e['address'].split(':')[0] for e in endpoints})==len(members))
            cfg['endpoints']=endpoints
            cfg['routes'][0].update(id=pool['country'],country=pool['country'],
                                     endpoint_ids=[e['id'] for e in endpoints],multipath=pool['mode'])
    return cfg,address

def main(a):
    os.umask(0o077)
    os.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'
    check(os.geteuid()==0 and platform.machine()=='x86_64' and Path('/run/systemd/system').is_dir())
    check(int(run('systemctl','--version').split()[1])>=249)
    slug=a['id'];side=a['side'];op=a['op']
    check(side in ('edge','gateway') and re.fullmatch('[a-f0-9]{10}',slug))
    u='pvnt-link-'+slug+'-'+side
    home=Path('/opt')/u;unit=Path('/etc/systemd/system')/(u+'.service')
    stamp=hashlib.sha256(a['proof'].encode()).hexdigest().encode()
    def owned():
        return (home.is_dir() and not home.is_symlink() and home.stat().st_uid==0
                and (home/'owner').is_file() and not (home/'owner').is_symlink()
                and (home/'owner').read_bytes()==stamp)
    if op=='country':
        check(side=='gateway')
        trace=run('curl','-q','-fsS','--noproxy','*','--max-time','10','https://www.cloudflare.com/cdn-cgi/trace')
        country=next(x[4:] for x in trace.splitlines() if x.startswith('loc='))
        check(re.fullmatch('[A-Z]{2}',country))
        return dict(country=country)
    if op=='check':
        check(not os.path.lexists(Path(str(unit)+'.d')))
        obj={'machine':hashlib.sha256(Path('/etc/machine-id').read_bytes().strip()).hexdigest(),'name':u,
             'disk_free_mib':shutil.disk_usage('/opt').free//(1024*1024),
             'architecture':platform.machine(),'systemd_version':int(run('systemctl','--version').split()[1])}
        load=ctl('show',u+'.service','-p','LoadState','--value')
        # Return only states associated with this exact pair and signed plan.
        if os.path.lexists(home) or os.path.lexists(unit) or load!='not-found':
            check(owned())
            check(not os.path.lexists(unit) or (not unit.is_symlink() and unit.read_text().startswith('# PVNT '+stamp.decode()+'\n')))
            check(load=='not-found' or (unit.is_file() and ctl('show',u+'.service','-p','FragmentPath','--value')==str(unit)))
            active=ctl('show',u+'.service','-p','ActiveState','--value')
            check(active in ('inactive','failed','active'))
            obj['state']='active' if active=='active' else 'staged'
            return obj
        check(obj['disk_free_mib']>80)
        check(not Path('/opt').is_symlink())
        check(shutil.which('ss') and shutil.which('python3') and shutil.which('curl'))
        check({'cpu','memory'}<=set(Path('/sys/fs/cgroup/cgroup.controllers').read_text().split()))
        obj['state']='new'
        if side=='edge':
            check(shutil.which('curl') and shutil.which('python3'))
            obj['port']=free('127.0.0.1',19200,19299,[])
        else:
            addr=str(ipaddress.IPv4Address(a['host']))
            with socket.socket() as s:s.bind((addr,0))
            obj['port']=free(addr,32780,32799,[])
        obj['status']=free('127.0.0.1',32230,32329,[]) if side=='edge' else free('127.0.0.1',32330,32429,[])
        if side=='gateway':obj['egress']=free('127.0.0.1',32090,32189,[obj['status']])
        return obj
    if op=='install':
        check(not os.path.lexists(Path(str(unit)+'.d')))
        check(not os.path.lexists(home) or owned())
        check(not os.path.lexists(unit) or (not unit.is_symlink() and unit.read_text().startswith('# PVNT '+stamp.decode()+'\n')))
        active=ctl('show',u+'.service','-p','ActiveState','--value')
        check(active in ('inactive','failed','active'))
        load=ctl('show',u+'.service','-p','LoadState','--value')
        check(load=='not-found' or (unit.is_file() and ctl('show',u+'.service','-p','FragmentPath','--value')==str(unit)))
        check({'cpu','memory'}<=set(Path('/sys/fs/cgroup/cgroup.controllers').read_text().split()))
        blob=base64.b64decode(a['binary'],validate=True)
        check(hashlib.sha256(blob).hexdigest()=='0f8ecd8b2dd86856bfc4969ca24558c32bf799e908e6f048f70170d54ae809ea')
        cfg,address=render_config(a,home,u)
        bounds=a['bounds']
        cpu,high,maximum,weight=(bounds[k] for k in ('cpu_percent','memory_high_mib','memory_max_mib','cpu_weight'))
        check(all(type(v) is int for v in (cpu,high,maximum,weight)))
        check(10<=cpu<=100 and 64<=high<maximum<=512 and 1<=weight<=50)
        # Scope limits to this exact isolated instance. Existing units are untouched.
        data=f"""# PVNT {stamp.decode()}
[Unit]
Description=PVNT Studio dedicated {side} {slug}
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=0
[Service]
Type=simple
DynamicUser=yes
LoadCredential=node.key:{home}/node.key
EnvironmentFile={home}/panel.env
Environment=GOMAXPROCS=2
Environment=GOMEMLIMIT=64MiB
CPUAccounting=yes
MemoryAccounting=yes
CPUQuota={cpu}%
CPUWeight={weight}
MemoryHigh={high}M
MemoryMax={maximum}M
ExecStartPre={home}/pvnt check -config {home}/config.json
ExecStart={home}/pvnt run -config {home}/config.json
Restart=always
RestartSec=5
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
PrivateDevices=yes
NoNewPrivileges=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
CapabilityBoundingSet=
UMask=0077
LimitNOFILE=16384
[Install]
WantedBy=multi-user.target
"""
        # Every retry uses identical bytes from the protected plan. Existing
        # active units are checked, never restarted or overwritten.
        def exact(path, wanted, mode):
            if os.path.lexists(path):
                check(not path.is_symlink() and path.is_file() and path.stat().st_uid==0
                      and path.stat().st_mode & 0o777==mode and path.read_bytes()==wanted)
            else:
                check(active!='active')
                with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as temp:
                    name=temp.name
                    try:
                        os.fchmod(temp.fileno(),mode)
                        temp.write(wanted);temp.flush();os.fsync(temp.fileno())
                        os.link(name,path)
                    finally:
                        os.unlink(name)
        if not home.exists():
            check(active!='active')
            # A fully marked staging directory becomes visible atomically.
            with tempfile.TemporaryDirectory(prefix='.pvnt-stage-',dir='/opt') as staging:
                staged=Path(staging)/'instance'
                staged.mkdir(mode=0o755);os.chmod(staged,0o755)
                write(staged/'owner',stamp,0o600)
                check(not os.path.lexists(home))
                os.rename(staged,home)
        check(owned())
        exact(home/'pvnt',blob,0o755)
        for k,mode in [('node.crt',0o644),('node.key',0o600),('ca.crt',0o644)]:
            exact(home/k,a[k].encode('ascii'),mode)
        exact(home/'config.json',(json.dumps(cfg,indent=2)+'\n').encode(),0o644)
        check(re.fullmatch('[A-Za-z0-9_-]{48}',a['panel_token']))
        exact(home/'panel.env',('PVNT_PANEL_TOKEN='+a['panel_token']+'\n').encode(),0o600)
        exact(unit,data.encode(),0o644)
        if active!='active':
            # Refuse to start if a previously previewed port has been taken.
            listeners=[cfg['status_listen'], address, cfg['egress_listen']] if side=='gateway' else [cfg['status_listen'], cfg['routes'][0]['listen']]
            for listener in listeners:
                addr,port=listener.rsplit(':',1)
                with socket.socket() as test:test.bind((addr,int(port)))
            ctl('daemon-reload');ctl('enable','--now',u+'.service')
        time.sleep(.8);check(ctl('is-active',u+'.service')=='active')
        check(ctl('show',u+'.service','-p','CPUWeight','--value')==str(weight))
        check(ctl('show',u+'.service','-p','MemoryHigh','--value')==str(high*1024*1024))
        check(ctl('show',u+'.service','-p','MemoryMax','--value')==str(maximum*1024*1024))
        group=ctl('show',u+'.service','-p','ControlGroup','--value')
        check(group=='/system.slice/'+u+'.service')
        quota,period=(Path('/sys/fs/cgroup')/group.lstrip('/')/'cpu.max').read_text().split()
        check(quota!='max' and int(quota)*100==int(period)*cpu)
        pid=ctl('show',u+'.service','-p','MainPID','--value')
        sockets=run('ss','-Hlnpt').splitlines()
        check(any(line.split()[3]==cfg['status_listen'] and 'pid='+pid+',' in line for line in sockets))
        check(any(line.split()[3]==(address if side=='gateway' else cfg['routes'][0]['listen']) and 'pid='+pid+',' in line for line in sockets))
        return {'created':active!='active','active':True}
    check(owned() and side=='edge')
    if op in ('test','snapshot'):
        cfg=json.loads((home/'config.json').read_bytes())
        dest='http://'+cfg['status_listen']+'/status'
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        check(re.fullmatch(r'127\.0\.0\.1:32[23][0-9]{2}',cfg['status_listen']))
        if op=='snapshot':
            with opener.open(dest,timeout=3) as r:
                row=json.loads(r.read(262144))[0]
            paths={path['id']:path for path in row['paths']}
            expected=cfg['routes'][0]['endpoint_ids']
            check(1<=len(expected)<=4 and set(expected)==set(paths))
            def number(d,k):
                value=d.get(k)
                return round(value,2) if type(value) in (float,int) and 0<=value<10**19 else None
            def snapshot(k):
                path=paths[k]
                return dict(id=k, state=path.get('state','unknown'),
                            rtt=number(path,'probe_rtt_ms'),jitter=number(path,'probe_jitter_ms'),
                            loss=number(path,'probe_failure_ratio'),samples=number(path,'probe_samples'),
                            connections=number(path,'endpoint_connections'))
            return dict(selected=row['active'] if row.get('active') in expected else '',
                        paths=[snapshot(k) for k in expected], checked=time.monotonic(),
                        up=number(row,'live_bytes_up'),down=number(row,'live_bytes_down'),
                        connections=number(row,'connections'),switches=number(row,'switches'))
        for _ in range(12):
            with opener.open(dest,timeout=3) as r:row=json.load(r)[0]
            paths={path['id']:path for path in row['paths']}
            expected=cfg['routes'][0]['endpoint_ids']
            if (set(paths)==set(expected) and row['active'] in paths and
                    all(paths[k]['state']=='healthy' and paths[k]['probe_samples']>=3 for k in expected)):
                break
            time.sleep(1)
        else:
            raise RuntimeError('paths-not-ready')
        p=paths[row['active']]
        samples=[dict(id=k, state=paths[k]['state'], rtt=round(paths[k]['probe_rtt_ms'],1),
                      jitter=round(paths[k]['probe_jitter_ms'],1)) for k in expected]
        port=cfg['routes'][0]['listen']
        trace=run('curl','-q','-fsS','--noproxy','','--max-time','12','--socks5-hostname',port,'https://www.cloudflare.com/cdn-cgi/trace')
        country=next(x[4:] for x in trace.splitlines() if x.startswith('loc='))
        check(re.fullmatch('[A-Z]{2}',country))
        run('/usr/bin/python3','-c',DNS_TEST,port.split(':')[1])
        return dict(paths=samples,selected=row['active'],country=country,port=port,rtt=round(p['probe_rtt_ms'],1),jitter=round(p['probe_jitter_ms'],1),active=True)
    raise RuntimeError()
if __name__=='__main__':
    try:
        request=json.load(sys.stdin)
        check(re.fullmatch('[a-f0-9]{10}',request['id']) and request['side'] in ('edge','gateway'))
        check(request['op'] in ('check','install','test','country','snapshot'))
        if request['op']=='install':
            os.umask(0o077)
            lock=Path('/run')/('pvnt-rc17-'+request['id']+'-'+request['side']+'.lock')
            with os.fdopen(os.open(lock,os.O_NOFOLLOW|os.O_CREAT|os.O_RDWR,0o600),'w') as stream:
                fcntl.flock(stream,fcntl.LOCK_EX)
                v=main(request)
        else:
            v=main(request)
        print(json.dumps(v))

    except Exception as e:
        import traceback
        print(json.dumps({'error':type(e).__name__,'line':traceback.extract_tb(e.__traceback__)[-1].lineno}))
        sys.exit(1)
