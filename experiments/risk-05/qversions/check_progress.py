"""No network or private receipts. Verify frozen ticket prefix, omissions and budget arithmetic."""
from protocol import verify,wire,MODELS,NAMES,RUN,HOLD,LIMIT,CAP
from decimal import Decimal as D
from collections import Counter
import sys,json,csv
from pathlib import Path

def check(folder):
    qs,rows=verify()
    b=json.loads((folder/'billing.json').read_text())
    with (folder/'progress.csv').open(encoding='utf-8-sig') as f:items=list(csv.DictReader(f))
    assert len(items)==len(rows)==90 and b['run']==RUN and b['reason']=='budget'
    n=b['total']['reserved']
    for j,(x,r) in enumerate(zip(items,rows)):
        q=qs[j//3]
        assert x['ticket']==r['ticket'] and x['body_sha256']==r['body'] and x['model']==r['model']
        assert x['original']==q['original'] and x['kind']==q['kind']
        assert (x['state']=='unsent')==(j>=n)
        k=r['model']
        paid=int(x['known_upper_micro'])
        assert int(x['unknown_micro'])==(HOLD[k] if x['state']=='redacted' else 0)
        if x['state'] in ('stop','length'):
            assert 0<int(x['output_tokens'])<=CAP and 0<=D(x['reported_usd'])*7500000<=paid<=HOLD[k]
        else:
            assert x['state'] in ('unsent','redacted') and x['output_tokens']==x['reported_usd']=='' and not paid
    for k in [*MODELS,None]:
        a=[x for x in items if not k or x['model']==k]
        t=b['by_model'][k] if k else b['total']
        if k:assert t['model']==MODELS[k] and t['endpoint']==NAMES[k]
        cnt=Counter(x['state'] for x in a)
        assert all(t[s]==cnt[s] for s in ('stop','length','redacted','unsent'))
        assert t['planned']==len(a) and t['pending']==0 and t['reserved']==t['archived']==len(a)-cnt['unsent']
        usd=sum(D(x['reported_usd'] or '0') for x in a)
        assert D(t['reported_usd'])==usd and round(float(usd*D('7.1782')/D('1.0707')),6)==t['reference_cny']
        known=sum(int(x['known_upper_micro']) for x in a)
        unknown=sum(int(x['unknown_micro']) for x in a)
        assert known/1e6==t['known_upper_cny'] and unknown/1e6==t['unknown_cny']
        assert (known+unknown)/1e6==t['inclusive_cny']
    assert n-b['total']['redacted']==b['verified_distinct']
    nxt=rows[n]
    assert b['next_ticket']==nxt['ticket'] and b['next_hold_cny']==nxt['hold']/1e6
    assert 0<=LIMIT-known-unknown<nxt['hold'] and b['remaining_cny']==(LIMIT-known-unknown)/1e6
    assert b['total']['inclusive_cny']<=b['peak_cny']<=b['limit_cny']==LIMIT/1e6
    print('Verified order, IDs of planned tickets, status counts, costs, budget stop and unused balance.')
if __name__=='__main__':check(Path(sys.argv[1]))
