"""Offline scoring of the public answer table only. Inputs in protocol; outputs are never used by the dispatcher."""
from pathlib import Path
import numpy as np,sys,csv,math,json
from collections import Counter,defaultdict
from itertools import product
from functools import lru_cache
HOME=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HOME/'protocol'))
from batch import check,rows,verify
def save(folder,name,rs):
    rs=list(rs)
    with (folder/(name+'.csv')).open('x',newline='',encoding='utf-8-sig')as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
def sign_p(d):
    """Integer differences on fixed common denominator."""
    dp=Counter({0:1})
    for x in d:
        old=dp;dp=Counter()
        for v,n in old.items():dp[v+int(x)]+=n;dp[v-int(x)]+=n
    return sum(n for v,n in dp.items()if abs(v)>=abs(sum(d)))/2**len(d)
def holm(ps):
    out={};last=0
    for i,(name,p)in enumerate(sorted(ps.items(),key=lambda v:v[1])):
        last=max(last,min(1,p*(len(ps)-i)));out[name]=last
    return out
def weights(strata,n):
    rng=np.random.default_rng(270701)
    out=np.zeros((n,len(strata)),dtype=np.int8)
    for s in sorted(set(strata)):
        ix=np.flatnonzero(np.array(strata)==s)
        picks=rng.choice(ix,size=(n,len(ix)),replace=True)
        for k in ix:out[:,k]=(picks==k).sum(1)
    return out
def interval(w,lo,hi,den):
    a=w@lo
    b=a if np.array_equal(lo,hi)else w@hi
    return (float(np.quantile(a,.025))*100/(den*len(lo)),float(np.quantile(b,.975))*100/(den*len(lo)))
def ci_effect(w,groups,strata,rs,cs,den,main):
    m=len(groups)
    loc={g:i for i,g in enumerate(groups)}
    l=np.zeros(m,dtype=int);u=l.copy();un=[];n=0
    for row,c in zip(rs,cs):
        if not c:continue
        n+=1;i=loc[row['group']]
        if not row['response']:
            l[i]+=min(0,c);u[i]+=max(0,c);un.append((i,abs(c)))
        elif row['response']=='X':l[i]+=c;u[i]+=c
    assert n>0
    inc=np.array(l)==np.array(u)
    p=''
    if main:
        p=1.0
        if len(un)<=12:
            p=0.
            for bits in product((0,1),repeat=len(un)):
                d=l.copy()
                for bit,(i,x)in zip(bits,un):d[i]+=bit*x
                p=max(p,sign_p(d.tolist()))
                if p==1.:break
    a,b=interval(w,l,u,den)
    return dict(planned=n,missing=len(un),lo_pp=100*l.mean()/den,hi_pp=100*u.mean()/den,ci_lo=a,ci_hi=b,p=p,holm='',n_complete=int(inc.sum()),complete_pp=100*l[inc].mean()/den if inc.any()else '',complete_raw_p=sign_p(l[inc].tolist())if inc.any()and main else '',verdict=''),l,u
def do(rs,folder,n=200000):
    out=[];bygroup=[];byfamily=[];main=['C','C_A','C_B']
    for t in ('1','2'):
        r=[q for q in rs if q['test']==t and q['kind']!='fact']
        groups=sorted(set(q['group'] for q in r))
        strata=[next(q['stratum']for q in r if q['group']==g) for g in groups]
        fmt={q['group']:q['form'] for q in r if q['kind']=='prediction'}
        w=weights(strata,n)
        def effect(k,den,fn):
            coeff=[int(fn(q))for q in r]
            if k in main:
                assert all(sum(c for q,c in zip(r,coeff)if q['group']==g)==0 for g in groups)
            row,l,u=ci_effect(w,groups,strata,r,coeff,den,k in main)
            out.append(dict(test=t,effect=k,**row))
            for g,s,lo,hi in zip(groups,strata,l,u):
                bygroup.append(dict(test=t,effect=k,group=g,stratum=s,lo_pp=100*lo/den,hi_pp=100*hi/den))
            for f in (['stratum','Q_unchanged'] if t=='1' else ['stratum']):
                ns=[next(q[f]for q in r if q['group']==g) for g in groups]
                for v in sorted(set(ns)):
                    ix=np.flatnonzero(np.array(ns)==v)
                    byfamily.append(dict(test=t,effect=k,factor=f,level=v,groups=len(ix),lo_pp=100*l[ix].mean()/den,hi_pp=100*u[ix].mean()/den))
        if t=='1':
            for k in ['orig','near','trap']:effect('p_'+k,2,lambda q:q['arm']==k)
            for k,a,b in [('C','near','trap'),('orig_near','orig','near'),('orig_trap','orig','trap')]:
                effect(k,2,lambda q:int(q['arm']==a)-int(q['arm']==b))
            continue
        def core(q):return q['kind']=='prediction'
        def s(q,f):return (1-2*int(q[f]))if core(q) else 0
        effect('C_A',8,lambda q:s(q,'h')*s(q,'A'))
        effect('C_B',8,lambda q:s(q,'B'))
        effect('common_A0_minus_A1',8,lambda q:s(q,'A'))
        effect('AxB',4,lambda q:s(q,'A')*s(q,'B'))
        effect('BxH',4,lambda q:s(q,'B')*s(q,'h'))
        effect('AxBxH',2,lambda q:s(q,'A')*s(q,'B')*s(q,'h'))
        effect('h0_minus_h1',8,lambda q:s(q,'h'))
        effect('base_4',8,lambda q:not core(q))
        def same(q):return q['form']==fmt[q['group']]and not core(q)
        effect('base_matched',2,same)
        for f in 'ABCD':effect('base_'+f,2,lambda q:not core(q) and q['form']==f)
        for h in '01':
            effect('delta'+h,4,lambda q:-s(q,'A')*(q['h']==h))
            effect('h'+h,8,lambda q:q['h']==h and core(q))
            effect('h'+h+'_vs_matched',8,lambda q:int(core(q)and q['h']==h)-4*int(same(q)))
            effect('h'+h+'_vs_base4',8,lambda q:int(core(q)and q['h']==h)-int(not core(q)))
            effect('AxB_h'+h,2,lambda q:s(q,'B')*s(q,'A')*(q['h']==h))
            for a in '01':
                effect('B_h'+h+'A'+a,2,lambda q:s(q,'B')*(q['h']==h and q['A']==a))
                effect('delta'+h+'_B'+a,2,lambda q:-s(q,'A')*(q['h']==h and q['B']==a))
                for b in '01':
                    effect('p_h'+h+'A'+a+'B'+b,2,lambda q:q['h']==h and q['A']==a and q['B']==b)
                    if h=='0':
                        effect('h0_minus_h1_A'+a+'B'+b,2,lambda q:s(q,'h')*(q['A']==a and q['B']==b))
    ix={r['effect']:r for r in out}
    adj=holm({k:ix[k]['p']for k in main})
    for k in main:
        r=ix[k];r['holm']=adj[k];s=1 if r['ci_lo']>0 else -1 if r['ci_hi']<0 else 0
        if s and adj[k]<=.05:
            r['verdict']='positive'if s>0 else 'negative'
            if k=='C_A':
                both=(ix['delta0']['hi_pp']<0 and ix['delta1']['lo_pp']>0)if s>0 else (ix['delta0']['lo_pp']>0 and ix['delta1']['hi_pp']<0)
                r['verdict']+=('_both'if both else '_interaction_only')
        elif r['ci_lo']>=-10 and r['ci_hi']<=10:r['verdict']='within10'
        else:r['verdict']='imprecise'
    for nm,tab in [('effects',out),('groups',bygroup),('strata',byfamily)]:save(folder,nm,tab)
    return ix
