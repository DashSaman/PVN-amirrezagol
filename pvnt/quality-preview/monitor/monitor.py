"""Read-only local view of the existing PVNT status forwards. No stored secrets."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import threading
import time

ROOT = Path(__file__).resolve().parent
PORT = 32114
SOURCES = ((32112, '/state'), (32109, '/state'), (32103, '/status'))
ASSETS = {'/': ('index.html', 'text/html'), '/app.css': ('app.css', 'text/css'),
          '/app.js': ('app.js', 'text/javascript'), '/lab.json': ('lab.json', 'application/json')}
LOCK = threading.Lock()
CACHE = None
STAMP = 0.0
POOL = ThreadPoolExecutor(max_workers=3)
layout = ROOT / 'nodes.local.json'
if not layout.exists():
    layout = ROOT / 'nodes.example.json'
NODES = json.loads(layout.read_text(encoding='utf-8-sig'))


def num(v):
    return v if type(v) in (float, int) and math.isfinite(v) and v >= 0 else None


def normalize(data, port, now_ms):
    studio = port != 32103
    groups = []
    for row in (data['routes'] if studio else data)[:12]:
        country = row.get('id')
        if country not in ('DE', 'US', 'FI', 'TR') or (studio and country != 'DE'):
            continue
        paths = []
        for p in row['paths'][:32]:
            ident = p['id']
            if ident not in NODES or not NODES[ident][0].startswith(country):
                continue
            age = num(p.get('age') if studio else now_ms - p.get('probe_observed_at_ms', 0))
            samples = num(p.get('samples' if studio else 'probe_samples'))
            ok = bool(p.get('state') == 'healthy' and samples and age is not None and age <= 6000
                      and not p.get('draining') and not p.get('consecutive_failures'))
            if studio:
                ok = ok and num(p.get('score')) is not None
            row_metrics = [num(p.get(k)) for k in (('rtt','jitter','p95','loss') if studio else
                           ('probe_rtt_ms','probe_jitter_ms','probe_p95_ms','probe_failure_ratio'))]
            if any(v is None for v in row_metrics):
                ok = False
            paths.append(dict(id=ident, node=NODES[ident][0], label=NODES[ident][1], ok=ok, age=age, samples=samples,
                              rtt=row_metrics[0], jitter=row_metrics[1], p95=row_metrics[2], fail=row_metrics[3],
                              tcp=num(p.get('tcp_rtt_ms')), tcpJitter=num(p.get('tcp_jitter_ms')),
                              score=num(p.get('score')) if studio and ok else None,
                              state=p['state'] if p.get('state') in ('down','degraded','recovering','healthy') else 'unknown'))
        if not paths:
            continue
        active = next((p for p in paths if p['id']==row.get('active') and p['ok']), None)
        ready = sorted((p for p in paths if p['ok'] and p['score'] is not None), key=lambda p:p['score'])
        lead = active or next(iter(ready), None)
        backup = next((p for p in ready if lead and p['node'] != lead['node']), None)
        groups.append(dict(id=country, port=port, active=active['id'] if active else None, paths=paths,
                           backup=backup['id'] if backup else None, switches=num(row.get('switches')),
                           connections=num(row.get('connections')), opened=num(row.get('opened')),
                           cpu=num(data.get('cpu')) if studio else None, ram=num(data.get('ram')) if studio else None,
                           host=num(data.get('host')) if studio else None))
    return groups


def read_source(spec):
    port, path = spec
    conn = HTTPConnection('127.0.0.1', port, timeout=1.8)
    try:
        conn.request('GET', path, headers={'Connection':'close','Accept':'application/json'})
        r = conn.getresponse()
        if r.status != 200:
            return []
        raw = r.read(524289)
        if len(raw) > 524288:
            return []
        return normalize(json.loads(raw), port, int(time.time()*1000))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError, IndexError):
        return []
    except Exception:
        # Never reflect upstream error text, body, or credentials into the UI.
        return []
    finally:
        conn.close()


def current():
    global STAMP, CACHE
    with LOCK:
        if CACHE is not None and time.monotonic() - STAMP < 2:
            return CACHE
        rows = list(POOL.map(read_source, SOURCES))
        CACHE = json.dumps(dict(groups=[g for src in rows for g in src],
                                missing=[s[0] for s,res in zip(SOURCES,rows) if not res],
                                at=int(time.time()*1000)), allow_nan=False).encode()
        STAMP = time.monotonic()
        return CACHE


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.headers.get('Host') != f'127.0.0.1:{PORT}' or self.headers.get('Sec-Fetch-Site') not in (None, 'none', 'same-origin'):
            return self.send_error(403)
        if self.path == '/summary':
            body, kind = current(), 'application/json'
        elif self.path in ASSETS:
            name, kind = ASSETS[self.path]
            try:
                body = (ROOT / name).read_bytes()
            except OSError:
                return self.send_error(404)
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Content-Security-Policy', "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', PORT), Handler) as httpd:
        httpd.serve_forever(poll_interval=2)
