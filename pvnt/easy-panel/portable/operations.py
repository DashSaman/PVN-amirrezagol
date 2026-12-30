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
                rss_mib=round(rss/1048576,1),cpu_seconds=round(usage.ru_utime+usage.ru_stime,2),
                uptime=int(time.monotonic()-START),disk_free_mib=shutil.disk_usage(state).free//1048576,
                events=list(reversed(rows[-60:])))
