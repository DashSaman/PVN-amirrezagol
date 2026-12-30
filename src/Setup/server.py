import hmac
import gzip
import hashlib
from functools import lru_cache
import json
import logging
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import engine
import bindings, edition, operations, second_factor, continuity

LOCK = threading.Lock()
FAILURES = []
logging.getLogger('paramiko').disabled = True
logging.getLogger('paramiko.transport').disabled = True


def saved_plans():
    # Keep certificate material, license data, proof and SSH identity off the wire.
    vault = engine.Vault()
    plans = []
    for path in sorted(vault.path.glob('??????????.sealed'),key=lambda p:p.stat().st_mtime,reverse=True):
        if not all(c in '0123456789abcdef' for c in path.stem) or path.is_symlink():
            continue
        try:
            plan = vault.load(path.stem)
            if plan and 'topology' in plan:
                plans.append(dict(id=path.stem, topology=plan['topology'],
                                  port=plan['checks']['edge']['port']))
        except (OSError,ValueError,KeyError,engine.SetupError):
            continue
    return plans


def site_title(side):
    if side=='edge':
        return 'سرور ایران'
    return 'خروجی ' + (side.removeprefix('gateway') or '1').translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))


class Wizard:
    def __init__(self):
        self.hubs = bindings.Manager()
        self.pending = None
        self.pair = None
        self.deadline = 0
        self.confirmation = ''
        self.step = ''

    def reset(self):
        self.confirmation = ''
        self.pending = None
        if self.pair is not None:
            self.pair.close()
            self.pair = None

    def identify(self, body):
        import paramiko
        self.reset()
        count = body.get('count', 1)
        if type(count) is not int or not 1<=count<=4:
            raise engine.SetupError('تعداد خروجی‌ها باید بین یک تا چهار باشد.')
        names = ['edge','gateway'] + ['gateway'+str(i) for i in range(2,count+1)]
        targets = {s:engine.site(body[s]) for s in names}
        if len({v[0] for v in targets.values()}) != len(names):
            raise engine.SetupError('برای هر سرور یک آدرس مستقل وارد کنید.')
        policy = dict(mode='best-path',country='XX',weights=[1])
        if count>1:
            mode = body.get('mode')
            country = body.get('country','')
            weights = body.get('weights')
            if mode not in ('active-standby','best-path','active-active') or not (
                    isinstance(country,str) and len(country)==2 and country.isascii()
                    and country.isalpha() and country.isupper() and country not in ('XX','IR','ZZ')):
                raise engine.SetupError('کشور مقصد و روش کلاستر را بررسی کنید.')
            if not isinstance(weights,list) or len(weights)!=count or not all(
                    type(x) is int and 1<=x<=100 for x in weights):
                raise engine.SetupError('وزن هر سرور باید بین ۱ تا ۱۰۰ باشد.')
            policy = dict(mode=mode,country=country,weights=weights)
        bounds = {s:engine.resource_bounds(body[s].get('bounds', {})) for s in targets}
        keys = {}
        for side, target in targets.items():
            try:
                keys[side] = engine.identify(target)
            except (OSError, EOFError, paramiko.SSHException):
                raise engine.SetupError('کلید '+site_title(side)+' دریافت نشد. آدرس و پورت SSH را بررسی کنید. رمزی ارسال نشد.') from None
        if len({engine.legacy.fingerprint(k) for k in keys.values()})!=len(keys):
            raise engine.SetupError('کلید SSH روی دو سرور تکراری است. هویت‌ها را بررسی کنید.')
        ticket = secrets.token_urlsafe(24)
        self.pending = (ticket, targets, keys, bounds, time.monotonic()+300, policy)
        return dict(ticket=ticket, algorithms={s:keys[s].get_name() for s in keys}, fingerprints={s:engine.legacy.fingerprint(keys[s]) for s in keys})

    def preflight(self, body):
        import paramiko
        pending, self.pending = self.pending, None
        if not pending or pending[0] != body.get('ticket') or pending[4] < time.monotonic():
            raise engine.SetupError('هویت SSH را دوباره بررسی کنید.')
        _, targets, keys, bounds, _, policy = pending
        for side in targets:
            confirmed = body[side]['fingerprint'].strip()
            password = body[side]['password']
            if not hmac.compare_digest(confirmed, engine.legacy.fingerprint(keys[side])):
                raise engine.SetupError('اثر انگشت تأییدشدهٔ میزبان مطابقت ندارد. رمز ارسال نشد.')
            if not isinstance(password, str) or not 1<=len(password)<=512:
                raise engine.SetupError('رمز ورود را وارد کنید.')
        clients = {}
        try:
            for side,(host,user,port) in targets.items():
                password = body[side].pop('password')
                try:
                    clients[side] = engine.legacy.gateway(host, port, user, password, keys[side])
                except paramiko.AuthenticationException:
                    raise engine.SetupError('ورود به '+site_title(side)+' پذیرفته نشد. نام کاربری و روش ورود را در کنسول معتبر بررسی کنید.') from None
                except paramiko.BadHostKeyException:
                    raise engine.SetupError('کلید '+site_title(side)+' تغییر کرده است. تا تأیید مدیر میزبان ادامه ندهید.') from None
                except (OSError, EOFError, paramiko.SSHException):
                    raise engine.SetupError('اتصال به '+site_title(side)+' برقرار نشد. وضعیت شبکه و SSH را بررسی کنید.') from None
                finally:
                    del password
                clients[side].get_transport().set_keepalive(20)
            self.pair = engine.Pair(targets, keys, clients, engine.Vault(), bounds=bounds)
            self.pair.set_policy(policy)
            result = self.pair.preflight()
            self.deadline = time.monotonic()+900
            self.confirmation = secrets.token_urlsafe(24)
            result['confirmation'] = self.confirmation
            return result
        except BaseException:
            for client in clients.values():
                client.close()
            self.pair = None
            raise

    def apply(self, body):
        if not self.pair or self.deadline < time.monotonic() or body.get('confirmed') is not True:
            self.reset()
            raise engine.SetupError('برای ادامه پیش‌بررسی و تأیید اثر نصب لازم است.')
        try:
            return self.pair.apply(report=self.report)
        finally:
            # Discard SSH sessions immediately. A later recovery repins both
            # hosts, then reuses the encrypted plan even after process exit.
            self.reset()

    def report(self, step):
        self.step = step

    def snapshot(self):
        if not self.pair or self.deadline < time.monotonic():
            self.reset()
            raise engine.SetupError('زمان پایش تمام شد. برای ادامه دوباره به سرورها وصل شوید.')
        return self.pair.snapshot()

    def test_existing(self):
        try:
            if not self.pair or self.deadline < time.monotonic():
                raise engine.SetupError('زمان بررسی تمام شد. دوباره به سرورها وصل شوید.')
            return self.pair.test_existing()
        finally:
            self.reset()

    def expire(self):
        self.hubs.expire()
        if self.pair is not None and time.monotonic() >= self.deadline:
            self.reset()


