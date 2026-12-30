"""Opt-in local maintenance of the two identified Linux previews.

Run with python3 -I -B as root, using the reviewed source directory. No
credentials in argv, network downloads, service file changes or remote shell.
"""
import argparse
import ctypes
import fcntl
import getpass
import hashlib
import http.client
import json
import os
import errno
import socket
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path('/opt/pvnetwork-panel')
UNIT = 'pvnetwork-panel.service'
SLOT = Path('/opt/.pvnetwork-maintenance')
OTHER = SLOT / 'Setup'
PENDING = SLOT / 'pending.sealed'
RECEIPT = ROOT / 'installed.json'
BUNDLE = Path(__file__).resolve().with_name('panel.zip')
PREVIOUS = 'aacaec1663c6f8c3d0798cf4a2c56afa6a09d70afa82f097fcfe2012135d7d66'
CURRENT = '28f4c4ccf8082f94f78974c053de01bda1bcfd0e7995b5e2c8c2a29cfb9521c7'
TREES = {
    PREVIOUS: '763cc45106cc59ce23160f5289505a71151107b73aecec5783d7e8cc84f46518',
    CURRENT: '13d5cf16a093690a3163c1804cc3975aa80eb72e3e751a07073a2b64d6ec72df',
}
AAD = b'PVNetwork/maintenance/1'


class Refused(Exception):
    pass


def check(value, reason):
    if not value:
        raise Refused(reason)


def managed(path, directory=False, private=False):
    mode = path.lstat()
    correct = stat.S_ISDIR(mode.st_mode) if directory else stat.S_ISREG(mode.st_mode)
    check(correct and mode.st_uid == 0 and not mode.st_mode & (0o077 if private else 0o022),
          'Unexpected file type, owner or permissions.')


def digest(content):
    return hashlib.sha256(content).hexdigest()


def tree(path):
    managed(path, True)
    entries = {}
    for item in path.iterdir():
        managed(item)
        entries[item.name] = digest(item.read_bytes())
    fingerprint = digest(json.dumps(entries, sort_keys=True).encode())
    for version, known in TREES.items():
        if fingerprint == known:
            return version, entries
    raise Refused('Unknown or modified application files.')


def sync_dir(folder):
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(content)
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, path)
    sync_dir(path.parent)


def cipher():
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    managed(ROOT/'.vault', private=True)
    return AESGCM(bytes.fromhex(json.loads((ROOT/'.vault').read_bytes())['seal']))


def record(before, plans):
    nonce = os.urandom(12)
    data = json.dumps(dict(before=before, plans=plans)).encode()
    check(not os.path.lexists(PENDING), 'Recover the existing transaction first.')
    atomic(PENDING, nonce + cipher().encrypt(nonce, data, AAD))


def pending():
    managed(PENDING, private=True)
    data = PENDING.read_bytes()
    check(28 < len(data) < 131072, 'Invalid maintenance record.')
    result = json.loads(cipher().decrypt(data[:12], data[12:], AAD))
    check(result['before'] in TREES, 'Unknown rollback target.')
    return result


def system(*args):
    return subprocess.check_output(['/usr/bin/systemctl', *args], text=True, timeout=45,
                                   stderr=subprocess.DEVNULL).strip()


def owned():
    managed(ROOT.parent, True)
    managed(ROOT, True)
    for link in (Path('/etc/systemd/system')/UNIT, Path('/usr/local/bin/pvnetwork')):
        check(link.is_symlink() and link.readlink() == ROOT/link.name, 'Installation paths changed.')
    check(Path(system('show', UNIT, '-p', 'FragmentPath', '--value')).resolve() == ROOT/UNIT
          and not system('show', UNIT, '-p', 'DropInPaths', '--value'), 'Unexpected service definition.')
    check(not os.path.lexists(ROOT/'bot.sealed'), 'Disable automated route edits before maintenance.')
    managed(RECEIPT, private=True)


