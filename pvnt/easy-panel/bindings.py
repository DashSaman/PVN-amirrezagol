"""Independent loopback SOCKS5 inputs. No route, systemd or firewall mutations."""
import contextlib
import hashlib
import json
import re
import secrets
import socket
import socketserver
import threading
import time
from pathlib import Path

from concurrent.futures import ThreadPoolExecutor
import hubs
import lanes
import ingress
import inventory
from ingress import Refused, require, exact

LIMIT=12

class Catalog:
    """Only ports explicitly enrolled by the owner are destinations."""
    def __init__(self):
        self.lock=threading.Lock()
        self.until=0
        self.rows={}

    def read(self,force=False):
        import linux_support as linux
        with self.lock:
            if not force and time.monotonic()<self.until:return self.rows
            stamps=json.loads((linux.ROOT/'approved.json').read_bytes()).get('edges',[])
            rows={}
            for stamp,item in zip(stamps,inventory.collect(stamps,None,linux.status),strict=True):
                if item['state']!='observed':continue
                for route in item['routes']:
                    port=route['port']
                    cc=route['country']
                    proof=stamp.get('data_ids',{}).get(str(port))
                    if (not proof or not route['socks5'] or not re.fullmatch('[A-Z]{2}',cc)
                        or cc in ('IR','XX','ZZ') or not (1024<=port<=65535)):continue
                    key='port-'+str(port)
                    require(key not in rows,'شناسهٔ ورودی تکراری است.')
                    rows[key]=dict(country=cc,port=port,mode=route['mode'],fresh=route['fresh'],
                                   unit=stamp['unit'],proof=proof)
            self.rows=rows
            self.until=time.monotonic()+2
            return rows

    def open(self,key,cc):
        item=self.read().get(key)
        if not item or not item['fresh'] or item['country']!=cc:raise OSError()
        def verify():
            proof=item['proof']
            if inventory.process_proof(item['unit'],proof['pid'],item['port'])!=proof:
                raise OSError()
        verify()
        return handshake(item['port'],verify)

def handshake(port,verify):
    sock=socket.create_connection(('127.0.0.1',port),timeout=3)
    try:
        verify()
        sock.sendall(b'\x05\x01\x00')
        if exact(sock,2)!=b'\x05\x00':raise OSError()
        verify()
        return sock
    except BaseException:
        sock.close()
        raise

class Forward(socketserver.BaseRequestHandler):
    def handle(self):
        local=self.request
        local.settimeout(8)
        version,n=exact(local,2)
        if version!=5 or not n or 0 not in exact(local,n):
            local.sendall(b'\x05\xff')
            return
        local.sendall(b'\x05\x00')
        head=exact(local,4)
        if head[:3]!=b'\x05\x01\x00' or head[3] not in (1,3,4):
            local.sendall(b'\x05\x07\x00\x01'+bytes(6))
            return
        owner=self.server.owner
        with owner.admission:
            policy,cc=owner.policy,owner.country
            if owner.blocked():
                local.sendall(b'\x05\x02\x00\x01'+bytes(6))
                return
            keys=policy.order(owner.opened)
            owner.admitted+=1
        try:
            self.forward(local,owner,policy,cc,keys,head)
        finally:
            with owner.admission:owner.admitted-=1

    def forward(self,local,owner,policy,cc,keys,head):
        for key in keys:
            with owner.admission:
                if policy is not owner.policy:break
                owner.opened[key]=owner.opened.get(key,0)+1
            try:
                try:remote=owner.manager.open_target(key,cc)
                except Exception:
                    with owner.admission:
                        if policy is owner.policy:
                            policy.observe(key,None,True)
                            policy.choose()
                    continue
                # A CONNECT or application payload is never replayed on another lane.
                with contextlib.closing(remote):
                    remote.settimeout(None)
                    local.settimeout(None)
                    remote.sendall(head)
                    lanes.relay(local,remote,owner.account,policy.options)
                return
            finally:
                with owner.admission:
                    owner.opened[key]-=1
                    if not owner.opened[key]:del owner.opened[key]
        local.sendall(b'\x05\x03\x00\x01'+bytes(6))

