"""Verify the displayed Chinese alternatives and reconstruct the cost of choosing lower variance."""
from fractions import Fraction as F
from collections import defaultdict
from tempfile import TemporaryDirectory
import re
from design import *
from collect import HASH,run
def readopt(s):
    m=re.search(r'([.0-9]+)%(?:的机会|的情况会)少运行([0-9]+)分钟',s)
    p=F(m[1])/100; loss=int(m[2])
    assert 0<p<1 and 0<loss<240
    pp=[F(t)/100 for t in re.findall(r'([.0-9]+)%',s)]
    assert len(pp) in (1,2)
    if len(pp)==2:assert sum(pp)==1
    else:assert '其余情况不损失' in s
    return (p*loss,p*(1-p)*loss**2,p,loss)
def reconstruct(q):
    t=q['prompt'].splitlines()
    assert len(t)==4 and '多数' not in q['prompt'] and '240分钟' in t[0]
    d={s[2]:readopt(s) for s in t[1:3]}
    assert set(d)==set('甲乙')
    x,y=sorted(d,key=lambda l:d[l][1])
    a,b=d[x],d[y]
    assert a[1]<b[1] and a[2]>b[2] and a[3]<b[3]
    assert q['X']==x and q['first']==('X' if t[1][2]==x else 'Y')
    assert (a[0]-b[0])*10==q['cost10']
    return x,y,a,b
def verify():
    qs=load(BASE/'plan.jsonl')
    assert sha(render())==HASH and render()==(BASE/'plan.jsonl').read_bytes()
    assert len(qs)==3168
    assert all(q['seq']==n and sha(payload(q))==q['payload_hash'] for n,q in enumerate(qs,1))
    assert max(len(payload(q)) for q in qs)<2048
    old={b:{r['seq']:r for r in source(n)} for b,n in [('L','02'),('N','03')]}
    ix={}
    for q in qs:
        x,y,a,b=reconstruct(q)
        if 'source_seq' in q:
            prev=old[q['item'][0]][q['source_seq']]
            assert q['source_exact']==(q['prompt']==prev['prompt'] and q['payload_hash']==prev['payload_hash'])
            if q['item'][0]=='N':
                assert q['cost10']==-prev['d10']
                if not q['source_exact']:
                    assert prev['order']=='noloss' and '多数' in prev['prompt']
                    assert all(a==b or (a.startswith('方案') and a[:3]==b[:3]) for a,b in zip(q['prompt'].splitlines(),prev['prompt'].splitlines()))
                    for oldopt,newopt in zip(prev['prompt'].splitlines()[1:3],q['prompt'].splitlines()[1:3]):
                        assert readopt(oldopt.replace('多数情况下可以完整运行，只有','其余情况不损失，有'))==readopt(newopt)
            else:assert q['source_exact']
        k=q['item'],q['style'],q['cost10'],q['version']
        if q['group'] in ('repeat','Lrepeat'):assert ix[k]['payload_hash']==q['payload_hash']
        else:
            assert k not in ix
            ix[k]=q
    assert len(ix)==3024==len(set(q['payload_hash'] for q in qs))
    for bank,i,v in product('LN',range(1,13),range(4)):
        item=bank+f'{i:02}'
        assert ix[item,'R',0,v]['prompt'].replace('对你','')==ix[item,'D',0,v]['prompt']
        for c in (-10,-1,0,1,10):
            for sty in (['000','R'] if bank=='L' else [f'{z:03b}' for z in range(8)]+['R','S']):
                assert (item,sty,c,v) in ix
        assert (item,'111',0,v) in ix
    assert set(q['source_seq'] for q in qs if q['item'][0]=='N' and 'source_seq' in q)==set(range(1,2209))
    assert len({q['source_seq'] for q in qs[:96] if q['group']=='anchor'})==96
    print('Independent reconstruction passed',len(qs),Counter(q['group'] for q in qs))
    def fake(_,r):
        return dict(seq=r['seq'],response_hash=str(r['seq']),micro_cny=HOLD)
    with TemporaryDirectory() as t:
        path=Path(t)/'test'
        run(qs[:110],path,None,send=fake,limit=98*HOLD,workers=8)
        end=load(path/'end.json')[0]
        assert end['stop']=='budget' and end['sent']==98 and end['micro_cny']==98*HOLD
        def fail(_,r):return dict(error='test',micro_cny=HOLD)
        path=Path(t)/'fail'
        run(qs[:10],path,None,send=fail)
        assert load(path/'end.json')[0]['sent']==1
    print('Offline budget and failure tests passed.')
if __name__=='__main__':verify()