def validate(recovering=False):
    owned()
    version, files = tree(ROOT/'Setup')
    manifest = json.loads(RECEIPT.read_bytes())
    check(manifest['bundle'] in TREES and (recovering or manifest['bundle'] == version),
          'The installation receipt does not match the application.')
    for name in ('.vault', 'approved.json', 'pvnetwork', UNIT, 'Signed/16/pvnt-linux-amd64'):
        check(name in manifest['files'], 'Incomplete installation receipt.')
    for name, expected in manifest['files'].items():
        f = ROOT/name
        check(not Path(name).is_absolute() and '..' not in Path(name).parts and f.resolve()==f, 'Unsafe path.')
        if name.startswith('Setup/') and recovering:
            continue
        managed(f)
        check(digest(f.read_bytes())==expected, 'Installation drift. No changes applied.')
    if not recovering:
        check(all(manifest['files'].get('Setup/'+k)==v for k,v in files.items()), 'Incomplete receipt.')
    return version


def prepare(target):
    SLOT.mkdir(mode=0o700, exist_ok=True)
    managed(SLOT, True, private=True)
    if os.path.lexists(OTHER):
        check(tree(OTHER)[0]==target, 'The previous version slot is occupied.')
        return
    check(target==CURRENT, 'No verified previous version is present.')
    raw=BUNDLE.read_bytes()
    check(digest(raw)==CURRENT, 'Bundle hash mismatch.')
    import io
    with tempfile.TemporaryDirectory(dir=SLOT) as name, zipfile.ZipFile(io.BytesIO(raw)) as z:
        stage=Path(name)/'Setup'
        stage.mkdir()
        stage.chmod(0o755)
        for k in z.namelist():
            if k.startswith('Setup/'):
                check(k=='Setup/'+Path(k).name, 'Unexpected package path.')
                f=stage/Path(k).name
                f.write_bytes(z.read(k))
                f.chmod(0o644)
                with f.open('rb') as handle:
                    os.fsync(handle.fileno())
        check(tree(stage)[0]==target, 'Staging validation failed.')
        sync_dir(stage)
        stage.rename(OTHER)
        sync_dir(SLOT)


def exchange(target):
    # Only the immutable Setup directory moves. Vault, plan store, core,
    # inventory, credentials, service definition and entry points stay put.
    check(system('show',UNIT,'-p','ActiveState','--value') in ('failed','inactive')
          and system('show',UNIT,'-p','MainPID','--value')=='0', 'The service is not stopped.')
    if tree(ROOT/'Setup')[0]!=target:
        check(tree(OTHER)[0]==target, 'Unexpected swap target.')
        lib=ctypes.CDLL(None,use_errno=True)
        swap=lib.renameat2
        swap.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
        swap.restype=ctypes.c_int
        check(swap(-100,os.fsencode(ROOT/'Setup'),-100,os.fsencode(OTHER),2)==0, 'Directory exchange failed.')
        sync_dir(ROOT)
        sync_dir(SLOT)
    version, hashes=tree(ROOT/'Setup')
    check(version==target, 'Swapped application failed verification.')
    manifest=json.loads(RECEIPT.read_bytes())
    manifest['bundle']=target
    keep={k:v for k,v in manifest['files'].items() if not k.startswith('Setup/')}
    keep.update({'Setup/'+name:value for name,value in hashes.items()})
    manifest['files']=keep
    atomic(RECEIPT,json.dumps(manifest,sort_keys=True).encode())
    check(validate()==target, 'New receipt failed verification.')


def wait_ports(ports, seconds=85):
    # Older builds deliberately use exclusive binds. Wait for old TCP
    # tuples, never evict a listener or weaken exclusive ownership.
    pending_ports=set(ports)
    deadline=time.monotonic()+seconds
    while pending_ports:
        for port in tuple(pending_ports):
            with socket.socket() as test:
                try:
                    test.bind(('127.0.0.1', port))
                except OSError as exc:
                    if exc.errno!=errno.EADDRINUSE:
                        raise
                    states={r[3] for r in (line.split() for line in Path('/proc/net/tcp').read_text().splitlines()[1:])
                            if r[1] in (f'0100007F:{port:04X}',f'00000000:{port:04X}')}
                    check('0A' not in states,'A different listener owns a requested port.')
                else:
                    pending_ports.discard(port)
        if pending_ports:
            check(time.monotonic()<deadline,'Previous sockets have not drained. Do not force reuse.')
            time.sleep(.5)


def start_checked(plans):
    wait_ports([32128]+[p['port'] for p in plans])
    system('start',UNIT)


