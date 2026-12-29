"""Offline export of authenticated plan contents, unrelated to the admin password."""
import getpass
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import time

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/'vendor'))
from nacl import pwhash,secret
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
STATE=Path('/var/lib/pvnetwork-panel')
MAGIC=b'PVNbackup1\n'
SLUG=re.compile(r'(?:[a-f0-9]{10}|ha-[a-f0-9]{32})')
LIMIT=16*1024**2

def safe_read(path,limit):
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        meta=os.fstat(f.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_size>limit or meta.st_mode & 0o077:
            raise ValueError('unsafe file')
        data=f.read(limit+1)
        if len(data)>limit:
            raise ValueError('size')
        return data

def capture(root,state):
    aes=AESGCM(bytes.fromhex(json.loads(safe_read(root/'.vault',8192))['seal']))
    plans={}
    size=0
    before=sorted(state.glob('*.sealed'))
    for path in before:
        if not SLUG.fullmatch(path.stem):
            raise ValueError('invalid plan file')
        data=safe_read(path,1048576)
        size+=len(data)
        if size>LIMIT or len(plans)>=500:
            raise ValueError('plan limit')
        plans[path.stem]=json.loads(aes.decrypt(data[:12],data[12:],path.stem.encode()))
    if before!=sorted(state.glob('*.sealed')):
        raise ValueError('plans changed')
    return plans

def box(password,salt):
    kdf=pwhash.argon2id
    key=kdf.kdf(secret.SecretBox.KEY_SIZE,password.encode(),salt,
                opslimit=kdf.OPSLIMIT_INTERACTIVE,memlimit=kdf.MEMLIMIT_INTERACTIVE)
    return secret.SecretBox(key)

def seal(plans,password):
    data=json.dumps(dict(version=1,plans=plans),ensure_ascii=False).encode()
    salt=secrets.token_bytes(pwhash.argon2id.SALTBYTES)
    result=MAGIC+salt+box(password,salt).encrypt(data)
    if len(result)>LIMIT:
        raise ValueError('size')
    return result

def unseal(data,password):
    split=len(MAGIC)+pwhash.argon2id.SALTBYTES
    if not data.startswith(MAGIC) or len(data)>LIMIT:
        raise ValueError('bad format')
    payload=json.loads(box(password,data[len(MAGIC):split]).decrypt(data[split:]))
    plans=payload['plans']
    if payload['version']!=1 or not isinstance(plans,dict) or len(plans)>500 or not all(
            SLUG.fullmatch(k) and isinstance(v,dict) for k,v in plans.items()):
        raise ValueError('invalid data')
    return plans

def run(args):
    os.umask(0o077)
    if os.getuid()!=0 or not sys.stdin.isatty():
        sys.exit('Use sudo in an interactive terminal.')
    if args==['backup']:
        plans=capture(BASE,STATE)
        pw=getpass.getpass('Backup passphrase (12+ characters) › ')
        if len(pw)<12 or pw.isspace() or pw!=getpass.getpass('Repeat passphrase › '):
            sys.exit('رمز معتبر نیست یا تکرار آن یکسان نیست.')
        payload=seal(plans,pw)
        if plans!=unseal(payload,pw):
            raise ValueError('backup check')
        name='pvnetwork-'+time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(4)+'.pvn'
        dest=Path('/root')/name
        with dest.open('xb') as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        print('Encrypted backup verified ·',dest,'· plans',len(plans))
    elif len(args)==2 and args[0]=='verify':
        plans=unseal(safe_read(Path(args[1]),LIMIT),getpass.getpass('Backup passphrase › '))
        print('پشتیبان معتبر است · plans',len(plans))
    else:
        sys.exit('pvnetwork backup | pvnetwork verify FILE')

if __name__=='__main__':
    try: run(sys.argv[1:])
    except Exception: sys.exit('عملیات انجام نشد. دسترسی، رمز و سلامت فایل را بررسی کنید.')
