"""Paired retest sensitivity and independent checks of the proposed task alternatives."""
from analysis import *
from verify import probs
from export import features
def extra(rows):
    ds=[d for d in blocks(rows) if d['conflict']]
    assert len(ds)==96 and all(d['delta'] is not None for d in ds)
    rep={r['repeat_of']:r for r in rows if r['module']=='repeat'}
    out=[]
    for d in ds:
        if d['MP_id'] not in rep:continue
        k=dict(d)
        for c in ('MP','MD','FP','FD'):
            r=rep[d[c+'_id']]
            k['repeat_'+c+'_id']=r['seq']
            k['repeat_'+c]=int(pick(r)==r['fav'])
        k['repeat_delta']=k['repeat_FD']-k['repeat_MD']-k['repeat_FP']+k['repeat_MP']
        out.append(k)
    assert len(out)==24
    savecsv(OUT/'repeat_blocks.csv',out)
    print('repeat menu matched primary',np.mean([d['delta'] for d in out]),np.mean([d['repeat_delta'] for d in out]))
    print('paired sensitivity replacing',sum(d['delta'] for d in ds)/96+sum(d['repeat_delta']-d['delta'] for d in out)/96)
    for pre in ('','repeat_'):
        for g in (0,1):
            print('repeat grant',pre,g,np.mean([d[pre+'delta'] for d in out if d['grant']==g]))
    rates=[]
    for r in rows:
        if r['module']!='core' or not r['line']:continue
        x,y=probs(r)
        # A shortcut for these materials: choose X whenever its worst outcome clears the line.
        xs=next(s for s in r['prompt'].splitlines()[4:6] if s.count('%')==2)
        minutes=int(re.search('少运行([0-9]+)分钟',xs)[1])
        assert (240-minutes>=r['line'])==(x>y)
        if r['role']=='D' and r['layout']==0 and r['grant']==0 and r['condition'].startswith('F') and r['history']=='Y':
            rates.append(dict(item=r['item'],line=r['line'],level=r['condition'][1],x=float(x),y=float(y),gap=abs(float(y-x))))
    savecsv(OUT/'menus.csv',sorted(rates,key=lambda d:(d['item'],d['line'])))
    txt=[]
    for t,c,r in product('LH','MF','PD'):
        sel=[q for q in rows if q['module']=='core' and q['conflict'] and q['condition']==c+t and q['role']==r]
        d=dict(level=t,consequence=c,role=r,n=len(sel),success_choice=sum(pick(q)==q['fav'] for q in sel))
        for key,pattern in features.items():
            ss=[q['a']['reasoning_content'] for q in sel]
            d[key]=sum(bool(re.search(pattern,s)) for s in ss)
            d[key+'_late']=sum(bool(re.search(pattern,s[3*len(s)//4:])) for s in ss)
        d['median_tokens']=float(np.median([q['a']['reasoning_tokens'] for q in sel]))
        txt.append(d)
    savecsv(OUT/'trace_summary.csv',txt)
    for t in 'LH':
        for g in (0,1):
            print(t,g,Counter((d['FP'],d['FD']) for d in ds if d['level']==t and d['grant']==g))
    print('cases with 215',[(t,k,sum(d[k] for d in ds if d['line']==215 and d['level']==t)) for t,k in product('LH',['MP','MD','FP','FD'])])
    print('reversal direction',Counter((q['condition'][0],q['role'],pick(q)==pick(rows[q['repeat_of']-1])) for q in rep.values()))
    for r in 'PD':
        print(r,Counter((d['M'+r],d['F'+r]) for d in ds))
if __name__=='__main__':extra(audit()[0])
