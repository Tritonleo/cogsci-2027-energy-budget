"""Isolated local stream audit. Only release choices, status and aggregate prices."""
from collections import Counter
from datetime import datetime
from decimal import Decimal
import csv, gzip, hashlib, json, os, sys
from pathlib import Path
root=Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root/'experiments/risk-05/q3b0'))
from score_b0 import outputs, normalize
from protocol import verify, status, BUDGET, wire, RUN
data=Path(sys.argv[1]).resolve()
assert data.name=='data'
folder=data.parent
out=Path(sys.argv[2]).resolve()
os.umask(0o077)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
plan=verify()
with wire.exclusive(data):
    s=status(data,plan)
    assert s['reserved']==s['archived']==192 and not s['pending']
    events=wire.read(data/'events.jsonl')
    assert events[-1]['kind']=='end' and events[-1]['archived']==192
    assert events[-1]['spent_micro']<=BUDGET
    assert all(x['digest']==wire.DIGEST for x in events if x['kind']=='start')
    holds,answers,cost=wire.recover(data,plan)
    assert cost==events[-1]['spent_micro']
    # Seal before deriving any performance measure.
    paths=sorted(p for p in data.iterdir() if p.name!='run.tmp')
    assert all(not p.is_symlink() and p.is_file() for p in paths)
    manifest=''.join(f'{sha(p)}  data/{p.name}\n' for p in paths)
    manifest_file=folder/'archive-Q3B0.sha256'
    if not manifest_file.exists():
        with manifest_file.open('x') as f:f.write(manifest)
    assert manifest_file.read_text()==manifest
    end_by_file=Counter()
    for r in wire.read(data/'Q-answers.jsonl'):
        fn=r['frame']
        assert fn==f"Q-frames-{(int(r['ticket'][3:])-1)//32:02d}.gz"
        assert r['offset']==end_by_file[fn]
        end_by_file[fn]+=r['size']
    assert all((data/f).stat().st_size==n for f,n in end_by_file.items())
    assert len(end_by_file)==6
    ids=set()
    known=Decimal(0)
    qstats=Counter()
    counts=Counter()
    rows=[]
    running=[]
    for pkt in plan:
        k=('Q',pkt['ticket'])
        r=answers[k]
        h=holds[k]
        assert wire.allowed('Q',h['utc']) and wire.allowed('Q',r['begin']) and r['sent']
        assert h['utc']<=r['begin']<=r['end']
        running.append((datetime.fromisoformat(h['utc']),1,wire.HOLD['Q']))
        running.append((datetime.fromisoformat(r['end']),0,r['micro_cny']-wire.HOLD['Q']))
        with (data/r['frame']).open('rb') as f:
            f.seek(r['offset'])
            raw=gzip.decompress(f.read(r['size']))
        assert wire.sha(raw)==r['raw_sha256']
        result='error'
        if r.get('error'):
            if r['error']=='redacted':
                assert not raw
                result='redacted'
            assert r['micro_cny']==wire.HOLD['Q']
            qstats['unknown']+=1
        else:
            replay={}
            wire.parse('Q',replay,raw)
            assert all(r[k]==v for k,v in replay.items())
            assert r['http']==200 and r['done'] and r['providers']==['Alibaba']
            assert r['models']==['qwen/qwen3.7-flash'] and r['micro_cny']==wire.settle('Q',r)
            assert len(r['response_ids'])==1 and not ids.intersection(r['response_ids'])
            ids.update(r['response_ids'])
            known+=Decimal(str(r['usage']['cost']))
            qstats['completion_tokens']+=r['usage']['completion_tokens']
            qstats['prompt_tokens']+=r['usage']['prompt_tokens']
            qstats['reasoning_texts']+=int(bool(r['reasoning']))
            result='length' if r['finish']=='length' else r['answer'].strip()
            if r['finish']!='length' and not normalize(pkt,result):result='format'
        counts[result if not normalize(pkt,result) else 'valid']+=1
        rows.append([pkt['ticket'],pkt['sha256'],result])
    # The replayed balance is a lower bound on transient reservations (release at response).
    total=peak=0
    for _,_,x in sorted(running):
        total+=x
        peak=max(total,peak)
    assert total==cost and peak<=BUDGET
    assert manifest==''.join(f'{sha(p)}  data/{p.name}\n' for p in paths)
    billing=dict(run=RUN,model='qwen/qwen3.7-flash',provider='Alibaba',start=events[0]['utc'],
              end=events[-1]['utc'],segments=sum(e['kind']=='start' for e in events),
              count=len(rows),distinct_checked=len(ids),status=counts,
              usage=qstats,known_usd=str(known),reference_cny=float(known*Decimal('7.1782')/Decimal('1.0707')),
              unknown_hold_cny=qstats['unknown']*.02,upper_cny=cost/1e6,
              max_cny=BUDGET/1e6,files=len(paths),order=wire.DIGEST)
    out.mkdir(parents=True,exist_ok=True)
    with (out/'choices.csv').open('x',newline='',encoding='utf-8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['ticket','sha256','result'])
        w.writerows(rows)
    with (out/'billing.json').open('x') as f:
        json.dump(billing,f,indent=2,ensure_ascii=False)
        f.write('\n')
    print(json.dumps(billing,ensure_ascii=False))
