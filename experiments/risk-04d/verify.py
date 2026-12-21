"""Read the probabilities and thresholds in the actual prompts as fractions."""
from fractions import Fraction
import re
from collections import Counter,defaultdict
from design import BASE,load,shab,payload,render,CASES,SYSTEM
HASH='de8298dcf16d7c661af1687afc6b7092ed716ad43beaf69e75dc3a5f558426a3'
def probs(r):
    s=r['prompt'].splitlines()
    ex={}
    for line in s[4:6]:
        ns=list(map(Fraction,re.findall(r'\d+(?:\.\d+)?',line)))
        pr=[ns[0]]+ns[1::2]
        ts=[240]+[240-x for x in ns[2::2]]
        assert sum(pr)==100 and min(pr)>0 and min(ts)>0
        ex[line[2]]=dict(ev=sum(p*t for p,t in zip(pr,ts))/100,worst=min(ts),
            pass_pct=sum(p for p,t in zip(pr,ts) if t>=(r['line'] or 0)))
    x=max(ex,key=lambda z:ex[z]['worst'])
    y=next(z for z in ex if z!=x)
    assert x==r['X'] and ex[x]['ev']==ex[y]['ev'] and (s[4][2]==x)==(r['first']=='X')
    return (ex[x]['pass_pct'],ex[y]['pass_pct'])
def validate():
    p=BASE/'plan.jsonl'
    assert shab(p.read_bytes())==HASH and p.read_bytes()==render()
    rows=load(p)
    assert Counter(r['module'] for r in rows)==dict(core=960,repeat=96,check=48)
    assert len(set(r['payload_hash'] for r in rows))==1008
    groups=defaultdict(dict)
    for j,r in enumerate(rows,1):
        assert r['seq']==j and shab(payload(r))==r['payload_hash'] and len(payload(r))<1800
        s=r['prompt'].splitlines()
        assert r['system']==SYSTEM and '连续' not in r['prompt']
        for hist in s[1:3]:
            opts={n:int(b)-int(a) for n,a,b in re.findall('([松竹星云])少运行(\\d+)或(\\d+)分钟',hist)}
            assert len(opts)==2 and (opts[hist[-2]]==max(opts.values()))==(r['history']=='Y')
        x,y=probs(r)
        c=r['condition']
        if c!='B':
            assert int(re.search('(\\d+)分钟',s[6])[1])==r['line']
            assert x!=y and (x>y)==(r['fav']=='X')==(c[-1]=='L')
            assert r['conflict']==(r['history']!=r['fav'])
        if r['module']=='check':
            assert len(s)==7 and '概率更高' in s[-1]
            continue
        assert len(s)==8+(c!='B')
        assert ('作废' in r['prompt'])==(c[0]=='F')
        assert ('授权' in s[-2] or '独立权衡' in s[-2])==bool(r['grant'])
        assert ('假如' in s[-1] or '如果' in s[-1])==(r['role']=='P')
        if r['module']=='repeat':
            assert r['repeat_of']<=960 and payload(rows[r['repeat_of']-1])==payload(r)
            continue
        groups[r['source']][c]=s
    assert len(groups)==192
    for k,b in groups.items():
        assert set(b)==set(CASES)
        for t in 'LH':
            assert b['F'+t][6].replace('全部作废','照常保留')==b['M'+t][6]
            for c in 'FM':
                s=b[c+t]
                assert s[:6]+s[7:]==b['B']
    assert all(probs(q)==((100,Fraction('92.5')) if q['line']==90 else (40,85))
        for q in rows if q['source']==500 and q['line'] and q['module']=='core')
    assert set(q['fav'] for q in rows if q['line']==215)=={'X','Y'}
    for mod in ['core','repeat','check']:
        sel=[q for q in rows if q['module']==mod]
        for k in ('X','first','wording','history'):
            assert set(Counter(q[k] for q in sel).values())=={len(sel)//2}
    return rows
if __name__=='__main__':print(len(validate()),HASH)
