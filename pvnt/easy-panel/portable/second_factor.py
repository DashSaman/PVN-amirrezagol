"""Optional TOTP. Enrollment and recovery are local root-only operations."""
import base64
import getpass
import json
import os
from pathlib import Path
import re
import secrets
import sys
import time
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.twofactor import InvalidToken
from cryptography.hazmat.primitives.twofactor.totp import TOTP

ROOT=Path(__file__).resolve().parents[1]
NAME='authenticator.bin'
LABEL=b'PVNetwork/Community/TOTP/v1'
def match(key,code,now):
    if not isinstance(code,str) or not re.fullmatch('[0-9]{6}',code):
        return None
    otp=TOTP(key,6,hashes.SHA1(),30)
    for step in (int(now)//30,int(now)//30-1,int(now)//30+1):
        try:
            otp.verify(code.encode('ascii'),step*30)
            return step
        except InvalidToken:
            continue
    return None

def protect(key,cipher):
    nonce=secrets.token_bytes(12)
    return nonce+cipher.encrypt(nonce,key,LABEL)

def accepted(code,cipher,state,root=ROOT,now=None):
    try:
        try:
            with os.fdopen(os.open(root/NAME,os.O_RDONLY|os.O_NOFOLLOW),'rb') as f:
                data=f.read(96)
        except FileNotFoundError:
            return True
        key=cipher.decrypt(data[:12],data[12:],LABEL)
        step=match(key,code,time.time() if now is None else now)
        if step is None:
            return False
        # Called under the same server lock as password verification.
        stamp=Path(state)/'last-otp'
        if stamp.exists() and step<=int(stamp.read_text()):
            return False
        temp=stamp.with_name('.otp-'+secrets.token_hex(8))
        with temp.open('x') as out:
            out.write(str(step))
            out.flush()
            os.fsync(out.fileno())
        temp.replace(stamp)
        return True
    except Exception:
        return False

def admin(args):
    if os.getuid()!=0 or not sys.stdin.isatty() or not sys.stdout.isatty():
        sys.exit('Use sudo pvnetwork mfa from a private interactive terminal.')
    path=ROOT/NAME
    if args==['disable']:
        if input('Type DISABLE to remove the second factor › ')=='DISABLE':
            path.unlink()
            print('Second factor disabled.')
        return
    if path.exists():
        print('ورود دومرحله‌ای فعال است. 2FA enabled.')
        return
    if args!=['enable']:
        print('sudo pvnetwork mfa enable')
        return
    os.umask(0o077)
    secret=secrets.token_bytes(20)
    print('Authenticator · PV Network · admin · TOTP / SHA1 / 6 digits / 30 seconds')
    print('این کلید را خصوصی نگه دارید. Enter this secret in your authenticator.')
    print(base64.b32encode(secret).decode())
    if match(secret,getpass.getpass('کد ۶ رقمی / Code › '),time.time()) is None:
        sys.exit('Invalid code. No change.')
    cipher=AESGCM(bytes.fromhex(json.loads((ROOT/'.vault').read_bytes())['seal']))
    tmp=ROOT/('.mfa-'+secrets.token_hex(8))
    try:
        tmp.write_bytes(protect(secret,cipher))
        tmp.chmod(0o644)
        os.link(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)
    print('برای ورود بعدی کد لازم است. 2FA enabled for future sign-ins.')

if __name__=='__main__':
    admin(sys.argv[1:])
