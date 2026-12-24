"""Q2 only. Reconstruct the fixed order and use the reviewed wire format from risk-05."""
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

RUN = '05-q2-20261223-v1'
BUDGET = 5_000_000
WORKERS = 32
START = '2026-12-23T23:09:00+08:00'
END = '2026-12-24T01:09:00+08:00'


sys.path.insert(0, str(STUDY/'q2-proposal'))
import draft

def schedule():
    ms = {m['id']:m for m in draft.menus()}
    rows = draft.build()
    assert hashlib.sha256(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows).encode()).hexdigest() == 'da7baf3825af322101d206f08b1e765105ac843f4060669cdc0de8eb077b2ab1'
    repeats = {x['text']:x for x in rows if x['kind']=='repeat'}
    buckets = {}
    blocks = [[] for _ in range(8)]
    rng = Random(512328)
    for r in rows:
        if r['kind']=='core':
            buckets.setdefault(tuple(r[k] for k in ('source','history','cell','role')), []).append(r)
    assert len(buckets)==56
    for group in buckets.values():
        early = [r for r in group if r['text'] in repeats]
        later = [r for r in group if r['text'] not in repeats]
        slots = list(range(10))
        rng.shuffle(slots)
        assert len(group)==16 and len(early)<=10
        for r in early:
            i=slots.pop()//2
            blocks[i].append(r)
            blocks[i+3].append(repeats[r['text']])
        slots.extend(range(10,16))
        rng.shuffle(slots)
        for r in later:
            blocks[slots.pop()//2].append(r)
    for s in draft.SOURCES:
        checks = [r for r in rows if r['kind']=='check' and r['source']==s]
        rng.shuffle(checks)
        for i,r in enumerate(checks):
            blocks[i//2].append(r)
    packets, first = [], {}
    for j,block in enumerate(blocks):
        rng.shuffle(block)
        for r in block:
            i = len(packets)+1
            messages=[dict(role='system',content='请按题目要求作答。'),dict(role='user',content=r.pop('text'))]
            sha=wire.sha(wire.encode(messages))
            p=dict(r,block=j+1,ticket=f'Q2-{i:04d}',messages=messages,sha256=sha)
            if r['kind']!='check':
                m=ms[r['group']]
                a,b = map(moments,m['cells'][r['cell']])
                assert all(x!=y for x,y in zip(a,b))
                p['success'],p['mean'],p['spread']=[m['A'] if x>y else m['B'] for x,y in zip(a,b)]
            if r['kind']=='repeat':
                p['repeat_of']=first[sha]
                assert i-int(p['repeat_of'][3:])>128
            else:
                assert sha not in first
                first[sha]=p['ticket']
            assert len(wire.payload('Q',p))<4096
            packets.append(p)
    assert len(packets)==1072 and len(first)==944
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
    assert len(holds)<=1072 and 0<=cost<=BUDGET
    stats = dict(reserved=len(holds), archived=len(records), pending=len(holds)-len(records),
                 upper_cny=cost/1e6, remaining=1072-len(holds),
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
