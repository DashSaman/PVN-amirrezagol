"""Per-input route policy, accounting and a Linux splice fast path for plain TCP."""
from collections import deque
import contextlib
import errno
import hashlib
import os
import re
import socket
import threading
import time

from ingress import require

MODES=('priority','latency','least','spread','sticky')
DEFAULTS=dict(strategy='priority',hold=30,margin=20,budget=24,quietFrom=-1,quietTo=-1,
              customer='',maxOpen=0,limitMiB=0,expires=0,rateKiB=0,fast=True,protected=False,mirror=False)

def validate(data):
    require(isinstance(data,dict) and set(data)<=DEFAULTS.keys(),'گزینهٔ مدیریت مسیر نامعتبر است.')
    opt={**DEFAULTS,**data}
    require(opt['strategy'] in MODES and type(opt['fast']) is bool and type(opt['protected']) is bool,'روش انتخاب مسیر معتبر نیست.')
    require(type(opt['mirror']) is bool and (not opt['mirror'] or opt['protected']),
            'ارسال هم‌زمان فقط در ورودی تأییدشدهٔ دارای رله مجاز است.')
    for k,lo,hi in [('hold',5,3600),('margin',5,80),('budget',1,144),
                    ('quietFrom',-1,23),('quietTo',-1,23),('maxOpen',0,50),
                    ('limitMiB',0,10485760),('expires',0,4102444800),('rateKiB',0,1048576)]:
        require(type(opt[k]) is int and lo<=opt[k]<=hi,'بازهٔ عددی سیاست ورودی را بررسی کنید.')
    a,b=opt['quietFrom'],opt['quietTo']
    require(a==b==-1 or (min(a,b)>=0 and a!=b),'ساعت شروع و پایان سکوت باید متفاوت باشند.')
    label=opt['customer']
    require(isinstance(label,str) and re.fullmatch(r'[\w .\-\u200c]{0,40}',label),
            'نام مشتری حداکثر ۴۰ نویسه و بدون علائم ویژه باشد.')
    opt['customer']=label.strip()
    require(opt['strategy']!='sticky' or opt['customer'],'برای مسیر ثابت مشتری، نام مشتری لازم است.')
    return opt

