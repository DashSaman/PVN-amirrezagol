"""Explicitly paired, private, least-privilege Telegram control of local panel inputs."""
from contextlib import suppress
import getpass
import hashlib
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
CONFIG=ROOT/'bot.sealed'
LABEL=b'PVNetwork/Community/bot/v1'
STATE='off'
MODES={'priority':'اولویت','latency':'تأخیر کمتر','least':'کمترین اتصال','spread':'نوبتی','sticky':'ثابت مشتری'}

def validate(c):
    if (set(c)!={'token','admin','viewer','epoch','since'} or type(c['since'])!=int or
        not re.fullmatch(r'[0-9]{5,16}:[A-Za-z0-9_-]{30,80}',c['token']) or
        not re.fullmatch('[a-f0-9]{32}',c['epoch'])):raise ValueError('settings')
    if not c['admin'] or any(type(c[k])!=list for k in ('admin','viewer')):raise ValueError('admin')
    ids=c['admin']+c['viewer']
    if (len(ids)>16 or any(type(n)!=int or not 1<=n<2**52 for n in ids)
            or len(ids)!=len(set(ids))):raise ValueError('account')
    return c

def save(cfg):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key=bytes.fromhex(json.loads((ROOT/'.vault').read_bytes())['seal'])
    nonce=secrets.token_bytes(12)
    blob=nonce+AESGCM(key).encrypt(nonce,json.dumps(validate(cfg)).encode(),LABEL)
    tmp=ROOT/('.pair-'+secrets.token_hex(8))
    try:
        with tmp.open('xb') as f:f.write(blob)
        tmp.chmod(0o644)
        os.link(tmp,CONFIG)
    finally:tmp.unlink(missing_ok=True)

def read():
    import linux_support
    data=CONFIG.read_bytes()
    return validate(json.loads(linux_support.seal().decrypt(data[:12],data[12:],LABEL)))

def call(cfg,method,body):
    if method not in ('getUpdates','sendMessage','answerCallbackQuery'):raise ValueError('method')
    conn=http.client.HTTPSConnection('api.telegram.org',timeout=23)
    try:
        conn.request('POST','/bot'+cfg['token']+'/'+method,json.dumps(body).encode(),{'Content-Type':'application/json'})
        res=conn.getresponse()
        if res.status!=200:raise OSError('telegram')
        doc=json.loads(res.read(262144))
        if doc.get('ok') is not True:raise OSError('telegram')
        return doc['result']
    finally:conn.close()

def button(label,data):return dict(text=label,callback_data=data)

def menu():
    return [[button('ورودی‌ها','/inputs'),button('سلامت','/health')],
            [button('مسیرها','/paths'),button('کلاستر','/cluster')],
            [button('مصرف','/traffic'),button('رویدادها','/events')],
            [button('پایش و هشدار','/alerts'),button('عیب‌یابی','/doctor')],
            [button('آزمون محلی','/check'),button('راهنما','/help')]]

def reply(uid,text,keys=None):
    data=dict(chat_id=uid,text=text[:3500],protect_content=True)
    data['reply_markup']={'inline_keyboard':menu() if keys is None else keys}
    return data

def authorized(cfg,message,actor):
    chat=message.get('chat') or {}
    uid=actor.get('id')
    if (chat.get('type')!='private' or type(uid)!=int or chat.get('id')!=uid
            or actor.get('is_bot') is not False or uid not in cfg['admin']+cfg['viewer']):return False
    return True

def number(value,lo,hi):
    if not re.fullmatch(r'[0-9]{1,9}',value) or not lo<=int(value)<=hi:raise ValueError('range')
    return int(value)

def safe_targets(status):
    return [(k,t) for k,t in sorted(status['targets'].items()) if t.get('fresh')]

def version(targets):
    return hashlib.sha256(json.dumps(targets,sort_keys=True).encode()).hexdigest()

def state(name):return Path(os.environ['STATE_DIRECTORY'])/name

def write_state(path,data):
    temp=path.with_name('.new-'+secrets.token_hex(10))
    try:
        with temp.open('xb') as f:
            os.fchmod(f.fileno(),0o600)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp,path)
    finally:temp.unlink(missing_ok=True)

def checkpoint_input(row,targets,epoch):
    import linux_support
    data={k:row[k] for k in ('port','targets','options','country')}
    data.update(epoch=epoch,signature=version(targets))
    nonce=secrets.token_bytes(12)
    sealed=linux_support.seal().encrypt(nonce,json.dumps(data).encode(),LABEL+b'/input')
    write_state(state('policy-%d.bin'%row['port']),nonce+sealed)

