"""Adapters for PVNT Easy. Local mode uses existing, already verified SSH sessions."""
import contextlib
import hashlib
import http.client
import ipaddress
import json
import re
import secrets
import socket
import ssl
import time

from ingress import Runtime, Refused, require, exact, Selector, probe


class PlanHub:
    """Keep only the authenticated Edge session. Never keep a login password."""
    def __init__(self,pair):
        check=pair.plan['checks']['edge']
        self.host=pair.targets['edge'][0]
        self.machine=check['machine']
        self.port=check['port']
        self.status_port=check['status']
        self.slug=pair.slug
        self.country=pair.policy['country']
        self.client=pair.clients['edge']
        self.paths=len(pair.gateways)
        self.registered=time.monotonic()

    def channel(self,port):
        transport=self.client.get_transport()
        if not transport or not transport.is_active():
            raise ConnectionError()
        c=transport.open_channel('direct-tcpip',('127.0.0.1',port),('127.0.0.1',0),timeout=3)
        c.settimeout(3)
        return c

    def open(self):
        c=self.channel(self.port)
        try:
            c.sendall(b'\x05\x01\x00')
            if exact(c,2)!=b'\x05\x00':
                raise OSError()
            return c
        except BaseException:
            c.close()
            raise

    def probe(self):
        with contextlib.closing(self.channel(self.status_port)) as channel:
            channel.sendall(b'GET /status HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n')
            # Paramiko channels implement makefile but are not sockets on Windows.
            with http.client.HTTPResponse(channel) as response:
                response.begin()
                if response.status!=200:
                    return False
                data=json.loads(response.read(262144))
        if not isinstance(data,list) or len(data)!=1:
            return False
        row=data[0]
        expected={'peer-'+self.slug} if self.paths==1 else {
            'peer-'+self.slug+'-'+str(i+1) for i in range(self.paths)}
        paths={p['id']:p for p in row['paths']}
        if set(paths)!=expected or row.get('active') not in paths:
            return False
        active=paths[row['active']]
        if active.get('state')!='healthy' or active.get('probe_samples',0)<3:
            return False
        with contextlib.closing(self.open()):
            return True

    def close(self):
        self.client.close()


class TLSHub:
    """Public DNS mode verifies a dedicated application health response, never a bare port."""
    def __init__(self,host,domain):
        addr=ipaddress.IPv4Address(host)
        require(addr.is_global and not addr.is_multicast and not addr.is_reserved,
                'حالت DNS به آدرس عمومی IPv4 هر ورودی نیاز دارد.')
        self.host,self.domain=str(addr),domain
        self.ctx=ssl.create_default_context()

    def probe(self):
        with socket.create_connection((self.host,443),timeout=3) as raw:
            with self.ctx.wrap_socket(raw,server_hostname=self.domain) as conn:
                conn.sendall(('GET /pvnt-health HTTP/1.1\r\nHost: '+self.domain+
                              '\r\nConnection: close\r\nCache-Control: no-cache\r\n\r\n').encode('ascii'))
                with http.client.HTTPResponse(conn) as resp:
                    resp.begin()
                    return resp.status==200 and resp.read(32).strip()==b'pvnt-ok'

    def close(self):
        pass


def valid_domain(value):
    name=value.lower().strip().rstrip('.')
    labels=name.split('.')
    require(3<=len(labels) and len(name)<=253 and labels[0].startswith('pvnt-ha-')
            and all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',k) for k in labels),
            'یک زیردامنهٔ اختصاصی با پیشوند pvnt-ha- وارد کنید.')
    return name