class Policy:
    """All calls run under the owning binding's admission lock."""
    def __init__(self,keys,options,clock=time.monotonic):
        self.clock=clock
        self.options=options
        self.keys=tuple(keys)
        self.active=self.rank(keys)[0]
        self.rows={k:dict(up=True,good=0,bad=0,since=None,ms=None,average=None,observed=None)
                   for k in keys}
        self.events=deque(maxlen=32)
        self.changes=deque(maxlen=144)
        self.cursor=0
        self.switches=0
        self.history={k:deque(maxlen=60) for k in keys}

    def rank(self,keys):
        if self.options['strategy']!='sticky':return list(keys)
        # Rendezvous assignment over approved identifiers. No names go on the wire.
        name=self.options['customer'].encode()+b'\0'
        return sorted(keys,key=lambda key:hashlib.sha256(name+key.encode()).digest(),reverse=True)

    def inherit(self,previous):
        # A customer renewal must not reset a failover budget or revive a dead lane.
        self.changes=previous.changes.copy()
        self.switches=previous.switches
        self.events=previous.events.copy()
        for k in self.keys:
            if k in previous.rows:
                self.rows[k]=previous.rows[k].copy()
                self.history[k]=previous.history[k].copy()
        if self.keys==previous.keys and self.options['strategy']==previous.options['strategy'] and (
                self.options['strategy']!='sticky' or self.options['customer']==previous.options['customer']):
            self.active=previous.active
            self.cursor=previous.cursor
        self.choose()

    def change(self,key,why):
        if self.active==key:return
        old=self.active
        self.active=key
        self.events.appendleft(dict(at=int(time.time()),before=old,after=key,reason=why))
        if old is not None and key is not None:
            self.switches+=1
            if why in ('faster','preferred'):self.changes.append(self.clock())

    def observe(self,key,ms,hard=False):
        now=self.clock()
        r=self.rows[key]
        r['observed']=int(time.time())
        r['ms']=ms
        self.history[key].append(ms)
        if ms is None:
            r.update(good=0,since=None,bad=r['bad']+1)
            if hard or r['bad']>=2:
                r.update(up=False,average=None)
        else:
            if r['since'] is None:r['since']=now
            r.update(good=r['good']+1,bad=0,average=ms if r['average'] is None else round(.75*r['average']+.25*ms,2))
            if r['good']>=2:r['up']=True

    def choose(self,hour=None):
        now=self.clock()
        viable=[k for k in self.rank(self.keys) if self.rows[k]['up']]
        if self.active not in viable:
            return self.change(next((k for k in viable if not self.rows[k]['bad']),
                              viable[0] if viable else None),'outage' if self.active else 'available')
        opt=self.options
        if opt['strategy'] in ('least','spread'):return
        while self.changes and self.changes[0]<=now-86400:self.changes.popleft()
        if len(self.changes)>=opt['budget']:return
        a,b=opt['quietFrom'],opt['quietTo']
        hour=time.gmtime().tm_hour if hour is None else hour
        if a>=0 and ((hour-a)%24 < (b-a)%24):return
        stable=[k for k in viable if self.rows[k]['good']>=2 and self.rows[k]['since'] is not None
                and now-self.rows[k]['since']>=opt['hold']]
        if not stable:return
        if opt['strategy'] in ('priority','sticky'):
            if viable.index(stable[0])<viable.index(self.active):
                self.change(stable[0],'preferred')
        else:
            best=min(stable,key=lambda k:self.rows[k]['average'])
            old=self.rows[self.active]['average']
            if old is not None and old-self.rows[best]['average']>=max(1,old*opt['margin']/100):
                self.change(best,'faster')

    def order(self,opened):
        viable=[k for k in self.rank(self.keys) if self.rows[k]['up']]
        if not viable:return []
        mode=self.options['strategy']
        if mode in ('spread','least'):
            n=self.cursor%len(viable)
            self.cursor+=1
            viable=viable[n:]+viable[:n]
            if mode=='least':viable.sort(key=lambda k:opened.get(k,0))
            return viable
        return sorted(viable,key=lambda k:k!=self.active)

    def metrics(self,key):
        h=self.history[key]
        ms=[value for value in h if value is not None]
        diffs=[abs(x-y) for x,y in zip(h,list(h)[1:]) if x is not None and y is not None]
        row=self.rows[key]
        return dict(up=row['up'],good=row['good'],bad=row['bad'],ms=row['ms'],average=row['average'],
                    observed=row['observed'],samples=len(h),failed=len(h)-len(ms),
                    jitter=round(sum(diffs)/len(diffs),2) if diffs else None)

    def report(self):
        return dict(options=dict(self.options),selected=self.active if self.options['strategy'] in ('priority','latency') else None,
                    lanes={k:self.metrics(k) for k in self.keys},
                    changes=self.switches,events=list(self.events))

def copy_stream(src,dst,account,fast,rate):
    # A pipe belongs to a single direction. Never rewind or resend a partial write.
    if fast and not rate and type(src) is socket.socket and type(dst) is socket.socket and hasattr(os,'splice'):
        try:
            r,w=os.pipe()
        except OSError:
            pass
        else:
            try:
                while True:
                    try:
                        size=os.splice(src.fileno(),w,65536)
                    except OSError as exc:
                        if exc.errno not in (errno.ENOSYS,errno.EINVAL,errno.EPERM,errno.EOPNOTSUPP):
                            raise
                        break
                    if not size:return
                    while size:
                        try:
                            n=os.splice(r,dst.fileno(),size)
                        except OSError as exc:
                            if exc.errno not in (errno.ENOSYS,errno.EINVAL,errno.EPERM,errno.EOPNOTSUPP):
                                raise
                            while size:
                                buf=os.read(r,size)
                                if not buf:raise OSError()
                                dst.sendall(buf)
                                account(len(buf),False)
                                size-=len(buf)
                            break
                        if not n:raise OSError()
                        account(n,True)
                        size-=n
                    else:continue
                    break
            finally:
                os.close(r)
                os.close(w)
    start=time.monotonic()
    sent=0
    while True:
        buf=src.recv(min(65536,max(1024,rate*128)) if rate else 65536)
        if not buf:return
        if rate:
            now=time.monotonic()
            start=max(start,now-sent/(1024*rate)-.125)
            time.sleep(max(0,start+(sent+len(buf))/(1024*rate)-now))
        dst.sendall(buf)
        sent+=len(buf)
        account(len(buf),False)

def relay(a,b,account,options):
    def one(src,dst):
        try:
            copy_stream(src,dst,account,options['fast'],options['rateKiB'])
        except Exception:
            for stream in (src,dst):
                with contextlib.suppress(Exception):stream.shutdown(socket.SHUT_RDWR)
        finally:
            with contextlib.suppress(Exception):dst.shutdown(socket.SHUT_WR)
    sender=threading.Thread(target=one,args=(a,b),daemon=True)
    sender.start()
    one(b,a)
    sender.join()
