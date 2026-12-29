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

import hubs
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
            keys,cc=owner.keys,owner.country
        for key in keys:
            try:remote=owner.manager.open_target(key,cc)
            except Exception:continue
            # Never replay a CONNECT request, application bytes or a previous stream.
            with contextlib.closing(remote):
                with owner.admission:
                    owner.opened[key]=owner.opened.get(key,0)+1
                try:
                    remote.settimeout(None)
                    local.settimeout(None)
                    remote.sendall(head)
                    ingress.relay(local,remote)
                finally:
                    with owner.admission:
                        owner.opened[key]-=1
                        if not owner.opened[key]:del owner.opened[key]
                return
        local.sendall(b'\x05\x03\x00\x01'+bytes(6))

class Binding:
    def __init__(self,manager,port,keys,country):
        self.manager=manager
        self.draining=False
        self.limit=manager.limit
        self.handling=0
        self.opened={}
        self.admission=threading.Lock()
        self.port=port
        self.change(keys,country)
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

    def change(self,keys,country):
        with self.admission:
            self.keys=tuple(keys)
            self.country=country
            self.rev=secrets.token_hex(12)

    def snapshot(self):
        with self.admission:
            return dict(port=self.port,targets=list(self.keys),country=self.country,revision=self.rev,
                        streams=dict(self.opened),open=self.handling)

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
        self.limit=threading.BoundedSemaphore(20)

    def available(self,force=False):
        result={}
        for key,row in self.catalog.read(force).items():
            result[key]={k:row[k] for k in ('port','country','mode','fresh')}
        runtime=self.runtime
        if runtime and runtime.dns is None and runtime.listener:
            h=runtime.status()
            result['iran-auto']=dict(port=h['port'],country=runtime.members[0].country,
                                     mode='iran-auto',fresh=h['active'] is not None)
        return result

    def open_target(self,key,cc):
        if key!='iran-auto':return self.catalog.open(key,cc)
        rt=self.runtime
        def verify():
            if (not rt or rt is not self.runtime or rt.dns or not rt.listener or
                rt.draining or rt.members[0].country!=cc or rt.status()['active'] is None):
                raise OSError()
        verify()
        return handshake(rt.listener.server_address[1],verify)

    def status(self):
        result=super().status()
        # Cluster status must remain available if enrollment has expired.
        try:result['targets']=self.available()
        except Exception:result.update(targets={},catalogError=True)
        result['inputs']=[self.bindings[p].snapshot() for p in sorted(self.bindings)]
        result['inputApi']=1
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
            return self.status()
        keys=data.get('targets')
        require(isinstance(keys,list) and 1<=len(keys)<=4 and all(isinstance(k,str) for k in keys)
                and len(set(keys))==len(keys),'یک تا چهار تونل متفاوت انتخاب کنید.')
        allowed=self.available(True)
        require(all(k in allowed and allowed[k]['fresh'] and allowed[k]['port']!=port for k in keys),
                'تونل فعال و تأییدشده انتخاب کنید.')
        cc=allowed[keys[0]]['country']
        require(all(allowed[k]['country']==cc for k in keys) and (not entry or entry.country==cc),
                'کشور ورودی و همهٔ مسیرهای پشتیبان باید یکسان بماند.')
        if entry:entry.change(keys,cc)
        else:
            require(len(self.bindings)<LIMIT,'سقف ورودی‌های این پنل پر است.')
            self.bindings[port]=Binding(self,port,keys,cc)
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
            return super().handle(op,data,wizard)
        except Refused as exc:raise engine.SetupError(str(exc)) from None
        except engine.SetupError:raise
        except Exception:raise engine.SetupError('تغییر ورودی تأیید نشد. وضعیت و مجوز ثبت مسیرها را بررسی کنید.') from None
