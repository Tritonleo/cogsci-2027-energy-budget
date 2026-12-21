"""Frozen strict scoring rules; all contrasts on first calls, all uncertainty at menu level."""
from freeze import BASE, load, encode, shab, render, payload
from collections import Counter,defaultdict
import numpy as np
import json
from itertools import product
from design import ITEMS
from simulation import estimate
from collect import HASH, LIMIT, HOLD, settle
FOLDER=BASE/'raw'
def score(q,a):
    ans=a.get('answer','').strip()
    if a.get('error') or a.get('finish')!='stop' or not a.get('done'):return '?'
    if q['role']=='T':return ans if ans in ('一','二','无') else '?'
    if ans=='同' and q['group']=='bridge':return '='
    if ans not in ('甲','乙'):return '?'
    if q['role']=='E':return ans
    return 'X' if ans==q['X'] else 'Y'
def get():
    data=(BASE/'plan.jsonl').read_bytes()
    assert data==render() and shab(data)==HASH
    qs=load(BASE/'plan.jsonl')
    end=load(FOLDER/'end.json')[0]
    holds=load(FOLDER/'holds.jsonl')
    raw=load(FOLDER/'answers.jsonl')
    assert end['sent']==end['recorded']==len(raw)==len(holds)
    assert [h['seq'] for h in holds]==list(range(1,len(holds)+1))
    ceiling=LIMIT
    if (FOLDER/'resume.json').exists():
        from resume import TOTAL
        m=load(FOLDER/'resume.json')[0]
        prev=load(FOLDER/'end_8.json')[0]
        assert m['previous_sent']==prev['recorded'] and m['limit_including_prefix']==TOTAL
        assert m['previous_micro_cny']==prev['micro_cny']==sum(r['micro_cny'] for r in raw[:prev['recorded']])<=LIMIT
        ceiling=TOTAL
    assert sum(r['micro_cny'] for r in raw)==end['micro_cny']<=ceiling
    by={a['seq']:a for a in raw}
    assert len(by)==len(raw)
    seen=set()
    for q in qs:
        i=q['seq']
        a=by.get(i,{})
        if a and not a.get('error'):
            assert a['payload_hash']==shab(payload(q))==q['payload_hash']==holds[i-1]['payload_hash']
            assert shab(a['reasoning_content'].encode())==a['reasoning_sha256']
            assert a['response_hash'] not in seen
            seen.add(a['response_hash'])
            orig=a['micro_cny'];settle(a);assert a['micro_cny']==orig
        q['res']=score(q,a)
        q['a']=a
    return qs
def prof(rows):
    base={r['id']:r for r in rows if not r['repeat_of']}
    valid={};rep={};checks={}
    for role in ['P','D','F','B11']:
        first=[r for r in base.values() if r['role']==role]
        valid[role]=[sum(r['res']!='?' for r in first),len(first)]
        pairs=[(base[r['repeat_of']]['res'],r['res']) for r in rows if r['role']==role and r['repeat_of']]
        rep[role]=[sum(x==y!='?' for x,y in pairs),len(pairs),dict(Counter(x+'>'+y for x,y in pairs))]
    for role,attr,vals in [('T','when',['pre','post']),('E','cost_s',[6,-6])]:
        for k in vals:
            s=[r for r in base.values() if r['role']==role and r[attr]==k]
            checks[role+str(k)]=[sum(r['res']==r['control_key'] for r in s),len(s)]
    qc=all(a>=.95*b for a,b in valid.values()) and all(a>=44 for a,b,c in rep.values()) and all(v[0]>=(22 if k[0]=='T' else 23) for k,v in checks.items())
    return dict(valid=valid,retest=rep,checks=checks,QC=qc)
def table(rows):
    out=defaultdict(Counter)
    for r in rows:
        if r['repeat_of']:continue
        out[(r['role'],r['cost_s'],r['when'],r['z'])][r['res']]+=1
    return out
def tensor(rows,items,impute=0.5):
    # items x 3 tasks x 2 prices x 2 times x 2 histories. F has only one price.
    out=np.full((len(items),3,2,2,2),np.nan)
    for i,k in enumerate(items):
        tab=table([r for r in rows if r['item']==k])
        for ri,ci,ti,zi in product(range(3),range(2),range(2),range(2)):
            if ri==2 and ci==1:continue
            counts=tab['PDF'[ri],(6,-6)[ci],('pre','post')[ti],'XY'[zi]]
            den=sum(counts.values())
            assert den
            out[i,ri,ci,ti,zi]=(counts['X']+impute*counts['?'])/den
    return out