def listener_pid():
    pid=int(system('show',UNIT,'-p','MainPID','--value'))
    check(pid>1, 'No active management process.')
    proc=Path('/proc')/str(pid)
    check((proc/'cwd').resolve()==ROOT, 'Unexpected management process.')
    ids={row[9] for row in (line.split() for line in (proc/'net/tcp').read_text().splitlines()[1:])
         if row[1]=='0100007F:7D80' and row[3]=='0A'}
    check(len(ids)==1, 'Management port not ready.')
    expected='socket:['+ids.pop()+']'
    for f in (proc/'fd').iterdir():
        try:
            if os.readlink(f)==expected:
                return pid
        except FileNotFoundError:
            pass
    raise Refused('The panel does not own its management port.')


class Panel:
    def __init__(self, credential):
        self.credential=credential
        self.token=''
        self.pid=None

    def request(self, op, **args):
        check(listener_pid()==self.pid, 'Management process changed.')
        conn=http.client.HTTPConnection('127.0.0.1',32128,timeout=40)
        try:
            conn.request('POST','/action',json.dumps(dict(op=op,**args)).encode(),
                         {'Origin':'http://127.0.0.1:32128','Content-Type':'application/json','X-Session':self.token})
            # Finish our request side first so the client ephemeral port
            # carries TIME_WAIT rather than the exclusive management listener.
            conn.sock.shutdown(socket.SHUT_WR)
            reply=conn.getresponse()
            check(reply.status==200, 'Panel refused '+op+'.')
            return json.loads(reply.read(1048576))
        finally:
            conn.close()

    def connect(self):
        for _ in range(100):
            try:
                self.pid=listener_pid()
                break
            except (Refused,OSError):
                time.sleep(.15)
        else:
            raise Refused('Management service failed to start.')
        self.token=''
        otp=getpass.getpass('Fresh authenticator code: ') if (ROOT/'authenticator.bin').exists() else ''
        self.token=self.request('login',username='admin',password=self.credential(),otp=otp)['session']

    def status(self):
        state=self.request('ha-status')
        check(state.get('running') is False and not state.get('waiting')
              and not any(k.startswith('plan-') for k in state['targets']),
              'An interactive cluster or an attached SSH session is active.')
        return state

def configuration(row):
    return {k:row[k] for k in ('port','country','targets','options')}


def snapshot(state, target):
    plans=[]
    for row in state['inputs']:
        check(not row['blocked'] and not row['options']['limitMiB'],
              'Paused, blocked or volume-limited inputs require manual maintenance.')
        if target==PREVIOUS:
            check(row['options']['maxOpen']<=20 and row['open']<=6, 'The previous build has lower capacity.')
        check(all(k!='iran-auto' and not k.startswith('plan-') for k in row['targets']),
              'The route needs a live SSH session.')
        verify_targets(state, row)
        plans.append(configuration(row))
    return plans


def verify_targets(state, plan):
    for key in plan['targets']:
        route=state['targets'].get(key)
        check(route and route['fresh'] and route['country']==plan['country'], 'Target identity or health changed.')


def matching(state, plans, complete=True):
    expected={p['port']:p for p in plans}
    actual={r['port']:r for r in state['inputs']}
    check(actual.keys()<=expected.keys() and (not complete or len(actual)==len(expected)),
          'The set of inputs changed.')
    for port,row in actual.items():
        check(configuration(row)==expected[port], 'Route policy changed during maintenance.')
    return actual


def pause(panel, row, enabled):
    state=panel.request('ha-intake',port=row['port'],revision=row['revision'],confirmed=True,paused=enabled)
    return next(r for r in state['inputs'] if r['port']==row['port'])


def drain(panel, plans, timeout, partial=False):
    # On a normal timeout, undo only the pauses made by this invocation.
    initial=matching(panel.status(),plans,not partial)
    changed={}
    revisions={}
    try:
        for port,row in initial.items():
            if row['blocked']!='paused':
                check(not row['blocked'], 'Input is no longer available.')
                row=pause(panel,row,True)
                changed[port]=row
            revisions[port]=row['revision']
        deadline=time.monotonic()+timeout
        while True:
            state=panel.status()
            rows=matching(state,plans,not partial)
            check(rows.keys()==revisions.keys() and all(row['blocked']=='paused' and
                  row['revision']==revisions[port] for port,row in rows.items()), 'Concurrent route edit detected.')
            if not any(row['open'] for row in rows.values()):
                return
            check(time.monotonic()<deadline, 'Drain timed out. Existing connections were left open.')
            time.sleep(.5)
    except BaseException:
        for row in reversed(list(changed.values())):
            pause(panel,row,False)
        raise


