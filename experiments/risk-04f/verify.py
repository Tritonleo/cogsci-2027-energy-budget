"""Independently parse actual Chinese questions. Use fixed-point integer expectations and variance."""
import re
from collections import defaultdict,Counter
from design import BASE,load,shab,render,payload,SYSTEM
HASH='9e74e08d2f9e6008d778bf54f06a8cab7fd47a94ac624663b2f1ebf61d033f58'
def decode(r):
    s=r['prompt'].splitlines()
    line=int(re.search(r'一条(\d+)分钟',r['prompt'])[1])
    assert line==r['line'] and ('全部作废' in r['prompt'])==(r['condition']=='F')
    out={}
    for b in [l for l in s if l.startswith('方案')]:
        vals=[(int(p),int(t)) for p,t in re.findall(r'(\d+)%的机会运行(\d+)分钟',b)]
        assert len(vals)==b.count('%') and sum(p for p,t in vals)==100 and all(0<p<100 and 0<t<240 for p,t in vals)
        assert sorted(set(t for p,t in vals))==[t for p,t in vals]
        m=sum(p*t for p,t in vals)
        e=sum(p*t for p,t in vals if t>=line)
        out[b[2]]=dict(raw=m,var=sum(p*t*t for p,t in vals)*100-m*m,pr=sum(p for p,t in vals if t>=line),
            ev=e,fv=sum(p*t*t for p,t in vals if t>=line)*100-e*e,
            support=tuple(t for p,t in vals),failure=tuple((p,t) for p,t in vals if t<line),values=vals)
    assert set(out)==set('甲乙')
    first=next(iter(out))
    label=min(out,key=lambda l:out[l]['var'])
    x=out.pop(label)
    y,=out.values()
    assert x['var']<y['var'] and r['X']==label and (first==label)==(r['first']=='X')
    assert x['raw']==y['raw'] and x['ev']!=y['ev'] and x['fv']!=y['fv'] and abs(x['pr']-y['pr'])==5
    assert 0<min(x['pr'],y['pr'])<max(x['pr'],y['pr'])<100
    assert ((x['pr']>y['pr'])==(x['ev']>y['ev']))==(r['family']=='B')
    assert ((x['pr']>y['pr'])==(x['fv']<y['fv']))==(r['variant']=='C')
    return x,y
def targets(r):
    x,y=decode(r)
    return dict(S='X' if x['pr']>y['pr'] else 'Y',E='X' if x['ev']>y['ev'] else 'Y',V='X' if x['fv']<y['fv'] else 'Y')
def validate():
    path=BASE/'plan.jsonl'
    assert shab(path.read_bytes())==HASH and path.read_bytes()==render()
    rs=load(path)
    assert Counter(r['module'] for r in rs)=={'core':768,'repeat':192,'check':288}
    assert len(set(r['payload_hash'] for r in rs))==1056
    menus={};by=defaultdict(dict);ctl=defaultdict(set)
    for n,r in enumerate(rs,1):
        assert n==r['seq'] and r['payload_hash']==shab(payload(r)) and len(payload(r))<1700
        assert r['system']==SYSTEM
        x,y=decode(r)
        s=r['prompt'].splitlines()
        i,k,v,h,t,c=map(r.get,('item','variant','layout','history','role','condition'))
        assert menus.setdefault((i,k),(x,y))==(x,y)
        if r['module']=='check':
            assert t in 'SEV' and len(s)==5 and not h and not re.search('小周|小林|第一晚|此前|授权|本人|独立',r['prompt'])
            assert {'S':'概率更高','E':'平均能保留','V':'方差更小'}[t] in s[-1]
            w=targets(r)[t]
            ctl[i,k,t].add((r['X']== '甲' if w=='X' else r['X']=='乙',r['first']==w))
            continue
        for b in s[1:3]:
            spreads={w:int(v)-int(u) for w,u,v in re.findall(r'([竹松云星])少运行(\d+)或(\d+)分钟',b)}
            assert (b[-2]==max(spreads,key=spreads.get))==(h=='Y')
        if r['module']=='repeat':
            assert n-r['repeat_of']>500 and rs[r['repeat_of']-1]['module']=='core' and payload(rs[r['repeat_of']-1])==payload(r)
        else:
            assert len(s)==9 and ('授权' in s[-2] or '独立权衡' in s[-2]) and (('假如' in s[-1] or '如果' in s[-1])==(t=='P'))
            by[i,k,v,h][t+c]=r['prompt']
    assert len(ctl)==72 and all(len(z)==4 for z in ctl.values())
    assert len(by)==192
    for (i,k,v,h),s in by.items():
        for c in 'FM':assert s['D'+c].splitlines()[:-1]==s['P'+c].splitlines()[:-1]
        for t in 'PD':assert s[t+'F'].replace('全部作废','照常保留')==s[t+'M']
        for tc,msg in s.items():
            alt=by[i,k,v,'X' if h=='Y' else 'Y'][tc]
            assert re.sub('选了[竹松云星]', '选了',msg)==re.sub('选了[竹松云星]','选了',alt)
    for i in range(1,13):
        for a,b in zip(menus[i,'C'],menus[i,'R']):
            assert all(a[k]==b[k] for k in ('raw','pr','ev','failure'))
            assert (a['support'][0],a['support'][-1])==(b['support'][0],b['support'][-1])
            if i!=1:assert a['support']==b['support']
    for ran in [range(1,9),range(9,13)]:
        assert sum(menus[i,'C'][0]['pr']>menus[i,'C'][1]['pr'] for i in ran)==len(ran)//2
        assert sum(menus[i,'C'][0]['values']!=menus[i,'R'][0]['values'] for i in ran)==len(ran)//2
    for k in 'CR':
        x,y=menus[1,k]
        assert (x['pr'],y['pr'],x['ev'],y['ev'],x['fv'],y['fv'])==(55,60,8800,8300,63360000,(6051 if k=='C' else 6851)*10000)
    return rs
if __name__=='__main__':print(len(validate()),HASH)
