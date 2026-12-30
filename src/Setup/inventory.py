"""Read-only inventory of explicitly approved PVNT edge instances.

The caller supplies a privileged, immutable enrollment document. The web
client cannot choose a URL, a service, a port, a path or a command.
"""
import math
import http.client
import re
import subprocess
import time
from pathlib import Path

UNITS=('pvnt.service','pvnt@fleet.service','pvnt-debest.service','pvnt-demulti.service')
MODES=('best-path','active-active','active-standby')
MAX_AGE_MS=10500

def check(ok):
    if not ok:
        raise ValueError('inventory mismatch')

def local_port(address):
    match=re.fullmatch(r'127\.0\.0\.1:([1-9]\d{0,4})',address)
    check(match and 1024<=int(match[1])<=65535)
    return int(match[1])

def describe(config, aliases):
    """Run at enrollment. Keep no remote addresses, account data or keys."""
    check(config['role']=='edge')
    port=local_port(config['status_listen'])
    links={p['id']:p for p in config['endpoints']}
    check(0<len(links)==len(config['endpoints'])<=64)
    routes={}
    used={port}
    for r in config['routes']:
        dest=r['country']
        check(dest==r['id'] and re.fullmatch('[A-Z]{2}|AUTO',dest)
              and dest not in routes and r['service']=='socks')
        local=local_port(r['listen'])
        check(local not in used)
        used.add(local)
        keys=r['endpoint_ids']
        check(1<=len(keys)<=16 and len(set(keys))==len(keys))
        mode=r.get('multipath') or 'best-path'
        check(mode in MODES)
        nodes={}
        for ident in keys:
            link=links[ident]
            country=link['country']
            check(re.fullmatch('[A-Z]{2}',country) and link['mode']=='mtls'
                  and dest in ('AUTO',country))
            key=(ident,country,link['address'])
            nodes[ident]=dict(number=aliases.setdefault(key,len(aliases)+1),country=country)
        routes[dest]=dict(port=local,mode=mode if len(keys)>1 else 'single',
                          socks5=r.get('socks5') is True,nodes=nodes)
    check(0<len(routes)<=32)
    return dict(port=port,routes=routes)

def identity(unit):
    check(unit in UNITS)
    fields='ActiveState,MainPID,NRestarts,FragmentPath,DropInPaths,ExecMainStartTimestampMonotonic'
    lines=subprocess.check_output(['/usr/bin/systemctl','show',unit,'-p',fields],
            timeout=3,encoding='utf8',stderr=subprocess.DEVNULL).splitlines()
    info=dict(line.split('=',1) for line in lines if '=' in line)
    check(set(info)==set(fields.split(',')) and info['ActiveState']=='active'
          and int(info['MainPID'])>0 and int(info['ExecMainStartTimestampMonotonic'])>0
          and info['FragmentPath'].startswith('/etc/systemd/system/')
          and not info['DropInPaths'])
    return info

def process_proof(unit,pid,port,proc=Path('/proc')):
    """Unprivileged check against the process and listener enrolled by root."""
    check(unit in UNITS and re.fullmatch('[1-9][0-9]{0,8}',pid))
    check(type(port) is int and 1024<=port<=65535)
    task=proc/pid
    cgroup=(task/'cgroup').read_text().splitlines()
    check(any(line.endswith('/'+unit) for line in cgroup))
    fields=(task/'stat').read_text().rsplit(')',1)[1].split()
    check(len(fields)>=20 and fields[0] not in ('Z','X') and fields[19].isdigit())
    boot=(proc/'sys/kernel/random/boot_id').read_text().strip()
    check(bool(re.fullmatch('[a-f0-9-]{36}',boot)))
    target='0100007F:%04X'%port
    with (proc/'net/tcp').open(encoding='ascii') as entries:
        next(entries,None)
        for i,line in enumerate(entries):
            if i>=4096:break
            row=line.split()
            if len(row)>9 and row[3]=='0A' and row[1]==target:
                check(row[9].isdigit() and int(row[9])>0)
                return dict(pid=pid,start=fields[19],boot=boot,inode=row[9])
    raise ValueError('listener unavailable')

def counter(value):
    check(type(value) is int and 0<=value<2**53)
    return value

def measured(value,limit):
    if type(value) in (float,int) and 0<=value<=limit and math.isfinite(value):
        return value

def sample(p,descriptor,now):
    stamp=measured(p.get('probe_observed_at_ms'),2**53)
    age=now-stamp if stamp is not None else -1
    recent=0<=age<MAX_AGE_MS
    rtt=measured(p.get('probe_rtt_ms'),600000) if recent else None
    jitter=measured(p.get('probe_jitter_ms'),600000) if recent else None
    loss=measured(p.get('probe_failure_ratio'),1) if recent else None
    ok=(recent and p.get('state')=='healthy' and p.get('consecutive_failures')==0
        and rtt is not None and rtt>0 and loss is not None and loss<=.05)
    return dict(**descriptor,fresh=ok,recent=recent,rtt=rtt,jitter=jitter,loss=loss,
                age_ms=round(age) if age>=0 else None)

def read_routes(plan,rows,now):
    check(isinstance(rows,list) and len(rows)==len(plan['routes'])
          and {r['id'] for r in rows}==set(plan['routes']))
    result=[]
    for r in rows:
        meta=plan['routes'][r['id']]
        links=meta['nodes']
        check(len(r['paths'])==len(links) and {p['id'] for p in r['paths']}==set(links))
        samples=[]
        selected={}
        for path in r['paths']:
            detail=sample(path,links[path['id']],now)
            detail['selected']=path['id']==r.get('active')
            if detail['selected']:
                selected=detail
            samples.append(detail)
        result.append(dict(country=r['id'],port=meta['port'],mode=meta['mode'],socks5=meta['socks5'],
            connections=counter(r['connections']),opened=counter(r['opened']),
            paths=len(samples),healthy=sum(p['fresh'] for p in samples),details=samples,
            fresh=selected.get('fresh',False),rtt=selected.get('rtt'),
            jitter=selected.get('jitter'),loss=selected.get('loss')))
    return sorted(result,key=lambda r:r['port'])

def collect(stamps,identify,fetch):
    items=[]
    for stamp in stamps:
        item=dict(state='unavailable',routes=[])
        try:
            unit=stamp['unit']
            check(unit in UNITS and re.fullmatch(r'\d+\.\d+\.\d+-rc\.\d+',stamp['version']))
            item.update(name=unit,version=stamp['version'])
            plan=stamp['plan']
            check(type(plan['port']) is int and 1024<=plan['port']<=65535)
            def same_process(unit=unit,stamp=stamp,plan=plan):
                actual=(identify(unit) if identify is not None else
                        process_proof(unit,stamp['identity']['pid'],plan['port']))
                return actual==stamp['identity']
            check(same_process())
            rows=fetch(plan['port'])
            check(same_process())
            now=int(time.time()*1000)
            item.update(routes=read_routes(plan,rows,now),state='observed',observed=now)
        except (ValueError,TypeError,KeyError,IndexError,AttributeError,OSError,RuntimeError,http.client.HTTPException,subprocess.SubprocessError):
            pass
        items.append(item)
    return items