"""Inserted into the isolated Linux build after the shared setup wizard."""
from http.cookies import SimpleCookie
import linux_support as linux
PORT=32128
LOCAL=f'127.0.0.1:{PORT}'
PUBLIC=''
def public_host():
    path=linux.ROOT/'public.host'
    if path.exists():
        host=path.read_text(encoding='ascii').strip()
        if not linux.re.fullmatch(r'(?=.{1,253}:32443$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}:32443',host):
            raise ValueError('bad public host')
        return host
    return ''
PUBLIC=public_host()
EXPIRES=0
ABSOLUTE=0
SESSION=''
CSRF=''
BOUND=''
def revoke():
    global SESSION,CSRF,EXPIRES,ABSOLUTE,BOUND
    SESSION=CSRF=BOUND=''
    ABSOLUTE=EXPIRES=0

def accepts_gzip(header):
    wildcard=False
    for part in header.lower().split(','):
        coding,*params=part.strip().split(';')
        allowed=True
        for param in params:
            key,sep,q=param.strip().partition('=')
            if key.strip()=='q':
                try:allowed=bool(sep) and 0<float(q)<=1
                except ValueError:allowed=False
        if coding.strip()=='gzip':return allowed
        if coding.strip()=='*':wildcard=allowed
    return wildcard