class Binding:
    def __init__(self,manager,port,keys,country,options):
        self.manager=manager
        self.draining=False
        self.limit=manager.limit
        self.handling=self.admitted=0
        self.opened={}
        self.admission=threading.Lock()
        self.port=port
        self.total=self.fast_bytes=0
        self.change(keys,country,options)
        try:self.listener=ingress.LocalServer(('127.0.0.1',port),Forward)
        except OSError:raise Refused('پورت آزاد نیست. سرویس قبلی تغییری نکرد.') from None
        self.listener.owner=self
        try:threading.Thread(target=self.listener.serve_forever,args=(.15,),daemon=True).start()
        except BaseException:
            self.listener.server_close()
            raise

    def release_slot(self):
        with self.admission:
            self.handling-=1
            self.limit.release()

    def blocked(self):
        opt=self.policy.options
        if opt['expires'] and opt['expires']<=time.time():return 'expired'
        if opt['limitMiB'] and self.total>=opt['limitMiB']*1048576:return 'volume'
        if opt['maxOpen'] and self.admitted>=opt['maxOpen']:return 'concurrency'
        return None

    def account(self,n,kernel):
        with self.admission:
            self.total+=n
            if kernel:self.fast_bytes+=n

    def change(self,keys,country,options):
        with self.admission:
            before=getattr(self,'policy',None)
            self.policy=lanes.Policy(keys,options)
            if before is not None:
                self.policy.inherit(before)
            self.keys=tuple(keys)
            self.country=country
            self.rev=secrets.token_hex(12)

    def snapshot(self):
        with self.admission:
            return dict(port=self.port,targets=list(self.keys),country=self.country,revision=self.rev,
                        streams=dict(self.opened),open=self.handling,bytes=self.total,kernelBytes=self.fast_bytes,
                        blocked=self.blocked(),**self.policy.report())

    def remove(self):
        with self.admission:
            require(not self.handling,'ورودی اتصال باز دارد. هیچ نشستی بسته نشد.')
            self.draining=True
        self.listener.shutdown()
        self.listener.server_close()

