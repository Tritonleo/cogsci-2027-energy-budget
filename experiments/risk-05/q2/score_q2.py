"""Fixed Q2 group contrasts. No network access."""
from collections import defaultdict
from protocol import schedule
from score import summarize


def lincomb(terms):
    """Coordinates are bounds. All combinations here join disjoint response slots."""
    lo = hi = 0.
    for w, (a,b) in terms:
        lo += min(w*a,w*b)
        hi += max(w*a,w*b)
    return lo, hi


def diff(a,b):
    return lincomb(((1,a),(-1,b)))


def avg(items):
    items=list(items)
    assert items
    return lincomb((1/len(items), x) for x in items)


def scores(answers):
    plan=schedule()
    assert set(answers)==set(p['ticket'] for p in plan)
    by=defaultdict(list)
    checks=defaultdict(int)
    missing=0
    for p in plan:
        y=answers[p['ticket']]
        if p['kind']=='check':
            checks[p['source']]+=int(y==p['correct'])
        elif p['kind']=='core':
            missing+=int(y not in ('甲','乙'))
            by[p['group'],p['role'],p['source'],p['history']].append(
                (0.,1.) if y not in ('甲','乙') else (int(y==p['spread']),)*2)
    assert len(by)==16*14 and all(len(x)==4 for x in by.values())
    groups=sorted({k[0] for k in by})
    details={}
    for g in groups:
        a=details[g]={}
        for r in 'PD':
            a[r+'_none']=avg(by[g,r,'none',''])
            for s in ['self','random','forced']:
                k=r+'_'+s
                for h in 'LH':
                    a[k+'_'+h]=avg(by[g,r,s,h])
                    a[k+'_'+h+'-none']=diff(a[k+'_'+h],a[r+'_none'])
                a[k]=diff(a[k+'_H'],a[k+'_L'])
            for s,t in [('self','random'),('self','forced'),('random','forced')]:
                a[r+'_'+s+'-'+t]=diff(a[r+'_'+s],a[r+'_'+t])
        for k in list(a):
            if k.startswith('P_'):
                a['gap'+k[1:]]=diff(a[k],a['D'+k[1:]])
    results={k:summarize([a[k] for a in details.values()]) for k in a}
    eligible=missing<=17 and len(checks)==3 and min(checks.values())>=14
    main=all(results[k]['sensitivity_interval'][0]>0 for k in ['P_self-random','P_self-forced']) and results['P_self']['mean_bounds'][0]>0
    small=all(max(map(abs,results[k]['sensitivity_interval']))<=.10 for k in ['P_random','P_forced'])
    return dict(missing=missing,checks=dict(checks),eligible=eligible,screen=main if eligible else None,
                negligible=small if eligible else None,results=results,groups=details)