def saved_input(row,targets,epoch):
    import linux_support
    blob=state('policy-%d.bin'%row['port']).read_bytes()
    item=json.loads(linux_support.seal().decrypt(blob[:12],blob[12:],LABEL+b'/input'))
    if (item['epoch']!=epoch or item['signature']!=version(targets) or item['port']!=row['port']
            or item['country']!=row['country'] or item['options']['protected']!=row['protected']):
        raise ValueError('stale input')
    return item

class Controller:
    def __init__(self,manager,lock,cfg,clock=time.time):
        self.manager=manager
        self.lock=lock
        self.cfg=validate(cfg)
        self.clock=clock
        self.pending={}
        self.last={}
        self.seen=-1
        self.subscribers=set()
        self.sent={}
        self.observed=None
        self.next_alert=0
        if 'STATE_DIRECTORY' in os.environ:
            with suppress(FileNotFoundError):
                data=json.loads(state('subscriptions.json').read_bytes())
                if data['epoch']==self.cfg['epoch']:
                    self.subscribers=set(data['users']).intersection(self.cfg['admin']+self.cfg['viewer'])

    def notify(self,active,request=call):
        import alerts
        if not self.subscribers or not self.lock.acquire(timeout=.1):return
        try:counts=alerts.totals([b.snapshot() for b in list(self.manager.bindings.values())])
        finally:self.lock.release()
        if self.observed!=counts:
            self.observed=counts
            return
        if self.clock()<self.next_alert:return
        self.next_alert=self.clock()+60
        for uid in sorted(self.subscribers):
            if self.sent.get(uid,(0,0,0,0))==counts:continue
            if not active():break
            note=('بازیابی مسیرها' if not any(counts) else
                   'قطع کامل %d، افت مسیر %d، بدون پشتیبان %d، پایان اعتبار یا حجم %d'%counts)
            try:
                request(self.cfg,'sendMessage',reply(uid,'پیوی نتورک · '+note))
                self.sent[uid]=counts
            except Exception:continue

    def dispatch(self,update,active=lambda:True):
        item=update.get('update_id')
        if type(item)!=int or item<=self.seen:return None
        self.seen=item
        cb=update.get('callback_query')
        msg=(cb if cb else update).get('message') or {}
        who=(cb or msg).get('from') or {}
        if not authorized(self.cfg,msg,who):return None
        if any(k in msg for k in ('forward_origin','forward_from','via_bot','sender_chat','edit_date')):return None
        uid=who['id']
        now=self.clock()
        body=cb.get('data') if cb else msg.get('text')
        if not isinstance(body,str) or len(body)>140:return None
        if not cb and (type(msg.get('date'))!=int or msg['date']<max(self.cfg['since'],now-120) or msg['date']>now+5):return None
        if cb and (msg.get('date',0)<self.cfg['since'] or len(body.encode())>64):return None
        if self.last.get(uid,0)>now:return None
        self.last[uid]=now+.35
        if not self.lock.acquire(timeout=.3):return reply(uid,'پنل مشغول است. دوباره تلاش کنید.')
        try:
            if active():return self.command(uid,body.strip().split(),now)
        except Exception:
            return reply(uid,'عملیات پذیرفته نشد. وضعیت و مقادیر ورودی را بررسی کنید.')
        finally:self.lock.release()

    def command(self,uid,words,now):
        import operations,edition
        admin=uid in self.cfg['admin']
        if not words:return None
        op,*args=words
        if op in ('/start','/help'):
            text='پیوی نتورک · '+('مدیر' if admin else 'مشاهده‌گر')+'\n/inputs  /paths  /cluster  /traffic  /health  /events  /show PORT\n/alerts  /doctor  /history PORT'
            if admin:text+=('\n/customers  /check  /pause PORT  /resume PORT\n/renew PORT DAYS  /quota PORT MiB'
                    '\n/rate PORT KiB  /max PORT COUNT  /mirror PORT on|off\n/mode PORT priority|latency|least|spread|sticky'
                    '\n/primary PORT INDEX  /add PORT tcp|socks INDEX INDEX  /remove PORT\n/customer PORT NAME  /expiry PORT DAYS  /paths_for PORT INDEX INDEX\n/watch PORT HOLD MARGIN BUDGET  /quiet PORT FROM TO  /quiet PORT off\n/save PORT  /restore PORT  /cancel')
            return reply(uid,text)
        if op=='/alerts':
            if args:
                if args not in (['on'],['off']):raise ValueError('alerts')
                updated=self.subscribers.copy()
                if args==['on']:updated.add(uid)
                else:updated.discard(uid)
                write_state(state('subscriptions.json'),json.dumps(dict(epoch=self.cfg['epoch'],users=sorted(updated))).encode())
                self.subscribers=updated
                self.sent.pop(uid,None)
            return reply(uid,'هشدار شمارشی این حساب · '+('فعال' if uid in self.subscribers else 'خاموش'),
                [[button('دریافت هشدار','/alerts on'),button('قطع هشدار','/alerts off')]]+menu())
        if op in ('/events','/health'):
            ops=operations.snapshot()
            if op=='/health':return reply(uid,f"حافظه {ops['rss_mib']} MiB · کارکرد {ops['uptime']} s · فضای آزاد {ops['disk_free_mib']} MiB")
            return reply(uid,'رخدادهای اخیر\n'+'\n'.join(f'{k} · {c}' for t,k,c in ops['events'][:10]))
        if op=='/check' and admin and edition.permit('continuity'):
            import continuity
            r=continuity.run()
            return reply(uid,'آزمون محلی · '+(f"{r['switches']} جابه‌جایی، {r['backendConnections']} اتصال مقصد" if r else 'کمی بعد تلاش کنید.'))
        status=self.manager.status()
        rows={r['port']:r for r in status['inputs']}
        targets=safe_targets(status)
        if op in ('/inputs','/traffic','/status','/customers'):
            if op=='/customers' and not admin:return reply(uid,'فقط مدیر')
            lines=[]
            buttons=[]
            for port,r in rows.items():
                o=r['options']
                description=f"{port} · {r['open']} باز · {r['bytes']//1024} KiB · {r['blocked'] or 'مجاز'}"
                if op=='/customers':
                    end=time.strftime('%Y-%m-%d UTC',time.gmtime(o['expires'])) if o['expires'] else 'بدون انقضا'
                    description+=f" · {o['customer'] or '—'} · {end}"
                lines.append(description)
                buttons.append([button('ورودی '+str(port),'/show '+str(port))])
            return reply(uid,'\n'.join(lines) or 'ورودی مستقلی ثبت نشده است.',buttons+menu())
        if op=='/doctor':
            import alerts
            health=alerts.totals(list(rows.values()))
            lines=['قطع کامل %d · افت مسیر %d · بدون پشتیبان %d · پایان اعتبار یا حجم %d'%health]
            if status.get('catalogError'):lines.append('فهرست مسیرها در دسترس نیست.')
            if status.get('protectError'):lines.append('پروفایل حفظ نشست نامعتبر است.')
            if not targets:lines.append('مسیر مجاز در دسترس نیست.')
            for p,r in rows.items():
                if r['protected'] and r['readyStreams']<r['open']:lines.append(str(p)+' · پشتیبان آماده نیست.')
                if r['blocked']:lines.append(str(p)+' · '+r['blocked'])
            return reply(uid,'\n'.join(lines))
        if op=='/history' and len(args)==1:
            row=rows[number(args[0],23000,23999)]
            entries=[time.strftime('%H:%M UTC',time.gmtime(e['at']))+' · '+e['reason'] for e in row['events'][:12]]
            return reply(uid,'\n'.join(entries) or 'هنوز جابه‌جایی ثبت نشده است.')
        if op=='/cluster':
            return reply(uid,'کلاستر ایران · '+('فعال' if status.get('running') else 'غیرفعال')+
                f"\nاعضای ثبت‌شده {len(status.get('waiting',[]))} · مسیرهای مجاز {len(targets)}")
        if op=='/paths':
            return reply(uid,'\n'.join(f"{i}. {t['country']} · {t.get('label') or t['mode']} · {t['port']}" for i,(_,t) in enumerate(targets,1)) or 'مسیری ثبت نشده است.')
        if op=='/show' and len(args)==1:
            port=number(args[0],23000,23999)
            r=rows[port]
            lines=[f"{port} · {MODES[r['options']['strategy']]} · {r['open']} باز · {r['migrations']} انتقال · {r['interrupted']} وقفه"]
            for i,k in enumerate(r['targets'],1):
                lane=r['lanes'][k]
                lines.append(f"{i}. {'سالم' if lane['up'] else 'اختلال'} · {lane['ms']} ms · {r['streams'].get(k,0)} اتصال")
            keys=[]
            if admin:
                action='/resume' if r['blocked']=='paused' else '/pause'
                keys=[[button('پذیرش مجدد' if action=='/resume' else 'توقف پذیرش تازه',f'{action} {port}'),
                       button('تمدید ۳۰ روز',f'/renew {port} 30')],
                      [button('اولویت',f'/mode {port} priority'),button('کمترین تأخیر',f'/mode {port} latency')]]
                keys.append([button('ذخیرهٔ سیاست',f'/save {port}'),button('بازگردانی سیاست',f'/restore {port}')])
                keys.append([button('سوابق',f'/history {port}'),button('توزیع نوبتی',f'/mode {port} spread')])
            if admin and r['protected']:keys.append([button('ارسال هم‌زمان',f'/mirror {port} on'),button('پشتیبان گرم',f'/mirror {port} off')])
            return reply(uid,'\n'.join(lines),keys+menu())
        if not admin:return reply(uid,'این نقش فقط مجوز مشاهده دارد.')
        if op=='/cancel':
            self.pending.pop(uid,None)
            return reply(uid,'درخواست معلق لغو شد.')
        if op=='/confirm' and len(args)==1:
            job=self.pending.get(uid)
            if not job or job[0]<=now or not secrets.compare_digest(job[1],args[0]):return reply(uid,'تأیید نامعتبر یا منقضی شده است.')
            _,_,command,payload,signature=self.pending.pop(uid)
            if not edition.permit(command) or (signature and signature!=version(targets)):raise ValueError('changed')
            try:
                if command=='checkpoint':
                    row=rows[payload['port']]
                    if row['revision']!=payload['revision']:raise ValueError('revision')
                    checkpoint_input(row,targets,self.cfg['epoch'])
                else:self.manager.handle(command,payload,None)
            except Exception:
                with suppress(OSError):operations.record('bot-change',409)
                raise
            with suppress(OSError):operations.record('bot-change',200)
            return reply(uid,f"انجام شد · ورودی {payload['port']}")
        port=number(args[0],23000,23999)
        choices=args[1:]
        signature=None
        action='ha-bind'
        if op=='/add' and len(choices)>=2 and choices[0] in ('tcp','socks'):
            wanted=[targets[number(s,1,len(targets))-1][0] for s in choices[1:]]
            if port in rows or len(set(wanted))!=len(wanted) or len(wanted)>8:raise ValueError('targets')
            payload=dict(port=port,revision='new',confirmed=True,targets=wanted,options={'protected':choices[0]=='tcp'})
            signature=version(targets)
        else:
            r=rows[port]
            payload=dict(port=port,revision=r['revision'],confirmed=True)
            if op in ('/pause','/resume') and not choices:
                action='ha-intake'
                payload['paused']=op=='/pause'
            elif op=='/renew' and len(choices)==1:
                action='ha-renew'
                payload['days']=number(choices[0],1,365)
            elif op=='/remove' and not choices and r['open']==0:
                action='ha-unbind'
            elif op=='/save' and not choices:
                action='checkpoint'
                signature=version(targets)
            elif op=='/restore' and not choices:
                saved=saved_input(r,targets,self.cfg['epoch'])
                signature=version(targets)
                payload.update(options=saved['options'],targets=saved['targets'])
            elif op=='/paths_for' and 1<=len(choices)<=8:
                signature=version(targets)
                names=[targets[number(s,1,len(targets))-1][0] for s in choices]
                if len(names)!=len(set(names)):raise ValueError('duplicate route')
                payload.update(options=r['options'],targets=names)
            elif op in ('/watch','/quiet','/customer','/expiry') and choices:
                import lanes
                opts=dict(r['options'])
                if op=='/watch' and len(choices)==3:
                    opts.update(hold=number(choices[0],5,3600),margin=number(choices[1],5,80),budget=number(choices[2],1,144))
                elif op=='/quiet' and choices==['off']:opts.update(quietFrom=-1,quietTo=-1)
                elif op=='/quiet' and len(choices)==2:
                    opts.update(quietFrom=number(choices[0],0,23),quietTo=number(choices[1],0,23))
                elif op=='/customer':opts['customer']=' '.join(choices)
                elif op=='/expiry' and len(choices)==1:
                    days=number(choices[0],0,365)
                    opts['expires']=int(now)+days*86400 if days else 0
                else:raise ValueError('settings')
                payload.update(options=lanes.validate(opts),targets=list(r['targets']))
            elif len(choices)==1:
                opts=dict(r['options'])
                keys=list(r['targets'])
                value=choices[0]
                if op=='/mode' and value in MODES:opts['strategy']=value
                elif op=='/primary':
                    key=keys.pop(number(value,1,len(keys))-1)
                    keys.insert(0,key)
                    opts['strategy']='priority'
                elif op=='/mirror' and r['protected'] and value in ('on','off'):opts['mirror']=value=='on'
                elif op=='/quota':opts['limitMiB']=number(value,0,10485760)
                elif op=='/rate':opts['rateKiB']=number(value,0,1048576)
                elif op=='/max':opts['maxOpen']=number(value,0,20)
                else:raise ValueError('action')
                payload.update(options=opts,targets=keys)
            else:raise ValueError('action')
        nonce=secrets.token_hex(12)
        self.pending[uid]=(now+120,nonce,action,payload,signature)
        return reply(uid,'درخواست تغییر · '+' '.join(words)+'\nتأیید یک‌بارمصرف تا دو دقیقه معتبر است. نشست باز بسته نمی‌شود.',
                     [[button('تأیید','/confirm '+nonce),button('لغو','/cancel')]])

