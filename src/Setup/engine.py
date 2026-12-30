"""Local setup coordinator for an isolated pair using the signed RC16 core."""
import contextlib
import hashlib
import ipaddress
import json
import re
import secrets
import socket
from pathlib import Path

import release_helpers as legacy

ROOT = Path(__file__).resolve().parent
class SetupError(Exception):
    pass


def verify_binary(*,payload=True):
    return legacy.verify_binary(payload=payload)


def site(data):
    try:
        addr = ipaddress.IPv4Address(data['host'].strip())
        user = data['user'].strip()
        port = int(data.get('port') or 22)
        if addr.is_loopback or addr.is_multicast or addr.is_link_local or addr.is_unspecified or addr.is_reserved:
            raise ValueError()
        if not (1 <= port <= 65535) or not re.fullmatch('[a-zA-Z_][a-zA-Z0-9._-]{0,30}', user):
            raise ValueError()
        return str(addr), user, port
    except (AttributeError, KeyError, TypeError, ValueError):
        raise SetupError('آدرس IPv4، نام کاربری یا پورت SSH معتبر نیست.') from None


def identify(target):
    import paramiko
    host, _, port = target
    with socket.create_connection((host, port), timeout=7) as conn:
        with contextlib.closing(paramiko.Transport(conn)) as transport:
            transport.start_client(timeout=10)
            key = transport.get_remote_server_key()
    address = host if port == 22 else f'[{host}]:{port}'
    known_path = Path.home()/'.ssh'/'known_hosts'
    if known_path.is_file():
        known = paramiko.HostKeys(str(known_path)).lookup(address)
        if known and (key.get_name() not in known or key != known[key.get_name()]):
            raise SetupError('کلید SSH با کلید شناخته‌شده مطابقت ندارد. رمز ارسال نشد.')
    return key


def resource_bounds(data):
    defaults = {'cpu_percent': 50, 'memory_high_mib': 128, 'memory_max_mib': 256, 'cpu_weight': 10}
    try:
        values = {k:int(data.get(k, v)) for k,v in defaults.items()}
        if not (10<=values['cpu_percent']<=100 and 64<=values['memory_high_mib']<values['memory_max_mib']<=512
                and 1<=values['cpu_weight']<=50):
            raise ValueError()
        return values
    except (TypeError, ValueError):
        raise SetupError('محدودیت CPU یا حافظه معتبر نیست.') from None


def pair_id(targets):
    addresses = sorted(targets[k][0] for k in targets if k != 'edge')
    return hashlib.sha256('|'.join([targets['edge'][0], *addresses]).encode()).hexdigest()[:10]


def identity(targets, keys):
    fields = {side: [targets[side][0], targets[side][2], legacy.fingerprint(keys[side])]
              for side in targets}
    return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()


from linux_support import Vault as Vault

import edition


