"""Install one private, resource-limited panel. No remote login or production service edits."""
import fcntl
import getpass
import hashlib
import hmac
import http.client
import json
import os
from pathlib import Path
import platform
import secrets
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time
import urllib.request
from zipfile import ZipFile

ROOT = Path('/opt/pvnetwork-panel')
MENU = Path('/usr/local/bin/pvnetwork')
UNIT = Path('/etc/systemd/system/pvnetwork-panel.service')
STATE = 'pvnetwork-panel'
CORE = 'pvnt-linux-amd64'
PORT = 32128
RELEASE = 'https://github.com/DashSaman/PVN-amirrezagol/releases/download/v1.0.0-rc.16/'
WHEELS = (
    ('https://files.pythonhosted.org/packages/a9/90/a744336f5af32c433bd09af7854599682a383b37cfd78f7de263de6ad6cb/paramiko-4.0.0-py3-none-any.whl',
     '0e20e00ac666503bf0b4eda3b6d833465a2b7aff2e2b3d79a8bba5ef144ee3b9'),
    ('https://files.pythonhosted.org/packages/c9/a8/b917096b1accc9acd878819a49d3d84875731a41eb665f6ebc826b1af99e/pynacl-1.6.2-cp38-abi3-manylinux_2_34_x86_64.whl',
     'c8a231e36ec2cab018c4ad4358c386e36eede0319a0c41fed24f840b1dac59f6'))
CORE_HASH = '0f8ecd8b2dd86856bfc4969ca24558c32bf799e908e6f048f70170d54ae809ea'

def require(test, message):
    if not test:
        raise RuntimeError(message)

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(131072), b''):
            h.update(chunk)
    return h.hexdigest()

def download(url, path, sha, limit):
    with urllib.request.urlopen(url,timeout=30) as src, path.open('xb') as f:
        require(src.status == 200 and src.url.startswith('https://'), 'دریافت نامعتبر')
        for chunk in iter(lambda: src.read(131072), b''):
            require(f.tell()+len(chunk) <= limit, 'اندازهٔ غیرمجاز')
            f.write(chunk)
    require(digest(path) == sha, 'محتوای دریافتی با هش مرجع مطابقت ندارد.')

def unpack(src, target, wheel=False):
    with ZipFile(src) as z:
        require(sum(x.file_size for x in z.infolist()) < 16*1024**2,'بستهٔ بیش از اندازه بزرگ')
        for info in z.infolist():
            name=Path(info.filename)
            require(not name.is_absolute() and '..' not in name.parts
                    and not stat.S_ISLNK(info.external_attr >> 16), 'مسیر نامعتبر')
            if info.is_dir():
                continue
            if wheel and not (name.suffix in ('.py','.so') or 'license' in str(name).lower() or name.name=='METADATA'):
                continue
            if not wheel and name.name=='__main__.py':
                continue
            dest=target/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            with z.open(info) as r, dest.open('xb') as w:
                shutil.copyfileobj(r,w)

def system(*args,check=True):
    return subprocess.run(['/usr/bin/systemctl',*args],check=check,
                          stdout=subprocess.PIPE,encoding='utf8',timeout=40).stdout.strip()

def ready():
    c=http.client.HTTPConnection('127.0.0.1',PORT,timeout=2)
    try:
        c.request('GET','/')
        r=c.getresponse()
        return r.status==200 and b'id="signinTitle"' in r.read(65536)
    except (OSError,http.client.HTTPException):
        return False
    finally:
        c.close()

def validate_install(bundle):
    signature=ROOT/'installed.json'
    require(not ROOT.is_symlink() and signature.is_file() and not signature.is_symlink()
            and signature.stat().st_uid==0 and not (signature.stat().st_mode & 0o077), 'مسیر نصب از قبل استفاده شده است.')
    report=json.loads(signature.read_bytes())
    require(report['bundle']==digest(bundle), 'نسخهٔ دیگری نصب است. به‌روزرسانی خودکار انجام نشد.')
    for f,sha in report['files'].items():
        p=ROOT/f
        require(not p.is_symlink() and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode & 0o022 and digest(p)==sha,
                'فایل نصب تغییر کرده است. چیزی بازنویسی نشد.')
    require(MENU.is_symlink() and MENU.readlink()==ROOT/'pvnetwork' and UNIT.is_symlink()
            and UNIT.readlink()==ROOT/UNIT.name and system('is-active',UNIT.name,check=False)=='active'
            and ready(),'نصب قبلی سالم نیست. برای حفظ ارتباط‌ها بازنویسی یا بازنشانی انجام نشد.')
    print('پنل از قبل فعال است. رمز و اتصال‌ها حفظ شدند.')

def create_vault(path):
    from nacl import pwhash
    with open('/dev/tty','r') as tty:
        require(tty.isatty(),'نشست تعاملی SSH لازم است.')
    print('  نام مدیر    admin     •    برای پنل یک رمز ۱۲ تا ۱۲۸ کاراکتری انتخاب کنید.',flush=True)
    pw=getpass.getpass('  رمز جدید پنل › ')
    require(12<=len(pw)<=128 and not pw.isspace(), 'طول رمز معتبر نیست.')
    require(hmac.compare_digest(pw.encode(),getpass.getpass('  تکرار رمز › ').encode()),'تکرار رمز مطابقت ندارد.')
    verifier=pwhash.argon2id.str(pw.encode(),opslimit=pwhash.argon2id.OPSLIMIT_INTERACTIVE,
                                  memlimit=pwhash.argon2id.MEMLIMIT_INTERACTIVE)
    with path.open('x') as out:
        json.dump(dict(user='admin',seal=secrets.token_hex(32),verifier=verifier.decode()),out)

