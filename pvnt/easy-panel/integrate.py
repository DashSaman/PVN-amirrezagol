"""Rebuild an owner-verified PVNT Easy Linux v1 package. No network or root."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import zipfile

HERE=Path(__file__).resolve().parent

def digest(data):
    return hashlib.sha256(data).hexdigest()

def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError('incompatible Linux v1 package')
    return source.replace(old,new)

def rebuild(raw,expected):
    if not expected or digest(raw)!=expected:
        raise ValueError('base archive digest mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        if len(set(names))!=len(names) or len(names)>250 or sum(x.file_size for x in z.infolist())>40*1024**2:
            raise ValueError('unexpected archive')
        if any('..' in PurePosixPath(n).parts or '\\' in n or ':' in n or n.startswith('/') for n in names):
            raise ValueError('invalid member')
        files={n:z.read(n) for n in names}
    tree=json.loads(files.pop('manifest.json'))
    if tree!={n:digest(b) for n,b in files.items()} or 'Setup/inventory.py' in tree:
        raise ValueError('manifest mismatch or already updated')
    def module(name):
        return (HERE/name).read_text(encoding='utf-8-sig')
    def get(name):
        return files['Setup/'+name].decode()
    def put(name,v):
        files['Setup/'+name]=v.encode()
    put('inventory.py',module('inventory.py'))
    put('bindings.py',module('bindings.py'))
    put('lanes.py',module('lanes.py'))
    server=once(get('server.py'),'import hubs\n','import hubs\nimport bindings\n')
    put('server.py',once(server,'self.hubs = hubs.Manager()','self.hubs = bindings.Manager()'))
    put('ingress.js',once(get('ingress.js'),'if(hubReading||hubBusy||demo||',
                         "if(!hubState.running||$('detail').open||hubReading||hubBusy||demo||"))
    put('app.css',get('app.css')+'\n'+module('paths.css')+'\n'+module('flow.css'))
    put('app.js',once(get('app.js'),'function drawNodes(saved=[]){',
                      'function drawNodes(saved=[]){\n  syncChoices();'))
    login=once(get('console.js'),'function legacyPanel(){','function pilotPanel(items){')
    login=once(login,'const tiles=legacyItems.map','const tiles=items.map')
    login=once(login,"session='';plans=[];legacyItems=[];",
               "session='';plans=[];legacyItems=[];pathSearch='';pathFilter='';readFailed=false;")
    put('console.js',module('paths.js')+'\n'+module('flow.js')+'\n'+login)
    dash=once(get('dashboard.js'),"  if(!list.length) return",
              "  if(!list.length&&selectedRows().length)return '';\n  if(!list.length) return")
    dash=once(dash,"'همهٔ تونل‌ها'","'طرح‌های ذخیره‌شده'")
    dash=once(dash,"    legacyItems=(await direct('legacy')).items;",
              """    try {legacyItems=(await direct('legacy')).items;readFailed=false}
    catch(err){legacyItems=[];readFailed=true;if(!session)throw err}""")
    put('dashboard.js',dash)
    linux=once(get('linux_support.py'),'Only the two proven RC.16 status sockets are eligible.',
               'Read only admin-enrolled local status sockets.')
    linux=once(linux,'from nacl import pwhash, exceptions','import inventory\nfrom nacl import pwhash, exceptions')
    linux=once(linux,'    result=[]\n    for tag in SITES:',
               "    result=inventory.collect(stamps.get('edges',[]),None,status)\n    for tag in SITES:")
    put('linux_support.py',linux)
    import onboarding
    onboarding.apply(files)
    files['manifest.json']=json.dumps({n:digest(b) for n,b in files.items()},sort_keys=True).encode()
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name,value in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(name,(2026,12,29,0,0,0)),value,compress_type=zipfile.ZIP_DEFLATED)
    return out.getvalue()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base',type=Path)
    parser.add_argument('sha256',help='trusted digest of the original archive')
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    result=rebuild(args.base.read_bytes(),args.sha256)
    with args.output.open('xb') as f:f.write(result)
    print(digest(result))
