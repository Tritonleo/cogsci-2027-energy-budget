"""Q3A only. Reconstruct the fixed order and use the reviewed wire format from risk-05."""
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

RUN = '05-q3a-20261223-v1'
BUDGET = 1_000_000
WORKERS = 32
START = '2026-12-23T23:42:00+08:00'
END = '2026-12-24T01:42:00+08:00'


sys.path.insert(0, str(STUDY/'q3-proposal'))
import design

def schedule():
    rows=list(design.coding())
    assert len(rows)==288 and all(q['phase']=='A' for q in rows)
    blob=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows).encode()
    assert hashlib.sha256(blob).hexdigest()=='82b94999b9c21ec60da9302f50d1765ae9db4bf2f470c8b1539eddee09c2700e'
    blocks=[[] for _ in range(6)]
    rng=Random(512332)
    # Latin rotation: six presentations of each stem, once per block.
    sources=['self','random','forced']
    order=list(range(6))
    rng.shuffle(order)
    for j,s in enumerate(sources):
        stems=sorted({p['group'] for p in rows if p['source']==s})
        rng.shuffle(stems)
        assert len(stems)==16
        for i,g in enumerate(stems):
            six=[q for q in rows if q['group']==g and q['source']==s]
            assert len(six)==6 and len({p['text'].split('？')[0] for p in six})==1
            for b,block in enumerate(blocks):
                v=order[(b+i+16*j)%6]
                block.append(dict(six[v],version=v+1))
    packets=[]
    for b,block in enumerate(blocks,1):
        assert wire.Counter(x['version'] for x in block)==dict.fromkeys(range(1,7),8)
        rng.shuffle(block)
        for p in block:
            messages=[dict(role='system',content='请按题目要求作答。'),dict(role='user',content=p.pop('text'))]
            p.update(block=b,ticket=f'3A-{len(packets)+1:04d}',messages=messages,sha256=wire.sha(wire.encode(messages)))
            assert len(wire.payload('Q',p))<4096
            packets.append(p)
    assert len(packets)==len({p['sha256'] for p in packets})==288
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
    assert len(holds)<=288 and 0<=cost<=BUDGET
    stats = dict(reserved=len(holds), archived=len(records), pending=len(holds)-len(records),
                 upper_cny=cost/1e6, remaining=288-len(holds),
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