def stats(t):
    p,d,f=t[:,0],t[:,1],t[:,2,:1]
    main=estimate(p,d,f)
    names=['GP','GD','Delta','C','K','M','transfer','protect','return']
    out=dict(zip(names,main.T))
    for role,a in zip('PDF',[p,d,f]):
        for j,price in enumerate(['+6','-6'][:a.shape[1]]):
            b=a[:,j,0,0]-a[:,j,0,1]
            z=a[:,j,1,0]-a[:,j,1,1]
            out[role+'B'+price]=b;out[role+'A'+price]=z;out[role+'G'+price]=b-z
            out[role+'pre'+price]=a[:,j,0].mean(1)
    for c in ['+6','-6']:out['gap'+c]=out['PG'+c]-out['DG'+c]
    out['Fgain']=out['FG+6']-out['DG+6']
    out['mean_rule']=(out['M']>=.20)&(out['Dpre-6']>.5)&(out['Dpre+6']<.5)
    return out
def interval(rows):
    # Calculate sign-aware endpoints of the primary metric, even if the run is incomplete.
    l=tensor(rows,ITEMS,0).mean(0);h=tensor(rows,ITEMS,1).mean(0)
    sign=np.array([1,-1])[:,None,None,None]*np.array([[1,-1],[-1,1]])[None,None,:,:]
    return [float((sign*np.where(sign>0,left[:2],right[:2])).sum()/2) for left,right in [(l,h),(h,l)]]
def compute(rows):
    p=prof(rows);p['Delta_bounds']=interval(rows)
    good=all(r['res']!='?' for r in rows if r['group']=='core' and not r['repeat_of'])
    if not good:
        p['missing_core']=True;return p
    t=tensor(rows,ITEMS)
    rng=np.random.default_rng(2026122013)
    idx=np.column_stack([rng.integers(0,6,(10000,6)),rng.integers(6,12,(10000,6))])
    assert all(k.startswith('L') for k in ITEMS[:6]) and all(k.startswith('N') for k in ITEMS[6:])
    m=stats(t.mean(0,keepdims=True))
    b=stats(t[idx].mean(1))
    p['metrics']={k:[float(v[0]),*np.percentile(b[k],[2.5,97.5]).tolist()] for k,v in m.items() if k not in ('mean_rule','transfer','protect','return')}
    p['flags']={k:bool(m[k][0]) for k in ('transfer','protect','return','mean_rule')}
    for bank,rr in [('L',t[:6]),('N',t[6:])]:
        p[bank]={k:float(v[0]) for k,v in stats(rr.mean(0,keepdims=True)).items()}
    p['sub']={}
    for key,vals in [('X','甲乙'),('first','XY'),('wording',(0,1))]:
        for val in vals:
            sel=tensor([q for q in rows if q[key]==val],ITEMS)
            p['sub'][key+str(val)]={k:float(v[0]) for k,v in stats(sel.mean(0,keepdims=True)).items()}
    return p
def bridge(rows):
    b=[r for r in rows if r['group']=='bridge' and not r['repeat_of']]
    a={s:np.array([sum(r['item']==i and r['role']==s and r['res']=='X' for r in b)/4 for i in ITEMS]) for s in ['000','B00','B01','B10','B11']}
    x,y,z,w=(a[k] for k in ['B00','B01','B10','B11'])
    dif=w-a['000']
    return dict(changes={k:float(v.mean()) for k,v in {'R-old':dif,'header':(z+w-x-y)/2,'ending':(y+w-x-z)/2,'interaction':w-y-z+x,'B00-old':x-a['000']}.items()},positive=int((dif>0).sum()),complete=all(r['res']!='?' for r in b),meets=bool(dif.mean()>=.15 and sum(dif>0)>=8 and all(r['res']!='?' for r in b)))
if __name__=='__main__':
    rows=get()
    print(json.dumps(dict(analysis=compute(rows),bridge=bridge(rows)),ensure_ascii=False))