class CloudDNS:
    """Only records created by this installation are eligible for updates."""
    def __init__(self,domain,zone,token,hosts,vault=None):
        self.domain=valid_domain(domain)
        require(re.fullmatch('[a-fA-F0-9]{32}',zone) and
                isinstance(token,str) and re.fullmatch(r'[-_a-zA-Z0-9.]{16,256}',token),
                'شناسهٔ ناحیه یا توکن Cloudflare معتبر نیست.')
        self.path='/client/v4/zones/'+zone.lower()+'/dns_records'
        self.token=token
        self.hosts=frozenset(hosts)
        self.current=None
        if vault is None:
            import engine
            vault=engine.Vault()
        self.vault=vault
        self.id='ha-'+hashlib.sha256((self.path+'/'+self.domain).encode()).hexdigest()[:32]
        self.saved=self.vault.load(self.id)
        self.created=False
        self.ctx=ssl.create_default_context()

    def api(self,method,suffix='',data=None):
        c=http.client.HTTPSConnection('api.cloudflare.com',timeout=6,context=self.ctx)
        try:
            c.request(method,self.path+suffix,body=json.dumps(data).encode() if data else None,
                      headers={'Authorization':'Bearer '+self.token,'Content-Type':'application/json'})
            response=c.getresponse()
            require(200<=response.status<300,'درخواست Cloudflare پذیرفته نشد. دسترسی DNS همین ناحیه را بررسی کنید.')
            result=json.loads(response.read(262144))
            require(result.get('success') is True,'پاسخ DNS معتبر نیست.')
            if method=='GET':
                require(result.get('result_info',{}).get('total_count')==len(result['result']),
                        'فهرست رکوردها کامل نیست. تغییری اعمال نشد.')
            return result['result']
        finally:
            c.close()

    def lookup(self):
        rows=self.api('GET','?name='+self.domain+'&per_page=5')
        require(isinstance(rows,list) and len(rows)<=1,'این نام رکورد دیگری دارد. عملیات متوقف شد.')
        if not rows:
            require(not self.saved,'رکورد اختصاصی قبلی پیدا نشد. بازسازی خودکار انجام نمی‌شود.')
            return None
        row=rows[0]
        require(self.saved and row.get('id')==self.saved['record'] and row.get('comment')==self.saved['tag']
                and row.get('name')==self.domain and row.get('type')=='A'
                and row.get('proxied') is False and row.get('content') in self.hosts
                and row.get('ttl')==60,'رکورد از قبل وجود دارد یا مالکیت آن تأیید نشد. از نام اختصاصی تازه استفاده کنید.')
        return row

    def point(self,target):
        require(target in self.hosts,'مقصد DNS متعلق به کلاستر نیست.')
        row=self.lookup()
        if row is None:
            tag='pvnt-easy-ha-'+secrets.token_hex(16)
            created=self.api('POST',data=dict(name=self.domain,type='A',ttl=60,proxied=False,
                                             comment=tag,content=target))
            record=created.get('id','')
            require(re.fullmatch(r'[a-fA-F0-9]{32}',record) and created.get('comment')==tag,
                    'ساخت رکورد تأیید نشد. پیش از تلاش بعدی رکورد را در Cloudflare بررسی کنید.')
            self.saved=dict(tag=tag,record=record)
            self.vault.save(self.id,self.saved)
            self.created=True
        elif row['content']!=target:
            require(self.current is None or self.current==row['content'],
                    'رکورد بیرون از پنل تغییر کرده است. وضعیت را بررسی کنید.')
            self.api('PATCH','/'+self.saved['record'],{'content':target})
        require(self.lookup()['content']==target,'مقصد ثبت‌شده تأیید نشد.')
        self.current=target

    def close(self):
        self.token=''


def trial(members):
    # The secondary selector and its observations have no effect on a live runtime.
    require(2<=len(members)<=4,'ابتدا دست‌کم دو ورودی را اضافه کنید.')
    shadow=Selector([m.host for m in members])
    for _ in range(2):
        shadow.observe([probe(m) for m in members])
    require(all(r['healthy'] for r in shadow.status()['members']),'همهٔ مسیرها باید سالم باشند.')
    before=shadow.active
    for _ in range(2):
        shadow.observe([None]+[probe(m) for m in members[1:]])
    require(before==0 and shadow.active==1,'انتخاب پشتیبان در آزمون تأیید نشد.')
    # The probe performs the upstream SOCKS handshake; no production stream is replayed.
    with contextlib.closing(members[shadow.active].open()):
        pass
    return dict(primary=before,backup=shadow.active,verified=True)


