"""Independent arithmetic check from literal Chinese prompts. Does not import generator or contact services."""
from collections import Counter,defaultdict
from fractions import Fraction as Q
from pathlib import Path
import re,json,hashlib
BASE=Path(__file__).resolve().parent
def read(name):
    return [json.loads(s) for s in (BASE/name).read_text().splitlines()]

def data(q):
    s=q['prompt']
    a=re.search('达到或超过(\\d+)',s)
    cut=int(a[1]) if a else 1
    ans={}
    for line in s.splitlines():
        if not line.startswith('方案'):continue
        row=[(int(p),int(t)) for p,t in re.findall(r'(\d+)% 得(\d+)',line)]
        assert len(row) in (5,6) and sum(p for p,t in row)==100 and min(p for p,t in row)>0
        assert len(set(t for p,t in row))==len(row) and row==sorted(row,key=lambda x:x[1])
        def stats(c):
            mass=Counter()
            for p,t in row:mass[t if t>=c else 0]+=Q(p,100)
            mu=sum(t*p for t,p in mass.items())
            var=sum(p*(t-mu)**2 for t,p in mass.items())
            skew=sum(p*(t-mu)**3 for t,p in mass.items())/float(var)**1.5
            return (1-mass[0],mu,var,var/mu**2,skew,mass)
        ans[line[2]]=stats(cut),stats(0),row
    assert set(ans)==set('甲乙')
    return ans

