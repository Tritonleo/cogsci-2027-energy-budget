"""Only the preliminary factual checks. Independent of Q3B choices."""
from collections import Counter,defaultdict
from protocol import schedule
from score import summarize
S=('self','random','forced')
K=('source','available','control','repeat')

def outputs(p):
    return ('本人','抽签','设备限制') if p['kind']=='source' else ('能','不能')

def normalize(p,y):
    y=y.strip()
    if y.endswith('。'):y=y[:-1]
    return y if y in outputs(p) else ''

def scores(answers):
    plan=schedule()
    assert set(answers)=={p['ticket'] for p in plan}
    counts=defaultdict(Counter)
    cells={}
    for p in plan:
        raw=answers[p['ticket']]
        y=normalize(p,raw)
        g,s,k=p['group'],p['source'],p['kind']
        part=counts[s+'_'+k]
        part.update(total=1,valid=int(bool(y)),ok=int(y==p['correct']),
                    strict=int(raw==p['correct']),strict_valid=int(raw in outputs(p)))
        cells[g,s,k]=y
    assert len(counts)==12 and all(c['total']==16 for c in counts.values())
    bounds={}
    for g in sorted({x[0] for x in cells}):
        def rate(s,k,target):
            y=cells[g,s,k]
            return (int(y==target),)*2 if y else (0,1)
        def diff(k,t,s):
            a,b=rate('random',k,t)
            c,d=rate(s,k,t)
            return a-d,b-c
        bounds[g]=dict(control_false_yes=diff('control','能','forced'),
                       available_false_no=diff('available','不能','self'),
                       repeat_false_yes=diff('repeat','能','forced'))
    assert len(bounds)==16
    stats={k:summarize([x[k] for x in bounds.values()]) for k in next(iter(bounds.values()))}
    failed=[s+'_'+k for s in S for k in K[:3] if counts[s+'_'+k]['ok']<14]
    return dict(gate=not failed,failed=failed,counts=dict(sorted(counts.items())),
                groups=bounds,contrasts=stats)
