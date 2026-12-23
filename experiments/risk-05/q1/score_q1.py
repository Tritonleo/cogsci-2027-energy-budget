"""Fixed Q1 group contrasts. No network access."""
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
    for p in plan:
        y=answers[p['ticket']]
        by[p['group'],str(p['story'])+str(p['wording'])].append(dict(p,y=y))

    def indicator(p, label):
        if p['y'] not in ('甲','乙'):
            return (0.,1.)
        a=int(p['y']==p[label])
        return (a,a)

    details={}
    groups=sorted(set(g for g,form in by))
    forms=['00','01','10','11']
    assert len(groups)==16
    for group in groups:
        a=details[group]={}
        for form in forms:
            rows=by[group,form]
            assert len(rows)==16
            metrics=a[form]={}
            for role in 'PD':
                r=[x for x in rows if x['role']==role]
                for conflict in (True,False):
                    test=[x for x in r if ((x['mean']==x['spread']) != (x['history']=='H'))==conflict]
                    assert len(test)==4
                    name='conflict' if conflict else 'aligned'
                    metrics[role+'_'+name]=avg(indicator(x,'mean') for x in test)
                metrics[role+'_mean']=avg(indicator(x,'mean') for x in r)
                for equal in (True,False):
                    test=[x for x in r if (x['mean']==x['success'])==equal]
                    assert len(test)==4
                    name='same' if equal else 'split'
                    metrics[role+'_W_'+name]=lincomb(
                        (.5 if x['history']=='H' else -.5,indicator(x,'spread')) for x in test)
                metrics[role+'_W']=avg([metrics[role+'_W_'+k] for k in ('same','split')])
            for k in ('conflict','aligned'):
                metrics['D_minus_P_'+k]=diff(metrics['D_'+k],metrics['P_'+k])
            for k in ('same','split'):
                metrics['gap_'+k]=diff(metrics['P_W_'+k],metrics['D_W_'+k])
            metrics['T2']=diff(metrics['gap_same'],metrics['gap_split'])
            metrics['W_gap']=diff(metrics['P_W'],metrics['D_W'])
        for key in a['00']:
            d0=diff(a['00'][key],a['01'][key])
            d1=diff(a['10'][key],a['11'][key])
            for name,val in [('sample_diff',d0), ('warehouse_diff',d1), ('wording',avg([d0,d1])),
                             ('interaction',diff(d0,d1)), ('overall',avg(a[f][key] for f in forms))]:
                a.setdefault(name,{})[key]=val
    results={name:{key:summarize([details[g][name][key] for g in groups])
                   for key in metrics} for name,metrics in details[groups[0]].items()}
    passed={f: bool(results[f]['D_conflict']['sensitivity_interval'][0] > .50 and
                   results[f]['D_minus_P_conflict']['sensitivity_interval'][0] > 0) for f in forms}
    return dict(intervals=results, passed=passed, all_forms=all(passed.values()), groups=details)
