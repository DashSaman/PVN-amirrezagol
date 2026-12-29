"""Deterministic allowlist from the audited Linux archive. Never copy owner configuration."""
import argparse
import ast
import hashlib
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from community import assemble

HERE=Path(__file__).parent
FILES = """
Setup/OFL.txt Setup/vazirmatn.woff2 Setup/app.css Setup/app.js Setup/console.js
Setup/dashboard.js Setup/index.html Setup/ingress.js Setup/bindings.py Setup/lanes.py Setup/console.py
Setup/engine.py Setup/hubs.py Setup/ingress.py Setup/inventory.py Setup/linux_support.py
Setup/node.py Setup/release_helpers.py Setup/server.py
Signed/16/pvnt-release-public.pem Signed/16/release-manifest.json Signed/16/release-manifest.sig
""".split()

def build(src, target):
    with ZipFile(src) as z:
        data={name:z.read(name) for name in FILES}
        unit=z.read('pvnt-easy-console-v1.service').decode()
    data['pvnetwork-panel.service'] = unit.replace('pvnt-easy-console-v1','pvnetwork-panel').replace(
        'PVNT Easy | isolated management console v1','PV Network | management console').replace(
        'Restart=no','Restart=on-failure\nRestartSec=10').encode()
    data['Setup/index.html']=data['Setup/index.html'].replace(b'/var/lib/pvnt-easy-console-v1', b'/var/lib/pvnetwork-panel')
    data['__main__.py']=(HERE/'deploy.py').read_text(encoding='utf8').encode()
    data['pvnetwork']=(HERE/'pvnetwork').read_text(encoding='utf8').encode()
    assemble(data)
    with ZipFile(target,'w',compression=ZIP_DEFLATED) as out:
        for name,value in sorted(data.items()):
            if name.endswith('.py'):
                ast.parse(value,filename=name)
            if b'PRIVATE KEY-----' in value or b'.dpapi' in value or b'client_secret=' in value:
                raise ValueError(name)
            out.writestr(ZipInfo(name,(2026,12,30,0,0,0)),value,compress_type=ZIP_DEFLATED)
    sha=hashlib.sha256(target.read_bytes()).hexdigest()
    print(sha, target.stat().st_size)
    template=(HERE/'bootstrap.sh.in').read_text(encoding='utf8')
    (target.parent/'install.sh').write_bytes(template.replace('@RUNTIME_SHA256@',sha).encode())

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('target',type=Path)
    args=parser.parse_args()
    build(args.source,args.target)
