"""Minimal, bounded local event history, without request or response contents."""
import json
import os
from pathlib import Path
import resource
import shutil
import stat
import threading
import time
import edition
import alerts
import bot

EVENTS=frozenset({'login','logout','identify','preflight','apply','test','ha-add',
                  'ha-start','ha-stop','ha-bind','ha-unbind','bot-change','ha-intake','ha-renew','ha-attach','ha-detach','ha-reorder','ha-trial','ha-remove','continuity'})
LOCK=threading.Lock()
LIMIT=64*1024
START=time.monotonic()

def record(op,code):
    if op not in EVENTS:
        return
    record=json.dumps([int(time.time()),op,code],separators=(',',':'))+'\n'
    path=Path(os.environ['STATE_DIRECTORY'])/'events.jsonl'
    with LOCK:
        if path.exists() and path.lstat().st_size>=LIMIT:
            path.replace(path.with_suffix('.previous'))
        fd=os.open(path,os.O_WRONLY|os.O_APPEND|os.O_CREAT|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
        with os.fdopen(fd,'a') as f:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise OSError('event history type')
            f.write(record)

def budget():
    """Only numeric cgroup v2 limits for this unit, sampled on demand."""
    try:
        location=next(x[3:] for x in Path('/proc/self/cgroup').read_text().splitlines() if x.startswith('0::/'))
        if '..' in Path(location).parts:return {}
        group=Path('/sys/fs/cgroup')/location.lstrip('/')
        quota,period=(group/'cpu.max').read_text().split()
        memory=(group/'memory.max').read_text().strip()
        stats=dict(l.split() for l in (group/'cpu.stat').read_text().splitlines())
        return dict(cpuLimit=None if quota=='max' else round(100*int(quota)/int(period),1),
                    memoryLimit=None if memory=='max' else round(int(memory)/1048576,1),
                    throttled=int(stats['nr_throttled']),periods=int(stats['nr_periods']))
    except (OSError,ValueError,KeyError,StopIteration,ZeroDivisionError):return {}

def snapshot():
    state=Path(os.environ['STATE_DIRECTORY'])
    rows=[]
    with LOCK:
        for name in ('events.previous','events.jsonl'):
            path=state/name
            if not path.exists() or path.is_symlink() or not path.is_file():
                continue
            with path.open('rb') as f:
                for line in f.read(LIMIT+256).splitlines():
                    try:
                        t,k,c=json.loads(line)
                        if type(t)==int and type(c)==int and isinstance(k,str) and k in EVENTS:
                            rows.append([t,k,c])
                    except (ValueError,TypeError):
                        continue
    usage=resource.getrusage(resource.RUSAGE_SELF)
    rss=int(Path('/proc/self/statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')
    return dict(plan=edition.current().name,alerts=alerts.status(),bot=bot.STATE,enabled=sorted(edition.current().features),
                rss_mib=round(rss/1048576,1),cpu_seconds=round(usage.ru_utime+usage.ru_stime,3),
                peak_mib=round(usage.ru_maxrss/1024,1),sample_time=time.monotonic(),budget=budget(),
                uptime=int(time.monotonic()-START),disk_free_mib=shutil.disk_usage(state).free//1048576,
                events=list(reversed(rows[-60:])))
