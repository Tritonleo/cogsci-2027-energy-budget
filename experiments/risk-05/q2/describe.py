"""Summarize valid denominators and directional pairs. Does not load private data."""
import csv,json,sys
from pathlib import Path
from collections import Counter
from statistics import mean

def describe(folder):
    def read(name):
        with (folder/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
    rows=read('items.csv')
    pairs=read('pairs.csv')
    def sub(arr,**filters):
        return [q for q in arr if all(q[k]==v for k,v in filters.items())]
    core=sub(rows,kind='core')
    stats={}
    def choice(items):
        ok=sub(items,valid='1')
        return dict(total=len(items),valid=len(ok),high_var=len(sub(ok,high_var='1')),
            high_mean=len(sub(ok,high_mean='1')),high_success=len(sub(ok,high_success='1')),
            low_mean_high_success=len(sub(ok,high_mean='0',high_success='1')),
            first=sum(p['first']==p['result'] for p in ok),jia=len(sub(ok,result='甲')))
    def shifts(a):
        n=Counter(p['delta'] for p in a)
        return dict(pairs=len(a),valid=len(a)-n[''],plus=n['1'],minus=n['-1'],same=n['0'])
    def effect(items):
        a=[q for q in items if q['history']]
        h,l=[choice(sub(a,history=k)) for k in 'HL']
        def prop(x):
            return x['high_var']/x['valid'] if x['valid'] else None
        w=None if not (h['valid'] and l['valid']) else prop(h)-prop(l)
        return dict(n=len(a),valid=h['valid']+l['valid'],H=prop(h),L=prop(l),W=w)
    for r in 'PD':
        group=stats[r]={}
        rr=sub(core,role=r)
        group['all']=choice(rr)
        group['both']=choice([p for p in rr if p['success']==p['mean']])
        group['split']=choice([p for p in rr if p['success']!=p['mean']])
        for s in ['self','random','forced','none']:
            a=sub(rr,source=s)
            z=group[s]=dict(all=choice(a),repeat=shifts(sub(pairs,comparison='identical',source=s,role=r)))
            if s=='none':continue
            for key in 'HL':
                z[key]=choice(sub(a,history=key))
            z['conflict']=choice(sub(a,conflict='1'))
            z['aligned']=choice(sub(a,conflict='0'))
            z['switch']=shifts(sub(pairs,comparison='L_to_H',source=s,role=r))
            for k in ['both','split']:
                z[k]=effect([p for p in a if (p['success']==p['mean'])==(k=='both')])
            z['by_form']={t:effect([p for p in a if p['story']+p['wording']==t]) for t in ['00','01','10','11']}
            for name,data in [('first_is_high',lambda p:p['first']==p['spread']),
                              ('first_is_low',lambda p:p['first']!=p['spread']),
                              ('jia_is_high',lambda p:p['spread']=='甲'),('jia_is_low',lambda p:p['spread']=='乙')]:
                z[name]=effect([p for p in a if data(p)])
            for h in 'HL':
                z['baseline_to_'+h]=shifts(sub(pairs,comparison='none_to_'+s,role=r,history=h))
        for comp in ('random_to_self','forced_to_self','forced_to_random'):
            g=sub(pairs,comparison=comp,role=r)
            x=group[comp]=shifts(g)
            for h in 'HL':
                x[h]=shifts(sub(g,history=h))
            for e in ('start','end'):
                repeated={p['start']:p for p in sub(pairs,comparison='identical',role=r)}
                selected=[p for p in g if p[e] in repeated and p['delta'] and repeated[p[e]]['delta']]
                x[e]=dict(matched=len(selected),source_changes=len(sub(selected,changed='1')),
                          repeat_changes=sum(int(repeated[p[e]]['changed']) for p in selected))
        if r=='D':
            for c in ['0','1']:
                idx={p['ticket'] for p in sub(rr,source='self',conflict=c)}
                group['P_to_D_'+c]=shifts([p for p in pairs if p['comparison']=='P_to_D' and p['end'] in idx])
    assert len(rows)==1072 and len(pairs)==2496
    stats['invalid']=[(p['ticket'],p['kind'],p['source'],p['role'],p['result']) for p in rows if not int(p['valid'])]
    return stats

if __name__=='__main__':
    folder=Path(sys.argv[1])
    result=describe(folder)
    with (folder/'description.json').open('x',encoding='utf-8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write('\n')
