"""Independent audit of rendered Chinese prompts and exact certificates. Standard library."""
from collections import Counter
import csv
from itertools import combinations, permutations
import json
from pathlib import Path
import re
import sys

DATA = Path(sys.argv[1])
def read(file):
    return [json.loads(x) for x in (DATA/file).read_text().splitlines()]

keys = list(csv.DictReader((DATA/'map.csv').open(encoding='utf-8-sig')))
items = read('items.jsonl')
assert len(keys)==len(items)==464
all_text = {k:(DATA/(k+'.md')).read_text() for k in ('T','T2','K','K5','Q')}
stats = Counter()
for item,key in zip(items,keys):
    assert item['id']==key['id']
    tag,control,mode,profiles,who,layout=item['id'].split('-')
    text=item['prompt']
    assert text.replace('\n\n','\n').replace('\n','\n\n') in all_text[tag]
    p=key['person']
    assert text.split('\n')[-1].count(p)>0
    c={n:tuple(map(int,v.split('、'))) for n,v in re.findall(r'(.)可得([0-9、]+)份',text)}
    assert len(c)==(10 if tag in ('K','K5','Q') else 8)
    assert all(sorted(v)==list(v) for v in c.values())
    def dom(i,j):
        return all(a>=b for a,b in zip(c[i],c[j])) and c[i]!=c[j]
    pairs = {(i,j) for i,j in permutations(c,2) if dom(i,j)}
    if tag=='Q':
        assert not pairs
    used=[]
    rows=[r for r in text.splitlines() if r.startswith('第')]
    assert len(rows)==(4 if tag in ('K','K5','Q') else 2)
    for r in rows:
        chosen=re.search('(?:选了|分配了)(.)。',r)[1]
        options=re.findall('(小.)可用(.)和(.)',r)
        assert len(options)==2
        for owner,a,b in options:
            assert a!=b and chosen in (a,b) and not dom(a,b) and not dom(b,a)
            if owner==p and '选了' in r:
                used.append((chosen,a if b==chosen else b))
    if control=='F' and tag in ('K','K5','Q'):
        assert {x for x,y in used}==set('松兰茶柳') and {y for x,y in used}==set('竹梅桂柏')
    pairs.update(used)
    for mid in c:
        pairs |= {(i,j) for i in c for j in c if (i,mid) in pairs and (mid,j) in pairs}
    assert all(i!=j for i,j in pairs)
    weak='甲' if ('甲','乙') in pairs else '乙' if ('乙','甲') in pairs else '丙'
    assert weak==key['weak'],(key,weak)
    if tag in ('K','K5','Q'):
        # Search every subset of two stated choices for a certificate in either direction.
        possible=set()
        for i,j in combinations(used,2):
            for x,y in [('甲','乙'),('乙','甲')]:
                up=sorted(c[x]+c[i[1]]+c[j[1]])
                down=sorted(c[y]+c[i[0]]+c[j[0]])
                if all(a>b for a,b in zip(up,down)):
                    possible.add(x)
        assert len(possible)<=1 and next(iter(possible),'丙')==key['eu']
    assert key['answer']=={'E':key['eu'],'W':weak}.get(mode,'')
    stats[(tag,mode)]+=1

raw = read('audit.jsonl')
for r in raw:
    if r['design'] not in ('K','K5','Q'):
        continue
    orig=next(item['prompt'] for item in items if item['id']==r['design']+'-F-P-LH-1-0')
    catalogue={n:tuple(map(int,v.split('、'))) for n,v in re.findall(r'(.)可得([0-9、]+)份',orig)}
    data={k:catalogue[n] for k,n in zip('abmnMNCDAB','松兰茶柳竹梅桂柏甲乙')}
    for order,seq in r['strict_orders'].items():
        if seq:
            assert set(seq)==set(data) and seq.index(order[0])<seq.index(order[1])
            for i,j in r['dominance']+r['usable']:
                assert seq.index(i)<seq.index(j)
    for opt,u in r['utility_witness'].items():
        if not u:
            continue
        points=sorted((int(x),y) for x,y in u.items())
        assert all(x[1]<y[1] for x,y in zip(points,points[1:]))
        val={k:sum(u[str(x)] for x in t) for k,t in data.items()}
        assert all(val[i]>=val[j] for i,j in r['usable'])
        assert val[opt]>val['B' if opt=='A' else 'A']
print(len(items),'rendered prompts audited. All supplied order and utility witnesses verified.')
print(dict(stats))
