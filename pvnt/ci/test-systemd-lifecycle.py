#!/usr/bin/env python3
"""Real systemd lifecycle regression with a synthetic loopback service.
Only on a disposable GitHub-hosted CI runner; never on staging/production.
"""
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

SERVER = r'''
import os, socket, sys
port=int(sys.argv[1])
bad=os.path.exists(sys.argv[2])
with socket.socket() as listener:
    listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    listener.bind(('127.0.0.1',port))
    listener.listen(4)
    address=os.environ['NOTIFY_SOCKET']
    if address.startswith('@'):
        address='\0'+address[1:]
    with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as notify:
        notify.sendto(b'READY=1',address)
    while True:
        connection,_=listener.accept()
        with connection:
            connection.settimeout(2)
            try:
                payload=b''
                while len(payload)<32:
                    data=connection.recv(32-len(payload))
                    if not data:
                        break
                    payload+=data
                if len(payload)==32:
                    connection.sendall(bytes(32) if bad else payload)
            except OSError:
                pass
'''

def ctl(*args, check=True):
    return subprocess.run(['systemctl',*args],capture_output=True,text=True,
                          timeout=35,check=check)

def require(condition, message):
    if not condition:
        raise RuntimeError(message)


OPERATIONAL_STATES=('running','degraded')
BOOT_PENDING_STATES=('initializing','starting')
BOOT_WAIT_SECONDS=120
PROBE_INTERVAL_SECONDS=1


def system_state(ctl):
    probe=ctl('is-system-running',check=False)
    return probe.stdout.strip(),probe.stderr.strip()


def await_operational_systemd(ctl,budget=BOOT_WAIT_SECONDS,clock=time.monotonic,pause=time.sleep):
    """Return the operational system state, waiting (bounded) only while boot is still finishing.

    A job can start seconds after the disposable runner boots. Until the startup
    transaction drains, is-system-running answers "starting" although PID 1 is systemd.
    Every other non-operational state, or an unfinished boot after the budget, fails.
    """
    started=clock()
    while True:
        state,error=system_state(ctl)
        if state in OPERATIONAL_STATES:
            return state,round(clock()-started,3)
        if state not in BOOT_PENDING_STATES or clock()-started>=budget:
            break
        pause(min(PROBE_INTERVAL_SECONDS,budget-(clock()-started)))
    details=json.dumps({'state':state or None,'stderr':error or None,
                        'failed_units':ctl('--failed','--no-legend','--plain',check=False).stdout.strip().splitlines(),
                        'queued_jobs':ctl('list-jobs','--no-legend','--plain',check=False).stdout.strip().splitlines()},indent=2)
    print(details,flush=True)
    raise RuntimeError(f'systemd not operational: state {state!r} after {clock()-started:.1f}s of a {budget:g}s boot budget\n{details}')


def main():
    require(os.environ.get('GITHUB_ACTIONS')=='true' and
            os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and
            os.geteuid()==0,'disposable GitHub-hosted runner required')
    source=Path(sys.argv[1]).resolve()
    spec=importlib.util.spec_from_file_location('engine_guard',source/'scripts/engine-guard.py')
    guard=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    state,boot_wait=await_operational_systemd(ctl)
    with tempfile.TemporaryDirectory(prefix='pvnt-ci-fixture-',dir='/run') as td:
        root=Path(td)
        root.chmod(0o755)
        unit=root.name+'.service'
        unitfile=Path('/run/systemd/system')/unit
        require(not unitfile.exists() and not unitfile.is_symlink(),'unit already exists')
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1',0))
            port=reservation.getsockname()[1]
        server=root/'echo.py'
        server.write_text(SERVER)
        server.chmod(0o644)
        bad=root/'bad'
        locks=root/'locks'
        locks.mkdir(mode=0o700)
        row={'engine':'waterwall','unit':unit,'node':'CI'}
        records=[]
        unittext=f'''[Unit]
Description=PVNT synthetic CI lifecycle fixture
[Service]
Type=notify
NotifyAccess=main
ExecStart=/usr/bin/python3 {server} {port} {bad}
User=nobody
Group=nogroup
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
RestrictAddressFamilies=AF_UNIX AF_INET
Restart=no
TimeoutStartSec=5
TimeoutStopSec=5
'''
        try:
            with unitfile.open('x') as f:
                f.write(unittext)
            ctl('daemon-reload')
            def transition(action,expected):
                receipt=guard.guarded(row,action,locks,port,True,unit,True)
                require(receipt['status']==expected,f'{action}: {receipt}')
                records.append(receipt)
            def pid():
                return int(ctl('show','-p','MainPID','--value','--',unit).stdout.strip())
            require(guard.control.state(row)=='inactive','fixture must initially be inactive')
            plan=guard.guarded(row,'start',locks,port)
            require(plan['status']=='plan' and guard.control.state(row)=='inactive','plan changed service')
            transition('start','applied_verified')
            first=pid()
            require(first>0 and guard.echo(port),'start did not create working process')
            transition('start','no_change')
            require(pid()==first,'no-op replaced process')
            transition('restart','applied_verified')
            require(pid()>0 and pid()!=first and guard.echo(port),'restart did not replace working process')
            transition('stop','applied_verified')
            require(pid()==0 and not guard.echo(port),'stop left service reachable')
            bad.touch(mode=0o644)
            transition('start','failed_rolled_back')
            require(guard.control.state(row)=='inactive' and pid()==0 and not guard.echo(port),
                    'failed-health rollback did not restore inactive state')
            bad.unlink()
            transition('start','applied_verified')
            transition('stop','applied_verified')
        finally:
            ctl('stop','--',unit,check=False)
            unitfile.unlink(missing_ok=True)
            ctl('daemon-reload')
        print(json.dumps({'scope':'github_hosted_synthetic_systemd_fixture_not_external_engine_or_wan',
                          'system_state':state,'boot_wait_seconds':boot_wait,
                          'transitions':records,'qualified_for_production':False},indent=2))

if __name__=='__main__':
    main()
