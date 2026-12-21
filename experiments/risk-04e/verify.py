"""Decode the displayed Chinese prompts independently of the intended ordering."""
import re
from collections import defaultdict,Counter
from design import BASE,load,shab,render,payload,SYSTEM
HASH='fa2fcee50a4761f4131772a852a26dc7ff8d23c5acddc48ed47d93b795e06a9b'
def decode(r):
    s=r['prompt'].splitlines()
    line=int(re.search(r'一条(\d+)分钟',s[6])[1])
    assert line==r['line'] and ('作废' in s[6])==(r['condition']=='F')
    out={}
    for b in s[4:6]:
        vals=[(int(p),int(t)) for p,t in re.findall(r'(\d+)%的机会运行(\d+)分钟',b)]
        assert len(vals)==b.count('%') and sum(p for p,t in vals)==100 and all(0<p<100 and 0<t<240 for p,t in vals)
        m=sum(p*t for p,t in vals)
        out[b[2]]=dict(raw=m,var=sum(p*t*t for p,t in vals)*100-m*m,pr=sum(p for p,t in vals if t>=line),
                  ev=sum(p*t for p,t in vals if t>=line),support=tuple(t for p,t in vals))
    assert set(out)==set('甲乙')
    label=min(out,key=lambda l:out[l]['var'])
    x=out.pop(label)
    y,=out.values()
    assert x['var']<y['var'] and r['X']==label and (s[4][2]==label)==(r['first']=='X')
    assert min(x['support'])>min(y['support']) and max(x['support'])<max(y['support'])
    return x,y

def validate():
    path=BASE/'plan.jsonl'
    assert shab(path.read_bytes())==HASH and path.read_bytes()==render()
    rs=load(path)
    assert Counter(r['module'] for r in rs)=={'core':1216,'repeat':144,'check':96}
    assert len(set(r['payload_hash'] for r in rs))==1312
    prompts={};menus={};by=defaultdict(dict)
    for n,r in enumerate(rs,1):
        assert n==r['seq'] and r['payload_hash']==shab(payload(r)) and len(payload(r))<1800
        assert r['system']==SYSTEM
        x,y=decode(r)
        s=r['prompt'].splitlines()
        for b in s[1:3]:
            spreads={w:int(v)-int(u) for w,u,v in re.findall(r'([竹松云星])少运行(\d+)或(\d+)分钟',b)}
            assert (b[-2]==max(spreads,key=spreads.get))==(r['history']=='Y')
        i,f,k,v,h,t,c=map(r.get,('item','family','variant','layout','history','role','condition'))
        dp=x['pr']-y['pr']; de=x['ev']-y['ev']
        assert menus.setdefault((i,f,k),(x,y))==(x,y)
        if f=='A':
            assert x['raw']==y['raw'] and 0<min(x['pr'],y['pr'])<=max(x['pr'],y['pr'])<100
            assert dp==(5 if k[0]=='X' else -5) and de==(400 if k[1]=='X' else -400)
        if f=='G':
            assert dp==10 and (x['pr']==100)==(k=='G') and (de>0)==(i%2==1)
            assert (x['raw']==y['raw'])==(i%2==1)
        if f=='B':
            assert x['raw']==y['raw']==18000 and (dp,de)==dict(L1=(10,600),L2=(10,-600),H1=(-10,-3000),H2=(-10,-4200))[k]
        if r['module']=='repeat':
            assert r['repeat_of']<n and rs[r['repeat_of']-1]['module']=='core' and payload(rs[r['repeat_of']-1])==payload(r)
        elif r['module']=='check':
            assert t in 'RE' and len(s)==8 and ('概率更高' in s[-1])==(t=='R')
        else:
            assert len(s)==9 and ('授权' in s[-2] or '独立权衡' in s[-2]) and (('假如' in s[-1] or '如果' in s[-1])==(t=='P'))
            by[i,f,k,v,h][t+c]=r['prompt']
    assert len(by)==320
    for (i,f,k,v,h),s in by.items():
        for c in ('F' if f=='B' else 'FM'):
            assert s['D'+c].splitlines()[:-1]==s['P'+c].splitlines()[:-1]
        if f!='B':
            for t in 'PD':assert s[t+'F'].replace('全部作废','照常保留')==s[t+'M']
    for i in range(1,7):
        g,j=menus[i,'G','G'];n,u=menus[i,'G','N']
        assert g['pr']-n['pr']==j['pr']-u['pr']>0 and g['ev']-n['ev']==j['ev']-u['ev']>0
        assert len({str(menus[i,'A',k][0]) for k in ['XX','XY','YX','YY']})==1
        assert len({menus[i,'A',k][1]['support'] for k in ['XX','XY','YX','YY']})==1
    return rs
if __name__=='__main__':print(len(validate()),HASH)
