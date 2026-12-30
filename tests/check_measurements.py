"""Recompute the before/after table from published samples, entirely offline."""
import hashlib
import itertools
import json
import random
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
LABELS = ('before', 'new')
MODES = ('pvn-warm', 'pvn-mirror')
N = 250_000_000


def require(ok, message):
    if not ok:
        raise ValueError(message)


def data_digest():
    generator = random.Random(741013)
    digest = hashlib.sha256()
    for pos in range(0, N, 262144):
        digest.update(generator.randbytes(min(N - pos, 262144)))
    return digest.hexdigest()


def validate(rows, bundles):
    payload = data_digest()
    remaining = set(itertools.product(MODES, LABELS, (1, 2, 3)))
    for row in rows:
        mode, label, trial = key = row['profile'], row['label'], row['trial']
        require(key in remaining, f'Duplicate or unexpected sample {key}')
        remaining.remove(key)
        require(row['bundle'] == bundles[label], f'Bundle mismatch {key}')
        require(row['bytesPerDirection'] == N and row['sha256'] == payload, f'Payload mismatch {key}')
        require(row['targetMBps'] == 50 and row['ingressQuota'] == '20000 100000', f'Limits {key}')
        require(len(row['rttMs']) == 7 and row['samples'] > 1, f'Sampling {key}')
        require(row['availability'] and all(s and s[2] == 0 for s in row['availability']), f'Continuity {key}')
        require(abs(sum(row['cpuPctCore'].values()) - row['sumCPU']) < .001, f'CPU {key}')
        require(abs(2 * N / 1e6 / row['seconds'] - row['rateMBps']) < .002, f'Speed {key}')
        row['entryCPU'] = row['cpuPctCore']['entry']
        row['coreSecondsPerGB'] = row['sumCPU'] / 100 * row['seconds'] / (2 * N / 1e9)
        row['trafficRatio'] = row['entryInterfaceBytes'] / (2 * N)
        row['medianRttMs'] = median(row['rttMs'])
        if any(s != [1, 0, 0] for s in row['availability']):
            print('Observed state change', mode, label, trial, row['availability'])
    require(not remaining, f'Missing rows {remaining}')


def main():
    rows = json.loads((ROOT / 'measurements.json').read_bytes())['runs']
    bundles = {'before': 'fb8c58b1c7d9b62e1f099ff1b5f5e7629887d55b1750f09538cb4c77221df80b',
               'new': 'aacaec1663c6f8c3d0798cf4a2c56afa6a09d70afa82f097fcfe2012135d7d66'}
    validate(rows, bundles)
    print(len(rows), 'runs,', len(rows) * 2 * N, 'payload bytes')
    for mode in MODES:
        print(mode, 'before, new, change')
        for metric in ('rateMBps', 'upMBps', 'downMBps', 'sumSampledRssMiB', 'entryRssMiB',
                       'sumCPU', 'entryCPU', 'coreSecondsPerGB', 'trafficRatio', 'medianRttMs'):
            a, b = [median(r[metric] for r in rows if r['profile'] == mode and r['label'] == label)
                    for label in LABELS]
            print(f'{metric:<20} {a:8.3f} {b:8.3f} {b / a - 1:+7.2%}')


if __name__ == '__main__':
    main()
