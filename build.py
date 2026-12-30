from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import hashlib
import ast
import argparse
import io
import json

ROOT=Path(__file__).resolve().parent
SRC=ROOT/'src'
FILES=("""
Setup/OFL.txt Setup/vazirmatn.woff2 Setup/app.css Setup/app.js Setup/console.js
Setup/dashboard.js Setup/index.html Setup/ingress.js Setup/bindings.py Setup/lanes.py Setup/console.py
Setup/engine.py Setup/hubs.py Setup/ingress.py Setup/inventory.py Setup/linux_support.py
Setup/node.py Setup/release_helpers.py Setup/server.py Setup/alerts.py Setup/bot.py Setup/carriers.py
Setup/continuity.py Setup/edition.py Setup/fabric.py Setup/operations.py Setup/protect.py
Setup/resume.py Setup/second_factor.py Setup/stream_lab.py Setup/transit.py
Signed/16/pvnt-release-public.pem Signed/16/release-manifest.json Signed/16/release-manifest.sig
__main__.py pvnetwork pvnetwork-panel.service recovery.py
""").split()

def assemble(check=False):
    items={p.relative_to(SRC).as_posix() for p in SRC.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    if set(FILES)!=items:raise ValueError('Unexpected source tree: '+str(sorted(set(FILES)^items)))
    out=io.BytesIO()
    with ZipFile(out,'w') as archive:
        for name in sorted(FILES):
            path=SRC/name
            if path.is_symlink():raise ValueError(name)
            content=path.read_bytes()
            if name.endswith('.py'):ast.parse(content,filename=name,feature_version=(3,10))
            if name.endswith('.json'):json.loads(content)
            if any(k in content for k in (b'PRIVATE KEY-----',b'.dpapi',b'client_secret=')):
                raise ValueError('Unexpected sensitive material in '+name)
            entry=ZipInfo(name,(2026,12,30,0,0,0))
            entry.create_system=3
            entry.external_attr=(0o100755 if name=='pvnetwork' else 0o100644)<<16
            archive.writestr(entry,content,compress_type=ZIP_DEFLATED,compresslevel=9)
    binary=out.getvalue()
    digest=hashlib.sha256(binary).hexdigest()
    template=(ROOT/'install.sh.in').read_bytes()
    if template.count(b'@RUNTIME_SHA256@')!=1:raise ValueError('installer template')
    script=template.replace(b'@RUNTIME_SHA256@',digest.encode())
    for name,value in [('panel.zip',binary),('install.sh',script)]:
        path=ROOT/name
        if check:
            if path.read_bytes()!=value:raise ValueError(name+' differs from build')
        else:path.write_bytes(value)
    print(digest,len(binary),'bytes')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    assemble(parser.parse_args().check)
