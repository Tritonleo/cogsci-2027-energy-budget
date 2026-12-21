"""Same question metrics across 04D/04E/04F. Keep study, material, and role separate."""
from diagnostics import *
def role_summary(label,rows):
    v=[q for q in rows if all(q.get(k)!=None for k in ('MP','MD','FP','FD'))]
    a={k:sum(q[k] for q in v) for k in ('MP','FP','MD','FD')}
    return dict(source=label,planned=len(rows),valid=len(v),**a,
                extra_pp=100*(a['FD']-a['MD']-a['FP']+a['MP'])/len(v) if v else None)
def read(p):
    with (OUT.parent/p).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def main():
    tab=[]
    old=read('risk-04d/blocks.csv')
    for label,filter_ in [('04D all',lambda z:True),('04D grant',lambda z:z['grant']=='1')]:
        v=[{k:int(r[k]) for k in ('MP','MD','FP','FD')} for r in old if r['conflict']=='True' and filter_(r)]
        tab.append(role_summary(label,v))
    older=read('risk-04e/roles.csv')
    for a in '01':
        v=[{k:int(r[k]) if r[k] else None for k in ('MP','MD','FP','FD')} for r in older if r['family']=='A' and r['conflict']=='1' and r['agree']==a]
        tab.append(role_summary('04E A '+('agree' if a=='1' else 'conflict'),v))
    rs=enrich(audit()[0])
    core=[r for r in rs if r['module']=='core']
    sets=[]
    for d in group(core,['item','layout','history','variant','family','S','E']):
        z=d.pop('rows')
        d.update({q['condition']+q['role']:hit(q,'S') for q in z})
        sets.append(d)
    savecsv(OUT/'roles.csv',sets)
    for f in 'AB':
        v=[q for q in sets if q['history']!=q['S'] and q['family']==f]
        tab.append(role_summary('04F '+f+' '+('conflict' if f=='A' else 'agree'),v))
        for k in 'CR':
            w=[r for r in sets if r['family']==f and r['variant']==k and r['FD']!=None and r['FP']!=None]
            print(f,k,'P,D outcomes',Counter((r['FP'],r['FD']) for r in w))
    for row in tab:print(row)
    savecsv(OUT/'cross_study.csv',tab)
    for f,t,c in product('AB','DP','FM'):
        v=[q for q in core if q['family']==f and q['role']==t and q['condition']==c]
        z=group(v,['item','layout'])
        print(f,t,c,'4/4; 3/4; ... following final variance',Counter(sum(hit(r,'Vol') for r in a['rows']) for a in z if all(r['status']=='valid' for r in a['rows'])))
    for c in 'FM':
        for t in 'DP':
            keys=[q for q in rs if q['family']=='A' and q['module']=='repeat' and q['condition']==c and q['role']==t]
            for phase in ('first','repeat'):
                sub=keys if phase=='repeat' else [rs[r['repeat_of']-1] for r in keys]
                print('repeat',c,t,phase,len(sub),sum(hit(q,'Vol') for q in sub),sum(hit(q,'Goal') for q in sub))
if __name__=='__main__':main()