def cycle(control,offset,checkpoint,active,request=call):
    cfg=control.cfg
    updates=request(cfg,'getUpdates',dict(offset=offset,timeout=15,limit=10,allowed_updates=['message','callback_query']))
    for update in updates:
        if not active():break
        i=update.get('update_id')
        if type(i)!=int or i<offset:continue
        offset=i+1
        checkpoint(offset)
        response=control.dispatch(update,active)
        if response and active():
            cb=update.get('callback_query')
            if cb:request(cfg,'answerCallbackQuery',dict(callback_query_id=cb['id']))
            request(cfg,'sendMessage',response)
    return offset

def worker(manager,lock):
    global STATE
    marker=None
    path=Path(os.environ['STATE_DIRECTORY'])/'bot-offset.json'
    while True:
        try:
            if not CONFIG.exists():
                STATE='off'
                marker=None
                time.sleep(3)
                continue
            stamp=hashlib.sha256(CONFIG.read_bytes()).digest()
            if marker!=stamp:
                cfg=read()
                control=Controller(manager,lock,cfg)
                saved=json.loads(path.read_bytes()) if path.exists() else {}
                offset=saved.get('next',0) if saved.get('epoch')==cfg['epoch'] else 0
                marker=stamp
            def checkpoint(position,cfg=cfg):
                write_state(path,json.dumps(dict(epoch=cfg['epoch'],next=position)).encode())
            def active(stamp=stamp):
                return CONFIG.is_file() and hashlib.sha256(CONFIG.read_bytes()).digest()==stamp
            offset=cycle(control,offset,checkpoint,active)
            control.notify(active)
            STATE='online'
        except Exception:
            STATE='error'
            marker=None
            time.sleep(6)

