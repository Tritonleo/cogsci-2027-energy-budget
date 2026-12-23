"""Q3B preliminary checks only. Reconstruct the fixed order and use the reviewed wire format from risk-05."""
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

RUN = '05-q3b0-20261224-v1'
BUDGET = 1_000_000
WORKERS = 32
START = '2026-12-24T01:56:00+08:00'
END = '2026-12-24T03:56:00+08:00'


sys.path.insert(0,str(STUDY/'q3b-review'))
import checks

def schedule():
    rows=checks.build()
    blob=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows).encode()
    assert hashlib.sha256(blob).hexdigest()=='f611b134faf4f4381c133d7a3047159760391270fb511d46085ce6c0d27cbed5'
    assert len(rows)==192 and wire.Counter(x['kind'] for x in rows)==dict.fromkeys(('control','available','source','repeat'),48)
    index={(q['group'],q['source'],q['kind']):q for q in rows}
    rng=Random(512340)
    blocks=[[] for _ in range(4)]
    for s in ('self','random','forced'):
        gs=sorted({q['group'] for q in rows if q['source']==s})
        rng.shuffle(gs)
        for i,g in enumerate(gs):
            k=i%2
            blocks[k].append(index[g,s,'control'])
            blocks[k+2].append(index[g,s,'repeat'])
            other=['source','available'][::(1 if (i//2)%2 else -1)]
            blocks[1-k].append(index[g,s,other[0]])
            blocks[3-k].append(index[g,s,other[1]])
    first={}
    packets=[]
    for b,block in enumerate(blocks,1):
        assert len(block)==len({(p['group'],p['source']) for p in block})==48
        rng.shuffle(block)
        for p in block:
            text=p.pop('text')
            msg=[dict(role='system',content='请按题目要求作答。'),dict(role='user',content=text)]
            p.update(block=b,ticket=f"B0-{len(packets)+1:04d}",messages=msg,sha256=wire.sha(wire.encode(msg)))
            if p['kind']=='repeat':
                p['repeat_of']=first[p['sha256']]
                assert int(p['ticket'][3:])-int(p['repeat_of'][3:])>=49
            else:
                assert p['sha256'] not in first
                first[p['sha256']]=p['ticket']
            assert len(wire.payload('Q',p))<4096
            packets.append(p)
    assert len(first)==144 and len(packets)==192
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
    assert len(holds)<=192 and 0<=cost<=BUDGET
    stats = dict(reserved=len(holds), archived=len(records), pending=len(holds)-len(records),
                 upper_cny=cost/1e6, remaining=192-len(holds),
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
