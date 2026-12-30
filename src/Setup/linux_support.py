"""PVNT Easy on Linux. Read only admin-enrolled local status sockets."""
from pathlib import Path
import hmac, http.client, json, os, re, secrets, stat, subprocess, time, math
import inventory
from nacl import pwhash, exceptions
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SITES = {'de': (32116, ['DE']), 'fleet': (32117, ['US', 'FI', 'TR'])}
ROOT = Path(__file__).resolve().parents[1]
SECRET = None
def credential():
    global SECRET
    if SECRET is None:
        raw = (Path(os.environ['CREDENTIALS_DIRECTORY'])/'vault').read_bytes()
        record=json.loads(raw)
        if len(bytes.fromhex(record['seal'])) != 32 or not record['verifier'].startswith('$argon2id$'):
            raise RuntimeError('invalid credential')
        SECRET = record
    return SECRET

def check_login(user,value):
    if not isinstance(value,str) or not isinstance(user,str) or len(value)>128 or len(user)>80:
        return False
    record=credential()
    same_user=hmac.compare_digest(record['user'].encode(),user.strip().encode())
    try:
        ok=pwhash.verify(record['verifier'].encode(),value.encode())
    except (exceptions.InvalidkeyError,ValueError):
        return False
    return ok and same_user

def seal():
    return AESGCM(bytes.fromhex(credential()['seal']))

class Vault:
    """Bind each ciphertext to its plan ID. Existing Windows state stays on Windows."""
    def __init__(self,path=None,crypt=None):
        self.path=Path(path or os.environ['STATE_DIRECTORY'])
        self.crypt=crypt
    def _file(self, slug):
        if not re.fullmatch(r'(?:[a-f0-9]{10}|ha-[a-f0-9]{32})',slug):
            raise ValueError('bad plan')
        return self.path/(slug+'.sealed')
    def load(self,slug):
        path=self._file(slug)
        try:
            fd=os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        except FileNotFoundError:
            return None
        with os.fdopen(fd,'rb') as f:
            s=os.fstat(fd)
            if not stat.S_ISREG(s.st_mode) or s.st_mode & 0o077 or s.st_uid!=os.geteuid() or s.st_size>2**20:
                raise ValueError('unsafe plan')
            raw=f.read()
        return json.loads(seal().decrypt(raw[:12],raw[12:],slug.encode()))
    def save(self,slug,plan):
        dest=self._file(slug)
        tmp=self.path/('.new-'+secrets.token_hex(16))
        nonce=secrets.token_bytes(12)
        raw=nonce+seal().encrypt(nonce,json.dumps(plan).encode(),slug.encode())
        with os.fdopen(os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:
            try:
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
                os.link(tmp,dest)
            finally:
                tmp.unlink(missing_ok=True)
        fd=os.open(self.path,os.O_RDONLY|os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)

def unit_info(tag):
    return subprocess.check_output(['/usr/bin/systemctl','show','pvnt-rc16-'+tag+'.service',
        '--property=ActiveState,MainPID,FragmentPath,DropInPaths,MemoryCurrent,NRestarts'],
        encoding='utf8',timeout=3,stderr=subprocess.DEVNULL).splitlines()

def matches(tag,stamp):
    props=dict(line.split('=',1) for line in unit_info(tag) if '=' in line)
    return (props.get('ActiveState')=='active' and props.get('MainPID')==stamp['pid']
            and props.get('NRestarts')==stamp['restarts'] and props.get('FragmentPath')==
            '/etc/systemd/system/pvnt-rc16-'+tag+'.service' and props.get('DropInPaths')=='')

def status(port):
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=2)
    try:
        c.request('GET','/status',headers={'Connection':'close'})
        r=c.getresponse()
        if r.status!=200: raise ValueError('status')
        data=r.read(131073)
        if len(data)>131072: raise ValueError('oversize')
        return json.loads(data)
    finally:
        c.close()

def count(n):
    if type(n)!=int or not 0<=n<=2**53-1: raise ValueError('counter')
    return n

def read_old(tag,stamp):
    port,countries=SITES[tag]
    if not matches(tag,stamp): raise ValueError('identity drift')
    rows=status(port)
    if sorted(r['id'] for r in rows)!=sorted(countries) or not matches(tag,stamp):
        raise ValueError('route drift')
    result=[]
    for r in rows:
        paths=r['paths']
        if not 1<=len(paths)<=4: raise ValueError('paths')
        selected=next((x for x in paths if x['id']==r.get('active')), {})
        current=time.time()*1000-selected.get('probe_observed_at_ms',0)
        fresh=0<=current<20000
        rtt=selected.get('probe_rtt_ms')
        result.append(dict(country=r['id'], connections=count(r['connections']),opened=count(r['opened']),
            healthy=sum(1 for x in paths if x.get('state')=='healthy' and
                    0<=time.time()*1000-x.get('probe_observed_at_ms',0)<20000),
            paths=len(paths),fresh=fresh and selected.get('state')=='healthy',
            rtt=rtt if fresh and type(rtt) in (float,int) and math.isfinite(rtt) and 0<rtt<600000 else None))
    return result

def legacy():
    stamps=json.loads((ROOT/'approved.json').read_bytes())
    result=inventory.collect(stamps.get('edges',[]),None,status)
    for tag in SITES:
        item={'name':tag,'routes':[],'state':'unverified'}
        if tag in stamps:
            try:
                item.update(routes=read_old(tag,stamps[tag]),state='observed')
            except Exception:
                item['state']='unavailable'
        result.append(item)
    return result
