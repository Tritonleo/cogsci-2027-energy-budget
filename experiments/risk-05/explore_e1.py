"""Post-registration descriptive audit. Counts exact numerical mentions and matched changes."""
from analyze_e1 import OUT,write,table
import experiment1 as e
import collect_e1 as c
from collections import Counter,defaultdict
from statistics import mean
import re,json,math
from decimal import Decimal, ROUND_HALF_UP
def has(s,v):
    # Written numbers only. Targets rounded half-up to .01. Match written numbers within .005.
    val=Decimal(str(float(v))).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    return any(abs(x-val)<Decimal('.005') for x in s)

def summarize(k,plan):
    ans={r['ticket']:r for r in c.read(c.RAW/f'{k}-answers.jsonl')}
    stats=defaultdict(Counter);matches=defaultdict(Counter);d={};marked=[];conflicts=defaultdict(set)
    lengths=defaultdict(list)
    for t,q in plan.items():
        r=ans[t];y=e.classify(r);s=r['reasoning']
        L=r['usage']['completion_tokens']
        lengths[q['module']].append(L)
        if q['module']!='core':continue
        role,source,cond,h,cell,mid=(q[i] for i in ('role','source','condition','history','cell','menu'))
        info=e.predict(q);facts=e.data(q)
        hi=info['success']
        label=int(y==hi) if y in ('甲','乙') else None
        d[(mid,cell,h,source,cond,role)]=(t,label)
        if cond!='F':continue
        # Verify the deterministic equivalence of the two mean predictors.
        assert info['mean']==min(facts,key=lambda a:sum(p*v for p,v in facts[a][2] if v<min(u for u in facts[a][0][-1] if u)))
        g=stats[role+'_'+source]
        g['total']+=1
        if label is not None:g['valid']+=1;g['mean']+=int(label==0)
        if info['gini']!=info['variance']:conflicts['gini'].add(mid+cell)
        if info['relative']!=info['variance']:conflicts['relative'].add(mid+cell)
        nums=set(Decimal(x) for x in re.findall(r'(?<![0-9])([0-9]{1,7}(?:\.[0-9]{1,12})?)(?![0-9])',re.sub(r'(?<=\d),(?=\d{3}(?:[.\s]|$))','',s).replace('，',' ')))
        ev=all(has(nums,facts[b][0][1]) for b in '甲乙')
        var=all(has(nums,facts[b][0][2]) for b in '甲乙')
        sd=all(has(nums,math.sqrt(facts[b][0][2])) for b in '甲乙')
        both=var or sd
        g['means_written']+=int(ev);g['variances_written']+=int(var);g['sd_written']+=int(sd)
        g['spreads_written']+=int(both)
        match=int(info['variance']==y) if label is not None else None
        if label is not None:
            g['explicit_n' if both else 'other_n']+=1
            g['explicit_match' if both else 'other_match']+=match
        marked.append(dict(ticket=t,id=q['id'],both_means=ev,both_variances=var,both_sd=sd,match_variance=match,match_mean=None if label is None else 1-label))
    for (mid,cell,h,src,cond,role),(t,value) in d.items():
        def pair(name,two):
            a,b=value,two[1]
            matches[name]['missing' if None in [a,b] else str(a)+str(b)]+=1
        if role=='P':
            pair('PD_'+src+'_'+cond+'_'+h,d[mid,cell,h,src,cond,'D'])
        if h=='L':
            pair('LH_'+src+'_'+cond+'_'+role,d[mid,cell,'H',src,cond,role])
        if src=='free':
            pair('FR_'+cond+'_'+role+'_'+h,d[mid,cell,h,'random',cond,role])
    patterns=Counter()
    for mid in sorted({q['menu'] for q in plan.values()}):
        pattern=[d[mid,cell,h,'free','F','D'][1] for h in 'LH' for cell in 'CR']
        patterns[''.join(str(y) if y!=None else '?' for y in pattern)]+=1
    table(OUT/f'{k}-text-audit.csv',marked)
    return dict(patterns_LC_LR_HC_HR=patterns,numeric=stats,pairs=matches,conflict_overlap=len(conflicts['relative'] & conflicts['gini']),
                mean_completion={x:mean(z) for x,z in lengths.items()})
if __name__=='__main__':
    plan=e.schedule()
    write(OUT/'exploratory.json',{k:summarize(k,plan) for k in ('DS','Q')})
