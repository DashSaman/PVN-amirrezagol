"""Opt-in local watchdog notifications. No incoming commands or remote destination selection."""
import getpass
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/'alerts.sealed'
LABEL=b'PVNetwork/Community/watch/v1'

def check(data):
    if (set(data)!={'token','chat'} or not re.fullmatch(r'[0-9]{5,16}:[A-Za-z0-9_-]{30,80}',data['token'])
        or not re.fullmatch(r'-?[1-9][0-9]{3,18}',data['chat'])):
        raise ValueError('invalid configuration')
    return data

def enable(data):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key=bytes.fromhex(json.loads((ROOT/'.vault').read_bytes())['seal'])
    nonce=secrets.token_bytes(12)
    blob=nonce+AESGCM(key).encrypt(nonce,json.dumps(check(data)).encode(),LABEL)
    tmp=ROOT/('.alerts-'+secrets.token_hex(8))
    try:
        with tmp.open('xb') as f:f.write(blob)
        tmp.chmod(0o644)
        os.link(tmp,CONFIG)
    finally:tmp.unlink(missing_ok=True)

def read():
    import linux_support
    blob=CONFIG.read_bytes()
    return check(json.loads(linux_support.seal().decrypt(blob[:12],blob[12:],LABEL)))

def totals(rows):
    # Only counts reach the transport. Even local labels, hostnames and ports are omitted.
    failed=partial=spare=limited=0
    for row in rows:
        paths=list(row['lanes'].values())
        unhealthy=sum(not p['up'] for p in paths)
        failed+=int(bool(paths) and unhealthy==len(paths))
        partial+=int(0<unhealthy<len(paths))
        spare+=int(row['protected'] and row['open']>row['readyStreams'])
        limited+=int(row['blocked'] in ('expired','volume'))
    return failed,partial,spare,limited

def deliver(data,counts):
    message=('PV Network · بازیابی ورودی‌ها' if not any(counts) else
             'PV Network · قطع کامل %d، افت مسیر %d، بدون پشتیبان %d، پایان اعتبار یا حجم %d'%counts)
    body=json.dumps({'chat_id':data['chat'],'text':message}).encode()
    client=http.client.HTTPSConnection('api.telegram.org',timeout=5)
    try:
        client.request('POST','/bot'+data['token']+'/sendMessage',body,{'Content-Type':'application/json'})
        response=client.getresponse()
        return response.status==200 and json.loads(response.read(32768)).get('ok') is True
    finally:client.close()

class Watch:
    def __init__(self):
        self.sent=(0,0,0,0)
        self.pending=None
        self.last=0
        self.lock=threading.Lock()
        self.status='idle'

    def process(self,counts,now):
        if not CONFIG.exists():
            self.sent=(0,0,0,0)
            self.pending=None
            self.status='idle'
            return
        if counts!=self.pending:
            self.pending=counts
            return
        if counts==self.sent or now<self.last:return
        self.last=now+60
        try:
            if deliver(read(),counts):
                self.sent=counts
                self.status='ok'
                return
        except Exception:pass
        self.status='failed'

    def poll(self,rows):
        if not self.lock.acquire(False):return
        def run():
            try:self.process(totals(rows),time.monotonic())
            except Exception:self.status='failed'
            finally:self.lock.release()
        try:threading.Thread(target=run,name='pvn-watch',daemon=True).start()
        except RuntimeError:self.lock.release()

watch=Watch()

def status():
    return watch.status if CONFIG.is_file() else 'off'

def main():
    if os.getuid()!=0 or len(sys.argv)!=2:sys.exit('sudo pvnetwork alerts status|enable|disable')
    os.umask(0o077)
    command=sys.argv[1]
    if command=='status':
        print('Configured' if CONFIG.is_file() else 'Off')
        return
    if not sys.stdin.isatty() or not sys.stderr.isatty():sys.exit('Private interactive terminal required.')
    if command=='enable':
        if CONFIG.exists():sys.exit('Already configured.')
        print('فقط تعداد موارد اختلال و بازیابی به تلگرام فرستاده می‌شود. هیچ فرمانی از پیام‌رسان پذیرفته نمی‌شود.')
        if input('Enable outbound Telegram alerts? [yes/no] ')!='yes':return
        enable({'token':getpass.getpass('Bot token: '),'chat':getpass.getpass('Chat ID: ')})
        print('Enabled. No test message sent.')
    elif command=='disable':
        if input('Disable and remove the saved alert settings? [yes/no] ')=='yes':
            CONFIG.unlink(missing_ok=True)
            print('Off')
    else:sys.exit('sudo pvnetwork alerts status|enable|disable')

if __name__=='__main__':
    try:main()
    except Exception:sys.exit('PV Network · alert settings could not be saved or removed.')
