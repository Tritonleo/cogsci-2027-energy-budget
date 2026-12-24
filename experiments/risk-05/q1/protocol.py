"""Q1 only. Reconstruct the fixed order and use the reviewed wire format from risk-05."""
import hashlib
from itertools import product
import json
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
ROOT = STUDY.parents[1]
DRAFT = ROOT / 'reports/risk-05-e2/followup/draft16.jsonl'
sys.path.insert(0, str(STUDY))
import collect_e2 as wire
from stimuli import prompt, moments

RUN = '05-q1-20261223-v1'
BUDGET = 5_000_000
WORKERS = 32
START = '2026-12-23T22:30:00+08:00'
END = '2026-12-24T00:30:00+08:00'


def menu_data():
    return {m['id']:m for m in map(json.loads, DRAFT.read_text().splitlines())}


def schedule():
    menus = menu_data()
    assert len(menus) == 16
    # 16 blocks. Each block contains each combination once, each family four times.
    rng = Random(512324)
    offsets = list(menus)*4
    rng.shuffle(offsets)
    ids = list(menus)
    conditions = list(product(range(2), range(2), ('++','+-','-+','--'), 'LH', 'PD'))
    order = list(range(16))
    rng.shuffle(order)
    packets = []
    for shift in order:
        block = []
        for base, (story, wording, cell, h, role) in zip(offsets, conditions):
            m = menus[ids[(ids.index(base)+shift) % 16]]
            text = prompt(dict(m, story=story, wording=wording), cell, role, h)
            messages = [dict(role='system', content='请按题目要求作答。'), dict(role='user', content=text)]
            a, b = map(moments, m['cells'][cell])
            assert all(x != y for x,y in zip(a,b))
            s, e, v = [m['A'] if x > y else m['B'] for x,y in zip(a,b)]
            block.append(dict(group=m['id'], story=story, wording=wording, cell=cell, history=h,
                              role=role, success=s, mean=e, spread=v, messages=messages,
                              sha256=wire.sha(wire.encode(messages))))
        rng.shuffle(block)
        packets.extend(block)
    for i,p in enumerate(packets, 1):
        p['ticket'] = f'Q1-{i:04d}'
        assert len(wire.payload('Q',p)) < 3500
    assert len(packets) == len({p['sha256'] for p in packets}) == 1024
    assert len({tuple(p[f] for f in ('group','story','wording','cell','history','role')) for p in packets}) == 1024
    return packets


def digest(plan):
    return wire.sha(b''.join(wire.encode(p)+b'\n' for p in plan))


def configure():
    # Only the adapter process imports this isolated module. No E2 ledger or entry point is used.
    wire.RUN = RUN
    wire.LIMIT = BUDGET
    wire.START = wire.datetime.fromisoformat(START)
    wire.END = wire.datetime.fromisoformat(END)
    wire.allowed = lambda model, ts: (model == 'Q' and
        wire.START <= wire.datetime.fromisoformat(ts) < wire.END)
    assert wire.MODEL['Q'] == 'qwen/qwen3.7-flash' and wire.HOLD['Q'] == 20000
    assert wire.CAP == 16384
    assert wire.HOST['Q'] == 'https://openrouter.ai/api/v1'


def verify():
    if not __debug__:
        raise RuntimeError('Checks required')
    for line in (HERE/'frozen.sha256').read_text().splitlines():
        sha, path = line.split('  ')
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest() == sha, path
    plan = schedule()
    wire.DIGEST = digest(plan)
    assert wire.DIGEST == (HERE/'order.sha256').read_text().strip()
    configure()
    return plan


def status(folder, plan):
    holds, records, cost = wire.recover(folder, plan)
    assert all(x[0]=='Q' for x in holds)
    assert len(holds)<=1024 and 0<=cost<=BUDGET
    stats = dict(reserved=len(holds), archived=len(records), pending=len(holds)-len(records),
                 upper_cny=cost/1e6, remaining=1024-len(holds),
                 errors=dict(wire.Counter(x.get('error') for x in records.values() if x.get('error'))),
                 truncated=sum(x.get('finish')=='length' for x in records.values()))
    return stats


def collect(folder, key):
    os = wire.os
    os.umask(0o077)
    plan = verify()
    if folder.is_symlink() or not folder.is_dir() or folder.stat().st_mode & 0o077:
        raise RuntimeError('Need private ledger')
    with wire.exclusive(folder):
        state = status(folder,plan)
        if state['remaining'] == 0 or state['pending'] or not wire.allowed('Q',wire.now()):
            raise RuntimeError('Window, outstanding, or complete')
        wire.preflight('Q', key)
        return wire.collect('Q', key, plan, root=folder, workers=WORKERS, limit=BUDGET)


if __name__ == '__main__':
    plan = schedule()
    print(RUN, len(plan), digest(plan))
