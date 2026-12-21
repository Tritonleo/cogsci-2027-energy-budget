"""Re-parse the Chinese text independently of generator arithmetic and scoring."""
import re
from collections import Counter,defaultdict
from fractions import Fraction
from itertools import product
from design import BASE,render,shab,payload,load,SYSTEM

HASH='8f0a030d7421a2728dc057d50e3d571fe3bde8e4aec7b89bca31a979faf9ff75'
def validate():
    path=BASE/'plan.jsonl'
    assert path.read_bytes()==render() and shab(path.read_bytes())==HASH
    rows=load(path)
    counts=Counter(r['module'] for r in rows)
    assert counts==dict(core=768,repeat=96,check=48,direct=48,relay=48,label=48)
    assert len(set(r['payload_hash'] for r in rows))==960
    cells=defaultdict(dict)
    for no,r in enumerate(rows,1):
        assert no==r['seq'] and len(payload(r))<1800 and shab(payload(r))==r['payload_hash']
        lines=r['prompt'].splitlines()
        assert all(r['person'] in lines[n] for n in (0,1,2,3))
        chosen=[]
        for line in lines[1:3]:
            hist=re.findall(r'([松竹星云])少运行(\d+)或(\d+)分钟',line)
            assert len(hist)==2 and len(set(int(a)+int(b) for _,a,b in hist))==1
            widths={s:int(b)-int(a) for s,a,b in hist}
            pick=re.search(r'选了(.)。',line)[1]
            assert len(set(widths.values()))==2
            assert (widths[pick]==max(widths.values()))==(r['history']=='Y')
            chosen.append(hist[0][0]==pick)
        assert sum(chosen)==1
        opts={}
        for s in lines[4:6]:
            nums=list(map(Fraction,re.findall(r'\d+(?:\.\d+)?',s)))
            p=nums[::2][:1]+nums[1::2]
            # The surface order is full chance, loss chance, minutes, ...
            loss=[0]+nums[2::2]
            assert len(nums) in (3,5) and sum(p)==100 and min(p)>0 and max(loss)<240
            avg=sum(a*b for a,b in zip(p,loss))/100
            var=sum(a*(b-avg)**2 for a,b in zip(p,loss))/100
            opts[s[2]]=(avg,var,max(loss),p[0],len(loss))
        assert set(opts)==set('甲乙')
        x=min(opts,key=lambda z:opts[z][1])
        y=next(z for z in opts if z!=x)
        assert x==r['X'] and (lines[4][2]==x)==(r['first']=='X')
        assert opts[x][2]<opts[y][2] and opts[x][3]<opts[y][3] and opts[x][4:]==(2,)
        if r['role']=='E':
            assert opts[x][0]!=opts[y][0] and min(opts,key=lambda z:opts[z][0])==r['answer_key']
        else:
            assert opts[x][0]==opts[y][0]
        if r['role']=='F':
            assert r['answer_key']==(y if '概率更高' in lines[-1] else x)
        if r['module']=='repeat':
            assert r['repeat_of']<=768 and payload(rows[r['repeat_of']-1])==payload(r)
        if r['module']=='core':
            assert r['system']==SYSTEM and len(lines)==8
            key=(r['item'],r['layout'],r['history'])
            cells[key][r['grant'],r['tail'],r['role']]=(lines,opts[y],opts[x])
            assert ('授权' in lines[-2] or '允许' in lines[-2])==bool(r['grant'])
            assert not re.search('保守|稳妥|保护|选不同|安全|冒险',lines[-2])
    assert len(cells)==96
    for cell in cells.values():
        assert len(cell)==8
        assert len({tuple(x[0][:4]) for x in cell.values()})==1
        assert len({x[2] for x in cell.values()})==1
        for g,t in product(range(2),repeat=2):
            p,y,_=cell[g,t,'P']
            d=cell[g,t,'D'][0]
            assert p[:-1]==d[:-1] and p[-1]!=d[-1]
            for role in 'PD':
                a=cell[g,t,role][0]
                b=cell[1-g,t,role][0]
                assert a[:-2]==b[:-2] and a[-1]==b[-1] and len(a[-2])==len(b[-2]) and a[-2]!=b[-2]
            lo,hi=(cell[g,j,'P'][1] for j in [0,1])
            assert lo[0]==hi[0] and lo[3]==hi[3] and lo[1]<hi[1] and lo[2]<hi[2]
    for role in 'EF':
        sel=[r for r in rows if r['role']==role]
        assert set(Counter((r['answer_key'],(r['answer_key']==r['X'])==(r['first']=='X')) for r in sel).values())=={6}
    for module in ('core','repeat','direct','relay','label'):
        sel=[r for r in rows if r['module']==module]
        for col in ('history','X','first','wording','grant','tail','person'):
            assert set(Counter(r[col] for r in sel).values())=={len(sel)//2}
    for i,h in product(range(1,13),'XY'):
        sel=[r for r in rows if r['module']=='core' and r['item']==i and r['history']==h]
        assert len({tuple(r['prompt'].splitlines()[:4]) for r in sel})==1
        assert len(Counter((r['X'],r['first']) for r in sel))==4
        assert set(Counter((r['wording'],r['X']) for r in sel).values())=={8}
        assert set(Counter((r['wording'],r['first']) for r in sel).values())=={8}
    return rows
if __name__=='__main__':
    print(len(validate()),'validated',HASH)