def start(manager,lock):
    threading.Thread(target=worker,args=(manager,lock),daemon=True,name='pvn-management').start()

def main():
    if os.getuid()!=0 or len(sys.argv)!=2:sys.exit('sudo pvnetwork bot status|enable|disable')
    os.umask(0o077)
    command=sys.argv[1]
    if command=='status':
        print('Configured' if CONFIG.is_file() else 'Off')
        return
    if not sys.stdin.isatty() or not sys.stderr.isatty():sys.exit('Use a private terminal.')
    if command=='enable':
        if CONFIG.exists():sys.exit('Already paired. Remove the old pairing first.')
        print('مدیران خصوصی به ورودی‌ها و تمدید دسترسی خواهند داشت. فقط شناسه‌های معتبر خودتان را وارد کنید.')
        if input('Enable Telegram administration? [yes/no] ')!='yes':return
        def accounts(title):
            s=getpass.getpass(title).strip()
            return [int(n.strip()) for n in s.split(',')] if s else []
        save(dict(token=getpass.getpass('Bot token: '),admin=accounts('Admin numeric ID(s): '),
                  viewer=accounts('Viewer numeric ID(s), optional: '),epoch=secrets.token_hex(16),since=int(time.time())))
        print('Paired. Use /start in a private chat.')
    elif command=='disable':
        if input('Revoke access and remove encrypted settings? [yes/no] ')=='yes':
            CONFIG.unlink(missing_ok=True)
            print('Off')
    else:sys.exit('sudo pvnetwork bot status|enable|disable')

if __name__=='__main__':
    try:main()
    except Exception:sys.exit('PV Network · pairing refused')
