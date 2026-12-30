"""Allowlisted RC16 release verification, certificate and pinned SSH helpers."""
import base64
import hashlib
import json
import shlex
from datetime import datetime, timezone, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import serialization as ser, hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID

ROOT=Path(__file__).resolve().parents[1]/'Signed'/'16'


class SetupError(Exception):
    pass


def verify_binary(*,payload=True):
    key=(ROOT/'pvnt-release-public.pem').read_bytes()
    if hashlib.sha256(key).hexdigest()!='9483339f16aefe35bb237b3a5a7b3321e2dd1d934fcd1d9ce0de4d0d86126ff4':
        raise SetupError('کلید انتشار با کلید مالک یکسان نیست.')
    msg=(ROOT/'release-manifest.json').read_bytes()
    ser.load_pem_public_key(key).verify((ROOT/'release-manifest.sig').read_bytes(),msg)
    manifest=json.loads(msg)
    item=manifest['artifacts']['pvnt-linux-amd64']
    path=ROOT/'pvnt-linux-amd64'
    digest=hashlib.sha256()
    if payload:
        binary=path.read_bytes()
        size=len(binary)
        digest.update(binary)
    else:
        size=0
        with path.open('rb') as f:
            for chunk in iter(lambda:f.read(131072),b''):
                size+=len(chunk)
                digest.update(chunk)
    if manifest['version']!='1.0.0-rc.16' or size!=item['size'] or digest.hexdigest()!=item['sha256']:
        raise SetupError('بستهٔ امضاشده معتبر نیست.')
    if payload:return base64.b64encode(binary).decode()


def certs(slug, gateways=('gateway',)):
    now=datetime.now(timezone.utc)
    later=now+timedelta(days=365)
    def name(label):
        return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,label)])
    ca=ec.generate_private_key(ec.SECP256R1())
    issuer=name('PVNT '+slug)
    def base(label,key):
        return (x509.CertificateBuilder().subject_name(name(label)).issuer_name(issuer)
                .public_key(key.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(now-timedelta(minutes=10)).not_valid_after(later))
    root=(base('PVNT '+slug,ca).add_extension(x509.BasicConstraints(ca=True,path_length=0),True)
          .add_extension(x509.KeyUsage(False,False,False,False,False,True,True,False,False),True)
          .sign(ca,hashes.SHA256()))
    result={}
    for role in ('edge', *gateways):
        usage=ExtendedKeyUsageOID.CLIENT_AUTH if role=='edge' else ExtendedKeyUsageOID.SERVER_AUTH
        key=ec.generate_private_key(ec.SECP256R1())
        label=role+'-'+slug+'.pvnt.internal'
        leaf=(base(label,key).add_extension(x509.BasicConstraints(ca=False,path_length=None),True)
              .add_extension(x509.SubjectAlternativeName([x509.DNSName(label)]),False)
              .add_extension(x509.ExtendedKeyUsage([usage]),False).sign(ca,hashes.SHA256()))
        result[role]={'ca.crt':root.public_bytes(ser.Encoding.PEM).decode(),
                      'node.crt':leaf.public_bytes(ser.Encoding.PEM).decode(),
                      'node.key':key.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.NoEncryption()).decode()}
    return result,later.date().isoformat()


def fingerprint(key):
    return 'SHA256:'+base64.b64encode(hashlib.sha256(key.asbytes()).digest()).decode().rstrip('=')


def gateway(host,port,user,password,key):
    import paramiko
    client=paramiko.SSHClient()
    address=host if port==22 else '['+host+']:'+str(port)
    client.get_host_keys().add(address,key.get_name(),key)
    client.set_missing_host_key_policy(paramiko.RejectPolicy())
    try:
        client.connect(host, port=port, username=user, password=password, timeout=12,
                       banner_timeout=12, auth_timeout=10, allow_agent=False, look_for_keys=False)
        return client
    except BaseException:
        client.close()
        raise


def send(client,source,data,sudo=False):
    command=('sudo -n -- ' if sudo else '')+'/usr/bin/python3 -I -c '+shlex.quote(source)
    stdin,stdout,_=client.exec_command(command,timeout=145)
    try:
        stdin.write(json.dumps(data,separators=(',',':')).encode())
        stdin.channel.shutdown_write()
        out=stdout.read(8192)
        if stdout.channel.recv_exit_status()!=0:
            raise SetupError('فرمان روی سرور کامل نشد. طرح قبلی و پیش‌بررسی را دوباره بررسی کنید.')
        return json.loads(out)
    finally:
        stdout.channel.close()
