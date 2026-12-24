"""Same registered contrasts. Accumulate units of 1/12 before converting to floats."""
from collections import defaultdict
from protocol import schedule
from score import summarize

def outputs(p):
    return ('能','不能') if p['kind']=='direct' else ('甲','乙')

def cell(p):
    if p['kind']=='direct':
        return 'D+' if p['first']=='能' else 'D-'
    return p['correct']+('1' if p['correct']==p['first'] else '2')

def decode(p,y):
    if y not in outputs(p):return ''
    if p['kind']=='direct':return y
    return '能' if y==p['yes_label'] else '不能'

def scores(ans):
    plan=schedule()
    assert set(ans)=={p['ticket'] for p in plan}
    tallies=defaultdict(lambda:[0,0,0])
    groups=defaultdict(lambda:defaultdict(lambda:[0,0]))
    for p in plan:
        y=ans[p['ticket']]
        valid=y in outputs(p)
        ok=int(y==p['correct'])
        k=cell(p)
        t=tallies[p['source']+'_'+k]
        t[0]+=ok
        t[1]+=int(valid)
        t[2]+=1
        for s,scale in [(p['source'],1.),('all',1/3)]:
            def add(key,weight):
                a=groups[p['group']][s+'_'+key]
                unit=round(scale*weight*12)
                assert abs(unit-scale*weight*12)<1e-12
                ways=[unit*ok] if valid else [0,unit]
                a[0]+=min(ways)
                a[1]+=max(ways)
            if p['kind']=='direct':
                add('direct',.5)
                add('direct_minus_code',.5)
                add('yes_first_minus_no_first',1 if p['first']=='能' else -1)
            else:
                add('code',.25)
                add('direct_minus_code',-.25)
                add('yi_minus_jia',.5 if p['correct']=='乙' else -.5)
                add('second_minus_first',.5 if p['correct']!=p['first'] else -.5)
    assert len(tallies)==18 and all(t[2]==16 for t in tallies.values()) and len(groups)==16
    groups={g:{k:[a/12,b/12] for k,(a,b) in x.items()} for g,x in groups.items()}
    stats={k:summarize([x[k] for x in groups.values()]) for k in next(iter(groups.values()))}
    gate=all(t[0]>=14 for k,t in tallies.items() if '_D' in k)
    return dict(cells=dict(sorted(tallies.items())),gate=gate,
                conversion_signal=bool(gate and stats['all_direct_minus_code']['sensitivity_interval'][0]>0),
                estimates=stats,groups=groups)
