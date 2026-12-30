"""Run a new network-isolated test using a clean copy of installed, public files."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
INSTALL=Path('/opt/pvnetwork-panel')

def need(value,message):
    if not value:raise SystemExit(message)

def main():
    parser=argparse.ArgumentParser(description='PV Network · offline disposable Linux VM only')
    parser.add_argument('mode',choices=('idle','baseline','mirror','hour','crowd','crowd-hour','pilot6','pilot12','pilot24','pilot50','hour50','day50','switch50'))
    parser.add_argument('report',type=Path)
    parser.add_argument('--delay-ms',type=int,default=40,help='One-way delay at the two lab edges, in milliseconds')
    parser.add_argument('--disposable-lab',action='store_true',help='Acknowledge resource use in a dedicated lab')
    args=parser.parse_args()
    need(args.disposable_lab and sys.platform=='linux' and os.geteuid()==0,'Use a dedicated Linux VM with root privileges.')
    need(0<=args.delay_ms<=200,'Invalid per-direction delay')
    need(args.report.suffix=='.json' and args.report.parent.is_dir(),'Choose a new .json report path.')
    need(all(not os.path.lexists(args.report.with_suffix(ext)) for ext in ('.json','.jsonl')),'Report path occupied')
    need(all(shutil.which(x) for x in ('unshare','nsenter','ip','tc')),'iproute2 and util-linux are required')
    need(shutil.disk_usage('/dev/shm').free>1024**3,'Free at least 1 GiB of shared memory.')
    os.umask(0o077)
    payload=HERE.parent/'panel.zip'
    manifest=json.loads((INSTALL/'installed.json').read_text())
    need(hashlib.sha256(payload.read_bytes()).hexdigest()==manifest['bundle'],'Bundle differs from the lab installation')
    with tempfile.TemporaryDirectory(dir='/tmp',prefix='pvn-load-') as name:
        root=Path(name)
        with zipfile.ZipFile(payload) as z:
            need(z.testzip() is None,'Corrupt bundle')
            for k in z.namelist():
                need(not Path(k).is_absolute() and '..' not in Path(k).parts,'Unsafe entry')
                if k.startswith(('Setup/','Signed/16/')):z.extract(k,root)
        for k,digest in manifest['files'].items():
            if not (k.startswith('vendor/') or k=='Signed/16/pvnt-linux-amd64'):continue
            f=INSTALL/k
            need('..' not in Path(k).parts and f.resolve()==f and f.is_file() and f.stat().st_uid==0
                 and not f.stat().st_mode&0o022 and hashlib.sha256(f.read_bytes()).hexdigest()==digest,'Dependency validation failed')
            out=root/k
            out.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(f,out)
        (root/'Signed/16/pvnt-linux-amd64').chmod(0o700)
        for f in ('test_mesh.py','test_load.py','test_capacity.py','test_stress_switch.py'):shutil.copyfile(HERE/f,root/f)
        (root/'pvn-lab-only').touch()
        if args.mode.startswith('pilot') or args.mode in ('hour50','day50','switch50'):
            pilot=args.mode.startswith('pilot')
            clients=args.mode[5:] if pilot else '50'
            case=[root/'test_capacity.py',root,args.report.resolve(),clients,
                  'pilot' if pilot else args.mode,manifest['bundle'],str(args.delay_ms)]
        else:
            case=[root/'test_load.py',root,args.report.resolve(),args.mode,str(args.delay_ms)]
        subprocess.run(['unshare','-p','-f','--mount-proc','--kill-child','--',
                        '/usr/bin/python3','-I','-B','-c',
                        'import sys,subprocess;sys.exit(subprocess.call(sys.argv[1:]))',
                        'unshare','-n','-f','--kill-child','--','/usr/bin/python3','-I','-B',
                        *case],check=True,timeout=105000 if args.mode=='day50' else 9500)

if __name__=='__main__':main()
