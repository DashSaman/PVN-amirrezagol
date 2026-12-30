"""Validate the recorded hour and failover test against this exact build."""
import gzip
import hashlib
import json
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / 'reports' / 'scale50'
GB = 1_000_000_000


def need(ok, what):
    if not ok:
        raise ValueError(what)


def digest_file(name):
    return hashlib.sha256(name.read_bytes()).hexdigest()


def read(name):
    return json.loads((DATA / name).read_bytes())


def check_run(doc, build):
    need(doc['bundle'] == build and doc['verified'] is True, 'build and success')
    need(doc['clients'] == 50 and doc['interruptions'] == 0, 'client count or interruption')
    need(doc['delayMs'] == 40, 'lab latency')
    need(abs(doc['MBps'] - doc['bytes'] / doc['seconds'] / 1e6) < .003, 'throughput')


def verify():
    build = digest_file(BASE / 'panel.zip')
    doc = read('hour.json')
    fail = read('switch.json')
    check_run(doc, build)
    check_run(fail, build)
    need(doc['quota'] == '20000 100000' and doc['seconds'] >= 3600, 'quota or duration')
    need(doc['minOpen'] == 50 and doc['perClient'] * 50 == doc['bytes'] == 144 * GB, 'workload')
    need([item['size'] for item in doc['files']] == [GB, 10*GB, 50*GB, 10*GB, GB], 'order')
    with gzip.open(DATA / 'samples.jsonl.gz','rt',encoding='utf-8') as f:
        raw = [json.loads(line) for line in f]
    points = [r for r in raw if 't' in r]
    checkpoints = [r for r in raw if 'open' in r]
    transfers = [r for r in raw if 'result' in r]
    need(len(transfers)==10 and raw[0]['clients']==raw[0]['ready']==50, 'start and phases')
    need(len(points)==doc['samples'] and points[-1]['t'] >= 3590, 'observation span')
    need(len(checkpoints)==doc['statusChecks'] and len(checkpoints)>300, 'status checks')
    need(all(r['open']==50 and r['interrupted']==0 for r in checkpoints), 'open streams')
    need(min(r['readyStreams'] for r in checkpoints)==doc['minReady'], 'standby availability')
    need(all(a['t']<b['t'] and a['bytes']<=b['bytes'] for a,b in zip(points,points[1:])), 'counters')
    need(not doc['entryEvents']['oom_kill'], 'memory failure')
    count=0
    for i, item in enumerate(doc['files']):
        need(item['up']['rangeDigest']==item['down']['rangeDigest'], 'content mismatch')
        need(len(bytes.fromhex(item['up']['rangeDigest']))==32, 'range manifest')
        for d, key in enumerate(('up','down')):
            row=transfers[2*i+d]
            count+=item['size']
            need(row['phase']==f'{i+1}-{key}' and row['done']==count and row['result']==item[key], 'file receipt')
            need(abs(item[key]['MBps']-item['size']/item[key]['seconds']/1e6)<.003, 'file rate')
    need(count==doc['bytes'] and transfers[-1]['elapsed']>=3600, 'transfer duration')
    for role, result in doc['measurements'].items():
        keys=list(points[0]['cpu']) if role=='total' else [role]
        peak=max(sum(row['rss'][k] for k in keys) for row in points)
        pss=max(sum(row['pss'][k] for k in keys) for row in checkpoints)
        cpu=sorted(sum(row['cpu'][k] for k in keys) for row in points)
        need(abs(peak-result['maxRssMiB'])<.01 and abs(pss-result['peakPssMiB'])<.01, 'memory samples')
        need(abs(cpu[math.ceil(.95*len(cpu))-1]-result['p95PctCore'])<.01, 'CPU percentile')
    need(fail['migrations']==100 and fail['backendConnections']==50 and len(fail['events'])==2, 'fault test')
    for run in read('stages.json'):
        need(run['verified'] and run['interruptions']==0 and run['minOpen']==run['clients'], 'pilot')
    print('Verified',build,len(points),'resource samples,',len(checkpoints),'status checks,',
          doc['bytes'],'bytes over',doc['seconds'],'seconds,',fail['migrations'],'fault-test migrations')


if __name__=='__main__':
    verify()