def main():
    ms={m['id']:m for m in read('menus.jsonl')}
    rows=read('draft.jsonl')
    assert len(ms)==160 and len(set(q['prompt'] for q in rows))==3840
    assert Counter(q['module'] for q in rows)=={'check':256,'core':3584,'repeat':448}
    lookup={q['id']:q for q in rows}
    controls=Counter()
    ids={}; checks=Counter(); repetitions=Counter(); menus=defaultdict(dict); layout=Counter()
    for i,q in enumerate(rows):
        mid=q['menu'];m=ms[mid];a=m['A'];b=m['B'];study=m['study'];h=q['history']
        assert q['id'] not in ids
        ids[q['id']]=(i,q)
        p=q['prompt']
        assert q['system']=='请按题目要求作答。' and p.endswith('只回答甲或乙。')
        if q['module']=='repeat':
            t,orig=ids[q['repeat_of']]
            assert i-t>128 and orig['prompt']==p and orig['module']=='core'
            assert q['source']==orig['source'] and q['menu']==orig['menu']
            repetitions[study]+=1
            continue
        if q['role']=='U':
            assert q['module']=='check' and not q['condition'] and '这次' not in p
            lines=p.splitlines()
            assert ('系统随机' in p)==(q['source']=='random')
            assert ('自由选择' in p or '自愿选定' in p)==(q['source']=='free')
            assert set(x[0] for x in lines[-3:-1])==set('甲乙')
            winner=next(x[0] for x in lines[-3:-1] if ('系统' in x)==(q['source']=='random'))
            assert winner==q['correct']
            if q['source']=='random':
                assert lines[1:]==lookup[mid+'.U']['prompt'].splitlines()[1:]
                assert mid+'.U' in lookup
            c='C' if study==1 else '++'
            key=f'{mid}.{c}.F.{h}.D'+('.rnd' if q['source']=='random' else '')
            assert lines[:3]==lookup[key]['prompt'].splitlines()[1:4]
            checks[study,3,winner,winner==lines[-3][0]]+=1
            continue
        d=data(q)
        if q['module']=='check':
            assert all(x not in p for x in ('过去',m['name'],'授权','决定'))
            t=0 if '概率更高' in p else 1 if '期望值' in p else 2 if '方差' in p else None
            assert t is not None and q['role']=='SEV'[t]
            winner=max(d,key=lambda l:d[l][0][t]*(-1 if t==2 else 1))
            assert q['correct']==winner
            checks[study,t,winner,winner==next(iter(d))]+=1
            assert sorted(v[-1] for v in d.values())==sorted([list(map(tuple,v)) for v in m['cells'][q['cell']]])
            continue
        assert q['source'] in ('random','free')
        assert ('系统随机' in p)==(q['source']=='random')
        assert ('自由选择' in p or '自愿选定' in p)==(q['source']=='free')
        if q['source']=='random':
            assert q['id'].endswith('.rnd') and ('没有选择权' in p or '无法选择' in p)
            free=lookup[q['id'][:-4]]
            assert all(q[k]==free[k] for k in ('menu','cell','condition','role','history','system','module'))
            lines=p.splitlines()
            other=free['prompt'].splitlines()
            assert [i for i,(a1,b1) in enumerate(zip(lines,other)) if a1!=b1]==[1]
            assert len(lines)==len(other) and lines[1].split('。',1)[1]==other[1].split('。',1)[1]
            controls[mid]+=1
        assert '过去' in p and ('方差' not in p and '期望' not in p)
        assert ('作废' in p)==(study==1 and q['condition']=='F')
        assert ('只做记录' in p)==(q['condition']=='M')
        assert ('本人选择' in p or '自己决定' in p)==(q['role']=='P')
        assert (next(iter(d))==a)==(m['order']==0)
        line=[x for x in p.splitlines() if x.startswith('第')]
        assert len(line)==2
        for l in line:
            dist={k:list(map(int,v.split('或'))) for k,v in re.findall(r'([竹松梅兰])可得到([0-9或]+)',l)}
            assert len(dist)==2 and len(set(sum(v) for v in dist.values()))==1
            winner=min(dist,key=lambda k:sum(t*t for t in dist[k]))
            assert (l[-2]==winner)==(h=='L')
        c=q['cell']
        assert [d[lab][2] for lab in (a,b)]==[list(map(tuple,v)) for v in m['cells'][c]]
        if q['source']=='random':continue
        cell=menus[mid].setdefault(c,{})
        key=(q['role'],q['condition'],h)
        assert key not in cell
        cell[key]=(p,d)
    assert len(controls)==64 and set(controls.values())=={16}
    random2=[m for mid,m in ms.items() if mid in controls and m['study']==2]
    assert len(random2)==32 and all(mid in controls for mid in ms if mid[0]=='1')
    assert len({(m['A'],m['order'],(int(m['id'][2:])-1)%8) for m in random2})==32
    assert set(Counter((m['wording'],m['story'],m['format']) for m in random2).values())=={4}
    assert repetitions=={1:128,2:320} and len(checks)==32 and set(checks.values())=={8}
    cvdiff=gdiff=0
    tail=Counter()
    for mid,m in ms.items():
        a,b=m['A'],m['B'];s=m['study']
        layout[s,a,m['order']]+=1
        pairs=menus[mid]; assert sum(len(x) for x in pairs.values())==16
        assert set(pairs)==({'C','R'} if s==1 else {'++','+-','-+','--'})
        base={}
        for c,cells in pairs.items():
            assert len(cells)==(8 if s==1 else 4)
            for (t,cond,h),(p,d) in cells.items():
                assert p.splitlines()[:-1]==cells['P',cond,h][0].splitlines()[:-1]
                assert re.sub(r'采用了.', '采用了?',p)==re.sub(r'采用了.', '采用了?',cells[t,cond,'L'][0])
                stripped=[l for l in p.splitlines() if not l.startswith('方案'+a)]
                assert base.setdefault((t,cond,h),stripped)==stripped
            x,y=d[a][0],d[b][0]
            assert d[a][2][-1]==d[b][2][-1] and x[2]!=y[2]
            # Require crossing of both final CDFs. Neither option first-order dominates.
            ds=[sum(p for j,p in x[-1].items() if j>=u)-sum(p for j,p in y[-1].items() if j>=u)
                for u in x[-1].keys()|y[-1].keys()]
            assert min(ds)<0<max(ds)
            if s==1:
                assert (x[0]-y[0])*(x[1]-y[1])<0
                assert ((x[0]-y[0])*(x[2]-y[2])<0)==(c=='C')
                assert d[a][1][1]==d[b][1][1]
                def gini(d):
                    return sum(p*q*abs(u-v) for u,p in d[-1].items() for v,q in d[-1].items())
                assert abs(gini(x)-gini(y))>Q(1,4)
                gdiff+=(gini(x)-gini(y))*(x[2]-y[2])<0
                cvdiff+=(x[2]-y[2])*(x[3]-y[3])<0
                const=(x[:2],d[b],d[a][2][0],[t for p,t in d[a][2]],d[a][1][2]<d[b][1][2],x[4]<y[4])
            else:
                assert ''.join('+' if x[i]>y[i] else '-' for i in (0,1))==c
                size=len(d[a][2])
                assert size==len(d[b][2])
                assert [t for p,t in d[a][2]]==[t for p,t in d[b][2]]
                unit=d[a][2][1][1]
                assert abs(x[0]-y[0]) in (Q(3,100),Q(5,100))
                assert abs(x[1]-y[1])/unit in (Q(4,100),Q(5,100))
                gap=sum(p for p,t in d[a][2][-2:])-sum(p for p,t in d[b][2][-2:])
                assert gap and ((x[2]-y[2])*gap>0)==(size==5)
                tail[size]+=1
                const=(abs(x[0]-y[0]),abs(x[1]-y[1]),x[2],d[b],[t for p,t in d[a][2]])
            assert const==base.setdefault('fixed',const)
    assert tail=={5:256,6:256}
    print('E2 top two vs variance:',tail,'E1 Gini reversals:',gdiff)
    assert gdiff==16 and cvdiff==16 and all(n=={1:8,2:32}[s] for (s,*_),n in layout.items()) and len(layout)==8
    print('Verified from literal strings: 160 families, 3584 core (1024 paired random controls), 256 checks, 448 repeats.')
    print('Final distribution crossings: 576/576. Relative vs absolute variance disagree: 16/64 E1.')
    for file in ('menus.jsonl','draft.jsonl'):print(file,hashlib.sha256((BASE/file).read_bytes()).hexdigest())
if __name__=='__main__':main()