def summarize(rs,folder):
    facts=[q for q in rs if q['kind']=='fact']
    pred=[q for q in rs if q['kind']!='fact']
    pairs=defaultdict(list)
    for q in pred:pairs[q['id']].append(q)
    ps=[]
    for k,v in sorted(pairs.items()):
        a,b=sorted(v,key=lambda q:q['rep']);x,y=a['response'],b['response']
        ps.append({**{s:a[s] for s in ['test','kind','id','group','stratum','arm','h','A','B','form','target','first','Xlabel','Xfirst']},'rep1':x,'rep2':y,'flip':int(x!=y)if x and y else ''})
    save(folder,'pairs',ps)
    summary=[];flips=[]
    for t,k in [('1','prediction'),('2','prediction'),('2','baseline'),('1','fact'),('2','fact')]:
        rr=[r for r in rs if r['test']==t and r['kind']==k];pp=[p for p in ps if p['test']==t and p['kind']==k]
        sets=[[]]+[[f] for f in ('stratum','target','first','form')]
        if k!='fact':
            sets+=[['rep'],['Xlabel'],['Xfirst'],['group']]
            if k=='prediction':
                if t=='1':sets+=[['arm'],['arm','stratum'],['arm','rep'],['arm','Q_unchanged']]
                else:sets+=[['h'],['h','A'],['h','B'],['h','A','B'],['h','A','B','rep'],['h','A','B','stratum']]
        for fields in sets:
            def key(q):return '/'.join(str(q[f])for f in fields)
            for v in sorted(set(map(key,rr))):
                ar=[q for q in rr if key(q)==v];n=len(ar);ok=sum(q['state']=='valid'for q in ar);x=sum(q['response']=='X'for q in ar)
                a=dict(test=t,kind=k,factor='/'.join(fields)or 'all',value=v)
                summary.append(dict(**a,planned=n,sent=sum(q['state']!='unissued'for q in ar),valid=ok,missing=n-ok,X=x,Y=sum(q['response']=='Y'for q in ar),X_pct_valid=(100*x/ok if ok and k!='fact' else ''),fact_correct=sum(int(q['fact_correct'])for q in ar)if k=='fact'else ''))
                if k=='fact'or 'rep'in fields:continue
                if 'Q_unchanged'in fields:
                    for p in pp:p['Q_unchanged']=next(q['Q_unchanged']for q in rr if q['id']==p['id'])
                gg=[p for p in pp if key(p)==v];h=len(gg);fl=sum(p['flip']==1 for p in gg);nv=sum(p['flip']!=''for p in gg)
                flips.append(dict(**a,planned=h,complete=nv,flips=fl,flip_complete_pct=100*fl/nv if nv else '',lo_pct=100*fl/h,hi_pct=100*(fl+h-nv)/h,**{xx+yy:sum(p['rep1']==xx and p['rep2']==yy for p in gg)for xx in 'XY'for yy in 'XY'}))
    save(folder,'cells',summary);save(folder,'repeat',flips)
def score(folder):
    rs=rows(folder/'answers.csv');check(len(rs)==568)
    for r,(j,body,q)in zip(rs,verify()):
        check(r['id']==j['id']and r['body_sha']==j['body_sha']and int(r['index'])==j['index']and int(r['rep'])==j['rep'])
        if r['state']=='valid':
            check(r['answer'].strip() in ('甲','乙')and r['finish']=='stop')
            if r['kind']!='fact':check(r['response']==('X' if r['answer'].strip()==q['Xlabel']else 'Y'))
        else:check(not r['response'])
    summarize(rs,folder);do(rs,folder)
if __name__=='__main__':score(HOME/'results')