def activate(stage):
    owned=[]
    enabled=False
    try:
        require(not os.path.lexists(ROOT),'مسیر اشغال است.')
        stage.rename(ROOT)
        ROOT.chmod(0o755)
        for link in (UNIT,MENU):
            link.symlink_to(ROOT/link.name)
            owned.append(link)
        system('daemon-reload')
        require(Path(system('show',UNIT.name,'-p','FragmentPath','--value')).resolve()==ROOT/UNIT.name
                and not system('show',UNIT.name,'-p','DropInPaths','--value'),'تعریف سرویس متفاوت است.')
        system('start',UNIT.name)
        for _ in range(75):
            if ready() and system('is-active',UNIT.name,check=False)=='active':
                break
            time.sleep(.2)
        else:
            raise RuntimeError('پنل آماده نشد.')
        enabled=True
        system('enable',UNIT.name)
        require(system('is-enabled',UNIT.name,check=False)=='enabled','فعال‌سازی هنگام راه‌اندازی ناموفق بود.')
    except BaseException:
        if UNIT in owned and UNIT.is_symlink() and UNIT.readlink()==ROOT/UNIT.name:
            if enabled:
                system('disable',UNIT.name,check=False)
            if Path(system('show',UNIT.name,'-p','FragmentPath','--value',check=False)).resolve()==ROOT/UNIT.name:
                system('stop',UNIT.name,check=False)
        for link in reversed(owned):
            if link.is_symlink() and link.readlink()==ROOT/link.name:
                link.unlink()
        if owned:
            system('daemon-reload')
        if not stage.exists() and ROOT.is_dir() and not ROOT.is_symlink():
            ROOT.rename(stage)
        raise

def install(bundle):
    require(os.geteuid()==0 and platform.machine()=='x86_64' and sys.version_info>=(3,10),
            'Linux x86_64 و Python 3.10+ با دسترسی ریشه لازم است.')
    require(Path('/run/systemd/system').is_dir() and Path('/sys/fs/cgroup/cgroup.controllers').exists()
            and int(system('--version').split()[1])>=249, 'systemd 249+ و cgroup v2 لازم است.')
    libc,version=platform.libc_ver()
    require(libc=='glibc' and tuple(map(int,version.split('.')[:2]))>=(2,34),'glibc 2.34+ لازم است.')
    for folder in (ROOT.parent,UNIT.parent,MENU.parent):
        require(folder.is_dir() and not folder.is_symlink() and folder.stat().st_uid==0 and
                not (folder.stat().st_mode & 0o022),'پوشهٔ نصب موجود یا امن نیست.')
    if os.path.lexists(ROOT):
        return validate_install(bundle)
    require(not any(os.path.lexists(path) for path in [MENU,UNIT,Path('/var/lib')/STATE,
            Path('/var/lib/private')/STATE,Path('/etc/systemd/system/multi-user.target.wants')/UNIT.name])
            and system('show',UNIT.name,'-p','LoadState','--value',check=False)=='not-found',
            'نام سرویس، داده یا فرمان قبلاً استفاده شده است.')
    with socket.socket() as test:
        test.bind(('127.0.0.1',PORT))
    require(shutil.disk_usage(ROOT.parent).free>=96*1024**2,'حداقل ۹۶ مگابایت فضای آزاد لازم است.')
    with tempfile.TemporaryDirectory(prefix='.pvn-install-',dir=ROOT.parent) as tmp:
        stage=Path(tmp)/'panel'
        stage.mkdir()
        unpack(bundle,stage)
        print('  [۲/۴] دریافت هستهٔ امضاشده و وابستگی‌های ثابت',flush=True)
        download(RELEASE+CORE,stage/'Signed/16'/CORE,CORE_HASH,10000000)
        for i,(url,sha) in enumerate(WHEELS):
            wheel=Path(tmp)/str(i)
            download(url,wheel,sha,2000000)
            unpack(wheel,stage/'vendor',True)
        sys.path[:0]=[str(stage/'Setup'),str(stage/'vendor')]
        import engine,server
        require(server.PORT==PORT and not server.PUBLIC,'پیکربندی شبکه مجاز نیست.')
        engine.verify_binary(payload=False)
        (stage/'approved.json').write_text('{"edges":[]}\n')
        for file in stage.rglob('*'):
            file.chmod(0o755 if file.is_dir() or file.name=='pvnetwork' else 0o644)
        print('  [۳/۴] ساخت حساب مدیریت',flush=True)
        create_vault(stage/'.vault')
        receipt=dict(bundle=digest(bundle),files={p.relative_to(stage).as_posix():digest(p)
                     for p in stage.rglob('*') if p.is_file()})
        (stage/'installed.json').write_text(json.dumps(receipt,sort_keys=True))
        print('  [۴/۴] راه‌اندازی و بررسی پنل',flush=True)
        activate(stage)

if __name__=='__main__':
    os.umask(0o077)
    try:
        with open('/run/pvnetwork-panel-install.lock','a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            install(Path(sys.argv[0]).resolve())
        subprocess.run([str(MENU),'access'],check=True)
        print('  منوی مدیریت    pvnetwork')
    except RuntimeError as err:
        sys.exit(str(err))
    except KeyboardInterrupt:
        sys.exit('نصب لغو شد.')
    except Exception as err:
        sys.exit('نصب کامل نشد. '+type(err).__name__+' '+str(getattr(err,'errno','') or ''))
