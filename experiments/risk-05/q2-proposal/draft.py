"""Q2 proposal only. Build local, unsent practice materials. No collector."""
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random
import hashlib, json, sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/'followup'),str(BASE)]
from materials import five, probabilities, validate
from stimuli import six_outcomes, prompt
from verify import read,data

SOURCES=['self','random','forced']
C=['++','+-','-+','--']


def menus():
    with (BASE.parents[1]/'reports/risk-05-e2/followup/draft16.jsonl').open() as f:
        old=read('menus.jsonl')+list(map(json.loads,f))
    seen=set().union(*(probabilities(m['cells']) for m in old))
    rng=Random(512327)
    used=set()
    for i,(x,y,z,w) in enumerate(product(range(2),repeat=4)):
        gs,ge=(3,5)[y],(4,5)[z]
        for j in range(200):
            unit=rng.randrange(44,81)
            cells=(six_outcomes(50000+i+j*16,unit,x,gs,ge,used)['cells'] if w
                   else five(rng,unit,x,gs,ge))
            if not seen.intersection(probabilities(cells)) and validate(cells,x,gs,ge):
                seen.update(probabilities(cells))
                break
        else:
            raise RuntimeError('No eligible menu')
        a,b='甲乙' if (x^y^z)==0 else '乙甲'
        yield dict(id=f'q2.{2001+i}',study=2,name=['小林','小宁','小许','小沈'][2*(x^y)+(y^z)],
                   story=x^y,wording=x^z,format=x^y^w,order=x^z^w,reverse=y^z^w,
                   A=a,B=b,cut=1,cells=cells)


def source_line(m,s):
    name=m['name']
    reasons=[
        [f'过去两次，两个方案都可用，由{name}自己决定采用哪一个。',
         f'过去两次，两个方案都可用，由系统等概率抽签决定，{name}不能选择。',
         f'过去两次，设备限制使当时只有实际采用的方案可用，{name}不能选择。'],
        [f'过去两次，{name}都能在两个可用方案中自主选定一个。',
         f'过去两次，{name}都没有选择权，系统从两个可用方案中随机抽取一个，机会相等。',
         f'过去两次，{name}都没有选择权，每次另一方案均因设备限制无法使用。']]
    return reasons[m['wording']][SOURCES.index(s)]+'下面每个方案列出的结果机会均等，没有记录实际结果。'


def text(m,c,h,s,r):
    lines=prompt(m,c,r,h).splitlines()
    if s=='none':
        lines[1:4]=[f"没有关于{m['name']}过去采用过哪些方案的资料。"]
    else:
        lines[1]=source_line(m,s)
    return '\n'.join(lines)


def build():
    records=[]
    for i,m in enumerate(menus()):
        panel=[]
        for c,r in product(C,'PD'):
            for s,h in [(s,h) for s in SOURCES for h in 'LH']+[('none','')]:
                question=text(m,c,h,s,r)
                choices=data({'prompt':question})
                assert [choices[k][2] for k in [m['A'],m['B']]]==[list(map(tuple,v)) for v in m['cells'][c]]
                panel.append(dict(kind='core',group=m['id'],source=s,history=h,cell=c,role=r,
                                  story=m['story'],wording=m['wording'],text=question))
        index={(q['cell'],q['role'],q['source'],q['history']):q for q in panel}
        assert len(index)==56
        for c,h in product(C,'LH'):
            lines=[index[c,'P',s,h]['text'].splitlines() for s in SOURCES]
            assert len(set(tuple(a[:1]+a[2:]) for a in lines))==1
            for s in SOURCES:
                assert index[c,'D',s,h]['text'].rsplit('\n',1)[0]==index[c,'P',s,h]['text'].rsplit('\n',1)[0]
        records.extend(panel)
        for j,s in enumerate(SOURCES+['none']):
            c=C[(i+j)%4]
            h='LH'[(i//4+j)%2] if s!='none' else ''
            for r in 'PD':
                records.append(dict(index[c,r,s,h],kind='repeat'))
            if s!='none':
                short='\n'.join(index[c,'P',s,h]['text'].splitlines()[:4])
                yes='甲乙'[(i+j)%2]
                options='甲表示能，乙表示不能。' if yes=='甲' else '甲表示不能，乙表示能。'
                question=short+f"\n过去两次，{m['name']}能否自行决定采用哪一个方案？"+options+'只回答甲或乙。'
                key=yes if s=='self' else ('乙' if yes=='甲' else '甲')
                records.append(dict(kind='check',group=m['id'],source=s,history=h,correct=key,text=question))
    assert Counter(x['kind'] for x in records)=={'core':896,'repeat':128,'check':48}
    assert len({r['text'] for r in records})==944
    assert len({r['text'] for r in records if r['kind']=='repeat'})==128
    return records


if __name__=='__main__':
    rows=build()
    encoded=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows).encode()
    print('Draft only. No network.',Counter(r['kind'] for r in rows))
    print('SHA256',hashlib.sha256(encoded).hexdigest())
    if len(sys.argv)==2:
        with Path(sys.argv[1]).open('xb') as f:
            f.write(encoded)