@lru_cache(maxsize=14)
def static_asset(name,compressed):
    # Only the seven fixed, read-only files in do_GET reach this cache.
    data=(engine.ROOT/name).read_bytes()
    if compressed:data=gzip.compress(data,compresslevel=5,mtime=0)
    return data,'"'+hashlib.sha256(data).hexdigest()+'"'

class Handler(BaseHTTPRequestHandler):
    server_version='PVNT'
    sys_version=''
    def log_message(self,*_): pass
    def reply(self,status,data,mime='application/json',cookie=None,*,etag=None,compressed=False):
        if not isinstance(data,bytes):
            data=json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
        if getattr(self,'audit_op',None):
            try: operations.record(self.audit_op,status)
            except OSError: pass
            self.audit_op=None
        self.send_response(status)
        if etag:
            self.send_header('ETag',etag)
            self.send_header('Vary','Accept-Encoding')
        if compressed:self.send_header('Content-Encoding','gzip')
        if status!=304:self.send_header('Content-Length',str(len(data)))
        for key,value in {
            'Content-Type':mime if mime.startswith(('font/','image/')) else mime+'; charset=utf-8',
            'Cache-Control':'private, no-cache' if etag else 'no-store','X-Content-Type-Options':'nosniff',
            'Referrer-Policy':'no-referrer','X-Frame-Options':'DENY','Cross-Origin-Resource-Policy':'same-origin',
            'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self'; connect-src 'self'; form-action 'none'; frame-ancestors 'none'; base-uri 'none'"
        }.items():
            self.send_header(key,value)
        if cookie is not None and self.is_public():
            self.send_header('Set-Cookie','__Host-pvnt='+cookie+'; Path=/; Secure; HttpOnly; SameSite=Strict'+('' if cookie else '; Max-Age=0'))
        self.end_headers()
        self.wfile.write(data)
    def is_public(self):
        return bool(PUBLIC and self.headers.get('Host')==PUBLIC)
    def valid(self):
        return (self.client_address[0]=='127.0.0.1' and len(self.headers.get_all('Host',[]))==1 and
                (self.headers['Host']==LOCAL or self.is_public()))
    def auth(self):
        global EXPIRES
        now=time.monotonic()
        if not SESSION or now>=EXPIRES or now>=ABSOLUTE or BOUND!=self.headers['Host']: return False
        header=self.headers.get('X-Session','')
        if self.is_public():
            cookie=SimpleCookie(self.headers.get('Cookie','')).get('__Host-pvnt')
            if not cookie or not hmac.compare_digest(header.encode(),CSRF.encode()): return False
            header=cookie.value
        if not hmac.compare_digest(header.encode(),SESSION.encode()): return False
        EXPIRES=min(ABSOLUTE,now+900)
        return True
    def login(self,data):
        global SESSION,CSRF,EXPIRES,ABSOLUTE,BOUND
        now=time.monotonic()
        FAILURES[:]=[v for v in FAILURES if now-v<60]
        if len(FAILURES)>=6: return self.reply(429,{'error':'برای ورود یک دقیقه صبر کنید.'})
        if not linux.check_login(data.get('username'),data.get('password')) or not second_factor.accepted(
                data.get('otp'),linux.seal(),linux.os.environ['STATE_DIRECTORY']):
            FAILURES.append(now)
            return self.reply(403,{'error':'نام کاربری، رمز یا کد دومرحله‌ای معتبر نیست.'})
        self.server.wizard.reset()
        revoke()
        SESSION=secrets.token_urlsafe(32)
        CSRF=secrets.token_urlsafe(32)
        BOUND=self.headers['Host']
        EXPIRES=now+900
        ABSOLUTE=now+8*3600
        return self.reply(200,{'session':CSRF if self.is_public() else SESSION},cookie=SESSION)
    def do_GET(self):
        if not self.valid(): return self.reply(403,{})
        files={'/':'index.html','/app.css':'app.css','/vazirmatn.woff2':'vazirmatn.woff2',
               '/app.js':'app.js','/dashboard.js':'dashboard.js','/ingress.js':'ingress.js','/console.js':'console.js'}
        name=files.get(self.path)
        if not name: return self.reply(404,{})
        mime={'html':'text/html','js':'application/javascript','css':'text/css','woff2':'font/woff2'}[name.split('.')[-1]]
        compressed=not name.endswith('.woff2') and accepts_gzip(','.join(self.headers.get_all('Accept-Encoding',[])))
        data,tag=static_asset(name,compressed)
        if name=='index.html':tag=None
        if tag and tag in (t.strip().removeprefix('W/') for t in self.headers.get('If-None-Match','').split(',')):
            return self.reply(304,b'',mime,etag=tag,compressed=compressed)
        self.reply(200,data,mime,etag=tag,compressed=compressed)
    def do_POST(self):
        origin=('https://' if self.is_public() else 'http://')+self.headers.get('Host','')
        if (not self.valid() or self.headers.get_all('Origin')!=[origin] or self.path!='/action' or
            self.headers.get_all('Content-Type')!=['application/json'] or self.headers.get_all('Transfer-Encoding') or
            len(self.headers.get_all('Content-Length',[]))!=1):
            return self.reply(403,{})
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<=8192: return self.reply(413,{})
            data=json.loads(self.rfile.read(n))
            op=data['op']
            if not isinstance(op,str): return self.reply(400,{})
            if op=='progress' and self.auth():
                return self.reply(200,{'step':self.server.wizard.step})
            if not LOCK.acquire(False):
                return self.reply(409,{'error':'عملیات دیگری در حال اجرا است.'})
            try:
                wizard=self.server.wizard
                if op=='login':
                    self.audit_op=op
                    return self.login(data)
                if not self.auth():
                    return self.reply(401,{'error':'برای ادامه دوباره وارد پنل شوید.'})
                self.audit_op=op
                if op=='operations':
                    return self.reply(200,operations.snapshot())
                if not edition.permit(op):
                    return self.reply(403,{'error':'این امکان در طرح فعلی فعال نیست.'})
                if op=='continuity':
                    if data.get('confirmed') is not True:
                        return self.reply(400,{'error':'اجرای آزمایش را تأیید کنید.'})
                    result=continuity.run()
                    if result is None:
                        return self.reply(429,{'error':'با فاصلهٔ ۱۰ ثانیه آزمایش کنید.'})
                    return self.reply(200,result)
                if op=='logout':
                    revoke()
                    wizard.reset()
                    return self.reply(200,{},cookie='')
                if op=='legacy': return self.reply(200,{'items':linux.legacy()})

                if op.startswith('ha-'):
                    return self.reply(200,wizard.hubs.handle(op,data,wizard))
                if op=='plans':
                    return self.reply(200,{'plans':saved_plans()})
                if op=='identify':
                    return self.reply(200,wizard.identify(data))
                if op=='preflight':
                    return self.reply(200,wizard.preflight(data))
                if op in ('apply','test','snapshot'):
                    if not wizard.confirmation or not hmac.compare_digest(
                            str(data.get('confirmation','')).encode(), wizard.confirmation.encode()):
                        return self.reply(409,{'error':'طرح عوض شده است. دوباره مشخصات را بررسی کنید.'})
                    if op=='snapshot':
                        return self.reply(200,wizard.snapshot())
                    wizard.step = 'test' if op=='test' else 'verify'
                    try:
                        result = wizard.test_existing() if op=='test' else wizard.apply(data)
                    finally:
                        wizard.step = ''
                    return self.reply(200,result)
                if op=='reset':
                    wizard.reset()
                    return self.reply(200,{})
                return self.reply(400,{})
            finally:
                LOCK.release()
        except engine.SetupError as exc:
            return self.reply(400,{'error':str(exc)})
        except Exception:
            # Remote exceptions can contain addresses or authentication data.
            return self.reply(400,{'error':'عملیات کامل نشد. برای بررسی یا بازیابی، طرح را با همان میزبان‌ها باز کنید.'})


class Local(ThreadingHTTPServer):
    allow_reuse_address=False
    daemon_threads=True
    def get_request(self):
        conn,addr=super().get_request()
        conn.settimeout(15)
        return conn,addr

    def handle_error(self,*_):
        pass