class Pair:
    def __init__(self, targets, keys, clients, vault, bounds=None, call=None, licensed=None, binary_provider=verify_binary):
        self.targets = targets
        self.keys = keys
        self.clients = clients
        self.vault = vault
        self.slug = pair_id(targets)
        self.identity = identity(targets, keys)
        self.gateways = [side for side in targets if side != 'edge']
        self.policy = dict(mode='best-path',country='XX',weights=[1]*len(self.gateways))
        self.node = (ROOT/'node.py').read_text(encoding='utf8')
        self.call = call or self._call
        self.licensed = licensed or self._licensed
        self.binary_provider = binary_provider
        self.plan = vault.load(self.slug)
        if self.plan and self.plan['identity'] != self.identity:
            raise SetupError('هویت میزبان با طرح قبلی مطابقت ندارد؛ عملیات متوقف شد.')
        self.proof = self.plan['proof'] if self.plan else secrets.token_urlsafe(26)
        self.bounds = self.plan['bounds'] if self.plan else {s:resource_bounds((bounds or {}).get(s, {})) for s in targets}
        self.preview = None
        self.checked_machines = None

    def set_policy(self, policy):
        stored = (self.plan or {}).get('topology')
        if stored and list(stored['sites']) != list(self.targets):
            raise SetupError('ترتیب سرورها تغییر کرده است. از طرح ذخیره‌شده استفاده کنید.')
        if stored and (stored['mode'] != policy['mode'] or stored['country'] != policy['country']
                       or stored['weights'] != policy['weights']):
            raise SetupError('برای ادامه، کشور، ترتیب، وزن و روش همان طرح را انتخاب کنید.')
        self.policy = policy

    def close(self):
        for client in self.clients.values():
            client.close()

    def _call(self, side, data):
        try:
            return legacy.send(self.clients[side], self.node, data, self.targets[side][1] != 'root')
        except legacy.SetupError:
            name = 'سرور ایران' if side=='edge' else 'خروجی '+str(self.gateways.index(side)+1)
            hint = {
                'check':'پیش‌بررسی کامل نشد. پیش‌نیازهای لینوکس، دسترسی مدیریتی و پورت‌ها را بررسی کنید.',
                'country':'کشور خروجی قابل تأیید نیست. دسترسی مستقیم به Cloudflare را بررسی کنید.',
                'snapshot':'وضعیت مسیر دریافت نشد. وضعیت سرویس مستقل را بررسی کنید.',
                'install':'نصب تأیید نشد. ابتدا وضعیت همان طرح را در «بررسی و ادامه» ببینید.',
                'test':'آزمون مسیر کامل نشد. سلامت همهٔ خروجی‌ها، دسترسی TCP، HTTPS و DNS را بررسی کنید.'
            }
            raise SetupError(name+' · '+hint[data['op']]) from None

    def _licensed(self):
        return edition.current().deployment()

    def _invoke(self, side, op, **data):
        role = 'edge' if side == 'edge' else 'gateway'
        target = self.targets['gateway' if role == 'edge' else side]
        return self.call(side, dict(id=self.slug, side=role, host=target[0],
                                   op=op, proof=self.proof, **data))

    def preflight(self):
        if self.binary_provider is verify_binary:verify_binary(payload=False)
        else:self.binary_provider()
        license_info = self.licensed()
        checks = {side: self._invoke(side, 'check') for side in self.targets}
        self.checked_machines = {s:c['machine'] for s,c in checks.items()}
        if len(set(self.checked_machines.values())) != len(checks):
            raise SetupError('برای هر عضو یک دستگاه مستقل لازم است.')
        if not self.plan and any(x['state'] != 'new' for x in checks.values()):
            raise SetupError('برای این سرویس طرح امن قبلی پیدا نشد؛ تغییری اعمال نشد.')
        if self.plan:
            ports = self.plan['checks']
            if any(checks[s]['machine'] != ports[s]['machine'] for s in checks):
                raise SetupError('شناسهٔ دستگاه تغییر کرده است؛ عملیات متوقف شد.')
            # Ports for an interrupted setup never change. A port no longer
            # available will fail safely in the remote helper.
        else:
            ports = checks
        self.preview = dict(
            id=self.slug, phase='resume' if self.plan else 'new',
            release='1.0.0-rc.16', license=license_info,
            can_apply=(license_info.get('management_allowed') is True and
                       not all(node['state']=='active' for node in checks.values())),
            nodes={s: dict(host=self.targets[s][0], name=c['name'], state=c['state'],
                           disk_free_mib=c['disk_free_mib'], architecture=c['architecture'],
                           systemd_version=c['systemd_version'], bounds=self.bounds[s], ports={k: ports[s][k]
                           for k in ('port', 'status', 'egress') if k in ports[s]})
                   for s,c in checks.items()},
            impact={'starts':'فقط سرویس مستقل جدید یا ناتمام', 'restart_existing':False,
                    'existing_sessions':'عدم تغییر در مسیر موجود؛ ظرفیت میزبان مشترک است',
                    'rollback':'امکان ادامهٔ همان طرح یا توقف بدون حذف خودکار',
                    'firewall':'هیچ قانون فایروال تغییر نمی‌کند؛ دسترسی TCP از ایران به هر خروجی لازم است',
                    'configuration':'فقط مسیرها و فایل‌های مستقل همین شناسه'})
        self.preview['policy'] = self.policy
        return self.preview

    def apply(self, report=lambda step: None):
        if self.preview is None:
            raise SetupError('ابتدا پیش‌بررسی را انجام دهید.')
        if all(n['state']=='active' for n in self.preview['nodes'].values()):
            raise SetupError('همهٔ سرویس‌ها فعال‌اند. از آزمون اتصال یا پایش مسیرها استفاده کنید.')
        if self.licensed().get('management_allowed') is not True:
            raise SetupError('ایجاد تونل در این طرح فعال نیست.')
        if len(self.gateways)>1:
            for gateway in self.gateways:
                if self._invoke(gateway,'country').get('country') != self.policy['country']:
                    raise SetupError('کشور خروجی با کلاستر مطابقت ندارد یا قابل تأیید نیست. نصب متوقف شد.')
        blob = self.binary_provider()
        if self.plan is None:
            checks = {side: self._invoke(side, 'check') for side in self.targets}
            if any(checks[s]['state']!='new' or checks[s]['machine']!=self.checked_machines[s] or any(checks[s][k] != self.preview['nodes'][s]['ports'][k]
                   for k in self.preview['nodes'][s]['ports']) for s in checks):
                raise SetupError('پورت یا وضعیت تغییر کرده است؛ پیش‌بررسی تازه لازم است.')
            certs, expires = legacy.certs(self.slug, self.gateways)
            self.plan = dict(identity=self.identity, proof=self.proof, checks=checks,
                             certs=certs, expires=expires, bounds=self.bounds,
                             panel_tokens={s: secrets.token_urlsafe(36) for s in checks})
            self.plan['topology'] = dict(self.policy, sites={
                side:dict(host=host, user=user, port=port) for side,(host,user,port) in self.targets.items()})
            self.vault.save(self.slug, self.plan)
        for side in [*self.gateways, 'edge']:
            report(side)
            extra = {}
            if len(self.gateways)>1 and side=='edge':
                extra['pool'] = dict(self.policy, members=[
                    dict(name=s, host=self.targets[s][0], port=self.plan['checks'][s]['port'])
                    for s in self.gateways])
            self._invoke(side, 'install', binary=blob, ports=self.plan['checks'][side],
                         remote=self.plan['checks']['gateway' if side=='edge' else side]['port'], **extra,
                         bounds=self.plan['bounds'][side],
                         panel_token=self.plan['panel_tokens'][side], **self.plan['certs'][side])
        report('test')
        return self._test()

    def snapshot(self):
        if not self.plan or not self.preview or not all(
                node['state'] == 'active' for node in self.preview['nodes'].values()):
            raise SetupError('فقط سرویس فعال و متعلق به این طرح قابل مشاهده است.')
        result = self._invoke('edge', 'snapshot')
        if len(result['paths']) != len(self.gateways):
            raise SetupError('تعداد مسیرهای گزارش با طرح یکسان نیست.')
        return result

    def test_existing(self):
        if not self.plan or not self.preview or not all(
                node['state'] == 'active' for node in self.preview['nodes'].values()):
            raise SetupError('برای آزمون باید همهٔ اعضای همین طرح فعال باشند.')
        return self._test()

    def _test(self):
        result = self._invoke('edge', 'test')
        if result.get('active') is not True or result.get('port') != '127.0.0.1:'+str(self.plan['checks']['edge']['port']):
            raise SetupError('طرح ذخیره شده است؛ آزمون سلامت موفق نبود.')
        if len(self.gateways)>1 and result['country'] != self.policy['country']:
            raise SetupError('کشور مشاهده‌شده با کلاستر مطابقت ندارد؛ مسیر را به کاربران وصل نکنید.')
        return {k: result[k] for k in ('country', 'port', 'rtt', 'jitter', 'active')} | {
            'paths': result.get('paths', []), 'selected':result.get('selected',''),
            'id':self.slug, 'release':'1.0.0-rc.16', 'expires':self.plan['expires']}
