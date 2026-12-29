"""Enrollment for known edge units. Called by the administrator, never by HTTP."""
import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path

def enrolled(inv, expected, version):
    """Match root-approved files, live executable, arguments and all socket owners."""
    if set(expected)!=set(inv.UNITS) or not re.fullmatch(r'\d+\.\d+\.\d+-rc\.\d+',version):
        raise ValueError('scope')
    def require(ok):
        if not ok: raise ValueError('identity')
    def trusted(path):
        status=path.lstat()
        require(path.is_absolute() and path.resolve()==path and stat.S_ISREG(status.st_mode)
                and status.st_uid==0 and not status.st_mode & 0o022)
    require(os.geteuid()==0)
    binary=Path('/usr/local/bin/pvnt')
    trusted(binary)
    listeners=subprocess.check_output(['/usr/bin/ss','-H','-lntp'],text=True,timeout=10).splitlines()
    aliases={}
    records=[]
    for unit in inv.UNITS:
        meta=expected[unit]
        info=inv.identity(unit)
        pid=info['MainPID']
        file=Path(meta['config'])
        trusted(file)
        trusted(Path(info['FragmentPath']))
        proc=Path('/proc')/pid
        require((proc/'exe').samefile(binary))
        require(str(file).encode() in (proc/'cmdline').read_bytes().split(b'\0'))
        raw=file.read_bytes()
        require(hashlib.sha256(raw).hexdigest()==meta['sha'])
        plan=inv.describe(json.loads(raw),aliases)
        for port in [plan['port']]+[r['port'] for r in plan['routes'].values()]:
            matches=[l for l in listeners if len(l.split())>=5 and l.split()[3].endswith(':'+str(port))]
            require(len(matches)==1 and matches[0].split()[3]=='127.0.0.1:'+str(port)
                    and 'pid='+pid+',' in matches[0])
        proof=inv.process_proof(unit,pid,plan['port'])
        def owns_listener(proof):
            for fd in (proc/'fd').iterdir():
                try:
                    if os.readlink(fd)=='socket:['+proof['inode']+']':return True
                except FileNotFoundError:
                    continue
            return False
        require(owns_listener(proof))
        data_ids={}
        for route in plan['routes'].values():
            port=route['port']
            identity=inv.process_proof(unit,pid,port)
            require(owns_listener(identity))
            data_ids[str(port)]=identity
        require(inv.identity(unit)==info)
        records.append(dict(unit=unit,identity=proof,data_ids=data_ids,version=version,plan=plan))
    return records