class Manager:
    def __init__(self):
        self.waiting=[]
        self.runtime=None

    def status(self):
        if self.runtime:
            result=self.runtime.status()
            if self.runtime.dns is None:
                for row,member in zip(result['members'],self.runtime.members):
                    link=member.client.get_transport()
                    if not link or not link.is_active():
                        row['rejoin']=member.slug
            return result
        return dict(running=False,waiting=[dict(host=m.host,country=m.country) for m in self.waiting])

    def add(self,wizard,data):
        require((not self.runtime and len(self.waiting)<4) or (self.runtime and self.runtime.dns is None),
                'ابتدا کلاستر فعلی را بررسی کنید.')
        p=wizard.pair
        require(p and p.plan and p.preview and wizard.deadline>time.monotonic() and
                wizard.confirmation and secrets.compare_digest(wizard.confirmation.encode(),
                str(data.get('confirmation','')).encode()) and data.get('confirmed') is True,
                'ابتدا هویت و وضعیت طرح را دوباره بررسی کنید.')
        require(all(n['state']=='active' for n in p.preview['nodes'].values()),
                'ابتدا نصب طرح مستقل را کامل کنید.')
        require(p.licensed().get('management_allowed') is True,'مجوز مدیریت ورودی معتبر نیست.')
        m=PlanHub(p)
        require(all(m.machine!=old.machine and m.host!=old.host for old in self.waiting),
                'دو ورودی باید روی دستگاه‌های مستقل باشند.')
        replace=None
        if self.runtime:
            replace=next((i for i,old in enumerate(self.runtime.members) if old.slug==m.slug and
                          old.machine==m.machine and old.host==m.host),None)
            require(replace is not None,'این ورودی عضو کلاستر در حال اجرا نیست.')
            old=self.runtime.members[replace]
            link=old.client.get_transport()
            require((not link or not link.is_active()) and self.runtime.status()['members'][replace]['open']==0,
                    'نشست قبلی هنوز در حال استفاده است. هیچ اتصالی بسته نشد.')
        result=p.test_existing()
        actual=result['country']
        require(re.fullmatch('[A-Z]{2}',actual) and actual not in ('IR','XX','ZZ')
                and all(old.country==actual for old in (self.runtime.members if self.runtime else self.waiting)),
                'کشور خروجی با اعضای دیگر یکسان نیست.')
        m.country=actual
        require(m.probe(),'سلامت مسیر یا دسترسی محلی SSH به درگاه طرح تأیید نشد.')
        p.clients.pop('edge')
        wizard.reset()
        if replace is not None:
            with self.runtime.selector.lock:
                self.runtime.members[replace]=m
                self.runtime.selector.dial_failed(replace)
            old.close()
        else:
            self.waiting.append(m)
        return self.status()

    def start(self,data):
        require(self.runtime is None and data.get('confirmed') is True,'شروع کلاستر را تأیید کنید.')
        mode=data.get('mode')
        require(mode in ('local','dns'),'نوع کلاستر معتبر نیست.')
        port=data.get('port',0)
        require(type(port) is int and (port==0 or 1024<=port<=65535),'پورت محلی معتبر نیست.')
        dns=None
        if mode=='dns':
            require(not self.waiting,'ابتدا ورودی‌های محلی در انتظار را آزاد کنید.')
            hosts=data.get('hosts',[])
            require(isinstance(hosts,list) and 2<=len(hosts)<=4 and len(set(hosts))==len(hosts),
                    'دو تا چهار ورودی جدا لازم است.')
            domain=valid_domain(data['domain'])
            members=[TLSHub(h,domain) for h in hosts]
            dns=CloudDNS(domain,data['zone'],data.pop('token'),hosts)
        else:
            members=self.waiting
            require([m.host for m in members]==data.get('hosts'),'ترتیب ورودی‌ها تغییر کرده است.')
        runner=Runtime(members,dns=dns)
        try:
            runner.start(port)
        except Exception:
            runner.close()
            self.waiting=[]
            raise
        self.runtime=runner
        self.waiting=[]
        return self.status()

    def handle(self,op,data,wizard):
        import engine
        try:
            if op=='ha-status':
                return self.status()
            if op=='ha-add':
                return self.add(wizard,data)
            if op=='ha-trial':
                require(not self.runtime and data.get('confirmed') is True and
                        [m.host for m in self.waiting]==data.get('hosts'),
                        'این آزمون فقط برای مجموعهٔ آماده و پیش از شروع است.')
                return trial(self.waiting)
            if op=='ha-start':
                return self.start(data)
            if op=='ha-stop':
                require(data.get('confirmed') is True,'توقف را تأیید کنید.')
                if self.runtime:
                    require(self.runtime.drain_if_idle(),
                            'هنوز اتصال باز دارید. پس از بسته شدن نشست‌ها دوباره تلاش کنید.')
                self.close()
                return self.status()
            if op=='ha-remove' and not self.runtime:
                idx=data['index']
                require(type(idx) is int and 0<=idx<len(self.waiting),'عضو انتخابی پیدا نشد.')
                self.waiting.pop(idx).close()
                return self.status()
            raise Refused('عملیات ورودی معتبر نیست.')
        except Refused as e:
            raise engine.SetupError(str(e)) from None
        except engine.SetupError:
            raise
        except Exception:
            raise engine.SetupError('تأیید کلاستر کامل نشد. نشست‌ها، پاسخ سلامت و در حالت DNS رکورد اختصاصی را بررسی کنید.') from None

    def expire(self):
        if self.waiting and time.monotonic()-self.waiting[0].registered>1800:
            self.close()

    def close(self):
        if self.runtime:
            self.runtime.close()
            self.runtime=None
        for member in self.waiting:
            member.close()
        self.waiting=[]