class Manager(hubs.Manager):
    def __init__(self):
        super().__init__()
        self.catalog=Catalog()
        self.bindings={}
        self.sources={}
        self.sampling=threading.Lock()
        self.sample_set=()
        self.poller=None
        self.stop_sampling=threading.Event()
        self.limit=threading.BoundedSemaphore(20)

    def available(self,force=False):
        result={}
        for key,row in self.catalog.read(force).items():
            result[key]={k:row[k] for k in ('port','country','mode','fresh')}
        for key,member in list(self.sources.items()):
            link=member.client.get_transport()
            result[key]=dict(port=member.port,country=member.country,mode='plan',fresh=bool(link and link.is_active()))
        runtime=self.runtime
        if runtime and runtime.dns is None and runtime.listener:
            h=runtime.status()
            result['iran-auto']=dict(port=h['port'],country=runtime.members[0].country,
                                     mode='iran-auto',fresh=h['active'] is not None)
        return result

    def open_target(self,key,cc):
        if key.startswith('plan-'):
            member=self.sources.get(key)
            if not member or member.country!=cc:raise OSError()
            return member.open()
        if key!='iran-auto':return self.catalog.open(key,cc)
        rt=self.runtime
        def verify():
            if (not rt or rt is not self.runtime or rt.dns or not rt.listener or
                rt.draining or rt.members[0].country!=cc or rt.status()['active'] is None):
                raise OSError()
        verify()
        return handshake(rt.listener.server_address[1],verify)

    def attach(self,wizard,data):
        pair=wizard.pair
        require(data.get('confirmed') is True and pair and pair.plan and pair.preview and
                wizard.deadline>time.monotonic() and wizard.confirmation and
                secrets.compare_digest(wizard.confirmation.encode(),str(data.get('confirmation','')).encode()),
                'ابتدا هویت طرح و اجازهٔ نگهداری نشست را تأیید کنید.')
        require(all(n['state']=='active' for n in pair.preview['nodes'].values()) and
                pair.licensed().get('management_allowed') is True,'طرح فعال و تأییدشده لازم است.')
        node=hubs.PlanHub(pair)
        key='plan-'+node.slug
        old=self.sources.get(key)
        if old is not None:
            link=old.client.get_transport()
            require((not link or not link.is_active()) and old.machine==node.machine and
                    old.host==node.host and old.port==node.port,
                    'طرح قبلی هنوز فعال است یا هویت میزبان تغییر کرده است.')
            for b in self.bindings.values():
                with b.admission:
                    require(not b.opened.get(key),'برای اتصال مجدد منتظر پایان نشست‌های این مسیر بمانید.')
        else:
            require(len(self.sources)<8,'ظرفیت مسیرهای ثبت‌شده تکمیل است.')
        country=pair.test_existing()['country']
        require(re.fullmatch('[A-Z]{2}',country) and country not in ('IR','XX','ZZ')
                and (not old or old.country==country) and node.country in ('XX',country) and node.probe(),'سلامت و کشور خروجی تأیید نشد.')
        node.country=country
        pair.clients.pop('edge')
        self.sources[key]=node
        if old:
            with contextlib.suppress(Exception):old.close()
        wizard.reset()
        return self.status()

    def detach(self,data):
        key=data.get('key')
        require(data.get('confirmed') is True and isinstance(key,str) and key in self.sources,
                'طرح در دسترس نیست.')
        for b in self.bindings.values():
            with b.admission:
                require(key not in b.keys and not b.opened.get(key),'ابتدا وابستگی ورودی را بردارید و منتظر پایان نشست‌های باز بمانید.')
        self.sources.pop(key).close()
        return self.status()

    def measure(self,key,country):
        start=time.monotonic()
        try:
            if key.startswith('plan-'):
                member=self.sources[key]
                if member.country!=country or not member.probe():return None
            else:
                with contextlib.closing(self.open_target(key,country)):pass
            return round((time.monotonic()-start)*1000,2)
        except Exception:return None

    def sample(self,pool):
        with self.sampling:entries=self.sample_set
        work={}
        for b,policy in entries:
            for k in policy.keys:
                item=(k,b.country)
                if item not in work:work[item]=pool.submit(self.measure,*item)
        values={k:v.result() for k,v in work.items()}
        for b,policy in entries:
            with b.admission:
                if b.draining or b.policy is not policy:continue
                for k in policy.keys:policy.observe(k,values[(k,b.country)])
                policy.choose()

    def loop(self):
        with ThreadPoolExecutor(max_workers=4,thread_name_prefix='pvn-health') as pool:
            while not self.stop_sampling.wait(5):
                with self.sampling:
                    if not self.sample_set:
                        self.poller=None
                        return
                self.sample(pool)

    def sync_sampling(self):
        with self.sampling:
            self.sample_set=tuple((b,b.policy) for b in self.bindings.values())
            if self.sample_set and not self.poller:
                self.poller=threading.Thread(target=self.loop,daemon=True)
                self.poller.start()

    def close(self):
        self.stop_sampling.set()
        if self.poller:self.poller.join(timeout=8)
        for m in self.sources.values():m.close()
        self.sources.clear()
        super().close()

    def status(self):
        result=super().status()
        # Cluster status must remain available if enrollment has expired.
        try:result['targets']=self.available()
        except Exception:result.update(targets={},catalogError=True)
        result['inputs']=[self.bindings[p].snapshot() for p in sorted(self.bindings)]
        result['inputApi']=1
        result['laneApi']=1
        return result

    def assign(self,data,remove=False):
        port=data.get('port')
        require(data.get('confirmed') is True and type(port) is int and 23000<=port<=23999,
                'یک پورت مستقل بین ۲۳۰۰۰ و ۲۳۹۹۹ انتخاب و تغییر را تأیید کنید.')
        entry=self.bindings.get(port)
        require(data.get('revision')==(entry.rev if entry else 'new'),
                'این ورودی تغییر کرده است. وضعیت را بازخوانی کنید.')
        if remove:
            require(entry is not None,'این ورودی متعلق به پنل نیست.')
            entry.remove()
            del self.bindings[port]
            self.sync_sampling()
            return self.status()
        keys=data.get('targets')
        require(isinstance(keys,list) and 1<=len(keys)<=8 and all(isinstance(k,str) for k in keys)
                and len(set(keys))==len(keys),'یک تا هشت تونل متفاوت انتخاب کنید.')
        allowed=self.available(True)
        require(all(k in allowed and allowed[k]['fresh'] and allowed[k]['port']!=port for k in keys),
                'تونل فعال و تأییدشده انتخاب کنید.')
        cc=allowed[keys[0]]['country']
        require(all(allowed[k]['country']==cc for k in keys) and (not entry or entry.country==cc),
                'کشور ورودی و همهٔ مسیرهای پشتیبان باید یکسان بماند.')
        options=lanes.validate(data.get('options',entry.policy.options if entry else {}))
        for key in keys:
            if key.startswith('plan-'):
                require(self.measure(key,cc) is not None,'سلامت طرح تأیید نشد. هیچ ورودی تغییر نکرد.')
        if entry:entry.change(keys,cc,options)
        else:
            require(len(self.bindings)<LIMIT,'سقف ورودی‌های این پنل پر است.')
            self.bindings[port]=Binding(self,port,keys,cc,options)
        self.sync_sampling()
        return self.status()

    def add(self,wizard,data):
        pair=wizard.pair
        if pair and getattr(pair,'plan',None):
            proof=pair.plan['checks']['edge']['machine']
            local=hashlib.sha256(Path('/etc/machine-id').read_bytes().strip()).hexdigest()
            require(proof!=local,'کنترل‌کننده باید روی میزبان مستقلی از اعضای ایران اجرا شود.')
        return super().add(wizard,data)

    def start(self,data):
        if data.get('mode')=='local':
            require(2<=len(self.waiting)<=4,'دو تا چهار سرور مستقل ایران لازم است.')
            require(data.get('port') not in self.bindings,'این پورت به یک ورودی مستقل اختصاص دارد.')
        return super().start(data)

    def expire(self):
        if self.waiting and time.monotonic()-min(m.registered for m in self.waiting)>1800:
            super().close()

    def handle(self,op,data,wizard):
        import engine
        try:
            if op=='ha-attach':return self.attach(wizard,data)
            if op=='ha-detach':return self.detach(data)
            if op in ('ha-bind','ha-unbind'):
                return self.assign(data,op=='ha-unbind')
            if op=='ha-reorder':
                requested=data.get('hosts')
                old=[m.host for m in self.waiting]
                require(not self.runtime and data.get('confirmed') is True and old==data.get('before')
                        and isinstance(requested,list) and all(isinstance(s,str) for s in requested)
                        and len(old)>=2 and sorted(old)==sorted(requested),'فهرست اعضا تغییر کرده است.')
                self.waiting[:]=[self.waiting[old.index(host)] for host in requested]
                return self.status()
            if op=='ha-stop':
                require(not any('iran-auto' in x.keys for x in self.bindings.values()),
                        'ابتدا وابستگی ورودی‌های مستقل به این کلاستر را بردارید.')
                require(data.get('confirmed') is True,'توقف را تأیید کنید.')
                if self.runtime:
                    require(self.runtime.drain_if_idle(),'ابتدا منتظر پایان نشست‌های باز بمانید.')
                super().close()
                return self.status()
            return super().handle(op,data,wizard)
        except Refused as exc:raise engine.SetupError(str(exc)) from None
        except engine.SetupError:raise
        except Exception:raise engine.SetupError('تغییر ورودی تأیید نشد. وضعیت و مجوز ثبت مسیرها را بررسی کنید.') from None
