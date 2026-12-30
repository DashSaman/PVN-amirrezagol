"""Local setup of mutually authenticated fixed-service relay pairs."""
import argparse
import asyncio
import datetime
import ipaddress
import json
import os
from pathlib import Path
import secrets
import signal
import stat
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import resume

def generate(host,port,backend,country):
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization as ser,hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID,ExtendedKeyUsageOID as Use
    now=datetime.datetime.now(datetime.timezone.utc)
    def key():return ec.generate_private_key(ec.SECP256R1())
    def subject(name):
        return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,name)])
    issuer=subject('PV Network dedicated pair '+secrets.token_hex(8))
    def make(name,pub,ca=False):
        return (x509.CertificateBuilder().subject_name(name).issuer_name(issuer)
            .public_key(pub).serial_number(x509.random_serial_number())
            .not_valid_before(now-datetime.timedelta(minutes=5))
            .not_valid_after(now+datetime.timedelta(days=365))
            .add_extension(x509.BasicConstraints(ca=ca,path_length=0 if ca else None),True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(pub),False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(authority.public_key()),False)
            .add_extension(x509.KeyUsage(True,False,False,False,False,ca,ca,False,False),True))
    authority=key()
    ca=make(issuer,authority.public_key(),True).sign(authority,hashes.SHA256())
    def peer(server):
        private=key()
        role='relay' if server else 'panel'
        cname=role+'.pvn.invalid'
        cert=(make(subject(cname),private.public_key())
              .add_extension(x509.SubjectAlternativeName([x509.DNSName(cname)]),False)
              .add_extension(x509.ExtendedKeyUsage([Use.SERVER_AUTH if server else Use.CLIENT_AUTH]),False)
              .sign(authority,hashes.SHA256()))
        doc=dict(role=role,host=str(ipaddress.ip_address(host)),port=port,country=country,
                 ca=ca.public_bytes(ser.Encoding.PEM).decode(),cert=cert.public_bytes(ser.Encoding.PEM).decode(),
                 key=private.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.NoEncryption()).decode())
        if server:doc['backend']=backend
        resume.Profile(doc,server)
        return doc
    return peer(False),peer(True)

def read_private(path):
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        mode=os.fstat(f.fileno())
        if not stat.S_ISREG(mode.st_mode) or mode.st_uid!=os.geteuid() or mode.st_mode&0o077:
            raise ValueError('private profile required')
        return json.loads(f.read(16384))

def install(doc,root=resume.ROOT):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    resume.Profile(doc,False)
    vault=json.loads((root/'.vault').read_bytes())
    nonce=secrets.token_bytes(12)
    protected=nonce+AESGCM(bytes.fromhex(vault['seal'])).encrypt(nonce,json.dumps(doc).encode(),resume.LABEL)
    tmp=root/('.protected-'+secrets.token_hex(8))
    try:
        with tmp.open('xb') as f:f.write(protected)
        tmp.chmod(0o644)
        os.link(tmp,root/resume.NAME)
    finally:tmp.unlink(missing_ok=True)

async def serve(doc,listen):
    relay=await resume.Relay(resume.Profile(doc,True)).start(listen)
    done=asyncio.Event()
    for sig in (signal.SIGTERM,signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(sig,done.set)
    print('PV Network · relay ready · mTLS · one fixed local service',flush=True)
    try:await done.wait()
    finally:await relay.close()

async def benchmark():
    """Only our local temporary sockets. No external endpoint or live inputs."""
    sys.path.insert(1,str(resume.ROOT/'vendor'))
    import stream_lab
    rows=[]
    for mirror in (False,True):
        for silent in (False,True):
            rows.append(await asyncio.wait_for(stream_lab.exercise(silent,131072,mirror),20))
    return dict(scope='loopback',payloadBytes=131072,unit='ms',results=rows)

def register(doc,values):
    doc['forwards']=[]
    doc['labels']={}
    for entry in values:
        port,sep,label=entry.partition(':')
        n=int(port)
        doc['forwards'].append(n)
        if sep:doc['labels']['forward-'+str(n)]=label
    resume.Profile(doc,False)

def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser(prog='pvnetwork protect')
    sub=parser.add_subparsers(dest='command',required=True)
    pair=sub.add_parser('pair',help='Create a new private directory with two separate profiles')
    pair.add_argument('directory',type=Path)
    pair.add_argument('--host',required=True)
    pair.add_argument('--port',required=True,type=int)
    pair.add_argument('--service',required=True,type=int)
    pair.add_argument('--country',required=True)
    pair.add_argument('--forward',metavar='PORT[:LABEL]',action='append',default=[],help='Optional operator-owned TCP forward on 127.0.0.1 to the same TLS relay. Repeat per lane.')
    enroll=sub.add_parser('enroll',help='Register the panel profile locally without replacing an existing profile')
    enroll.add_argument('file',type=Path)
    run=sub.add_parser('relay',help='Serve a single loopback application with mutual TLS')
    run.add_argument('file',type=Path)
    run.add_argument('--listen',default='127.0.0.1')
    mesh=sub.add_parser('mesh',help='Create a separate service endpoint and independent private edge/relay pairs')
    mesh.add_argument('directory',type=Path)
    for name in ('controller','origin','country'):mesh.add_argument('--'+name,required=True)
    for name in ('port','service','edge-port','relay-port'):mesh.add_argument('--'+name,type=int,required=True)
    mesh.add_argument('--lane',action='append',metavar='EDGE_IP,RELAY_IP',required=True)
    for name in ('hop','service'):
        sub.add_parser(name,help='Run one fixed mesh component').add_argument('file',type=Path)
    sub.add_parser('benchmark',help='Measure hard and silent failures on local disposable paths only')
    args=parser.parse_args()
    if args.command=='mesh':
        import fabric
        fabric.generate(args.directory,args.controller,args.origin,args.port,args.service,args.country,args.edge_port,args.relay_port,args.lane)
        return
    if args.command=='hop':
        import fabric
        asyncio.run(fabric.Hop(read_private(args.file)).run())
        return
    if args.command=='service':
        doc=read_private(args.file)
        if not doc.get('peers'):raise ValueError('missing mesh peers')
        asyncio.run(serve(doc,doc['host']))
        return
    if args.command=='benchmark':
        print(json.dumps(asyncio.run(benchmark()),indent=2))
        return
    if args.command=='pair':
        pair=generate(args.host,args.port,args.service,args.country)
        register(pair[0],args.forward)
        args.directory.mkdir(mode=0o700)
        for doc in pair:
            with (args.directory/(doc['role']+'.json')).open('x') as out:json.dump(doc,out)
        print('Two separate private profiles created. Keep panel.json and relay.json confidential.')
    elif args.command=='enroll':
        if os.getuid()!=0:sys.exit('Local administrator required.')
        install(read_private(args.file))
        print('Profile registered for new inputs. No service restarted.')
    else:asyncio.run(serve(read_private(args.file),args.listen))

if __name__=='__main__':
    try:main()
    except Exception as e:sys.exit('PV Network · operation refused · '+type(e).__name__)