def recreate(panel, plans):
    state=panel.status()
    rows=matching(state,plans,False)
    for plan in plans:
        verify_targets(state,plan)
        port=plan['port']
        if port not in rows:
            panel.request('ha-bind',port=port,targets=plan['targets'],options=plan['options'],
                          revision='new',confirmed=True)
        elif rows[port]['blocked']=='paused':
            pause(panel,rows[port],False)
    state=panel.status()
    rows=matching(state,plans)
    for row in rows.values():
        verify_targets(state,row)
        check(not row['blocked'], 'Input did not resume.')


def complete(panel,plans):
    check(not any(r['blocked'] for r in matching(panel.status(),plans).values()), 'Inputs are still paused.')
    panel.request('logout')
    PENDING.unlink()
    sync_dir(SLOT)


def revert(panel, timeout):
    managed(SLOT,True,private=True)
    data=pending()
    before,plans=data['before'],data['plans']
    version=validate(recovering=True)
    state=system('show',UNIT,'-p','ActiveState','--value')
    if state=='active':
        panel.connect()
        if version==before and json.loads(RECEIPT.read_bytes())['bundle']==before:
            recreate(panel,plans)
            complete(panel,plans)
            return
        drain(panel,plans,timeout,True)
        check(listener_pid()==panel.pid, 'Service changed while reverting.')
        system('stop',UNIT)
    elif state=='activating' and system('show',UNIT,'-p','MainPID','--value')=='0':
        system('stop',UNIT)
    exchange(before)
    start_checked(plans)
    panel.connect()
    recreate(panel,plans)
    complete(panel,plans)


def deploy(panel, action, timeout):
    if action=='recover':
        revert(panel,timeout)
        return
    before=validate()
    target=CURRENT if action=='upgrade' else PREVIOUS
    check(before!=target, 'Already running the requested build.')
    check(not os.path.lexists(PENDING), 'Recover the existing transaction first.')
    prepare(target)
    panel.connect()
    plans=snapshot(panel.status(),target)
    record(before,plans)
    try:
        drain(panel,plans,timeout)
        check(validate()==before and listener_pid()==panel.pid,'Service changed during drain.')
        # Check again after the on-disk verification, before stopping the unit.
        rows=matching(panel.status(),plans)
        check(all(row['blocked']=='paused' and not row['open'] for row in rows.values()),'Input changed.')
        system('stop',UNIT)
        exchange(target)
        start_checked(plans)
        panel.connect()
        recreate(panel,plans)
        complete(panel,plans)
    except BaseException:
        if os.path.lexists(PENDING):
            try:
                revert(panel,timeout)
            except BaseException as exc:
                raise Refused('Recovery remains pending. Check local health and run recover --apply.') from exc
        raise


def main():
    parser=argparse.ArgumentParser(description='PV Network | controlled local maintenance')
    parser.add_argument('action',choices=['check','upgrade','rollback','recover'])
    parser.add_argument('--apply',action='store_true',help='Allow a drained restart of this panel only')
    parser.add_argument('--timeout',type=int,default=300,help='Seconds to wait for active connections')
    args=parser.parse_args()
    check(os.geteuid()==0 and sys.platform=='linux' and sys.flags.isolated and 0<=args.timeout<=3600,
          'Use sudo python3 -I -B on Linux with a timeout of 0 to 3600 seconds.')
    os.umask(0o077)
    if args.action=='check' or not args.apply:
        version=validate()
        listener_pid()
        print('Verified local installation', version, 'pending',os.path.lexists(PENDING))
        print('Read only. Route checks occur during authenticated maintenance.')
        return
    check(sys.stdin.isatty(),'A private terminal is required.')
    with open('/run/pvnetwork-panel-install.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        owned()
        secret=getpass.getpass('Local panel admin password: ')
        deploy(Panel(lambda:secret),args.action,args.timeout)
    print('Panel healthy. Input policies checked. Version',validate())


if __name__=='__main__':
    try:
        main()
    except Refused as exc:
        sys.exit(str(exc))
    except Exception as exc:
        sys.exit('Maintenance stopped: '+type(exc).__name__+'. Check the private transaction state.')
