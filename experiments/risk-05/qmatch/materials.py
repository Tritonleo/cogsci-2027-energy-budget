"""Only the 16 new source checks. Does not read historical responses."""
from pathlib import Path
from itertools import permutations,product
from collections import Counter
from statistics import mean,pvariance
import sys,random,re
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent))
from stimuli import history

KEY={'self':'本人','random':'抽签','forced':'设备限制'}
def design():
    allq=[]
    orders=list(permutations(KEY.values()))
    # Make each keyword appear in each position 5 or 6 times. Hold order fixed within a group.
    orders=orders*2+[orders[i] for i in [0,3,4,5]]
    rand=random.Random(512347)
    rand.shuffle(orders)
    for i,(story,wording,fmt,high) in enumerate(product(range(2),repeat=4)):
        name=['小林','小宁','小许','小沈'][2*(story^fmt)+(wording^high)]
        title,unit=[('验收合格的样品','份'),('验收入库的货物','箱')][story]
        role='H' if high else 'L'
        m=dict(id=f'm.{7201+i}',study=2,story=story,name=name,format=fmt,
               wording=wording,reverse=story^wording^high)
        lines=history(m,role,'free').splitlines()[1:]
        for ln in lines:
            values={k:list(map(int,v.split('或'))) for k,v in re.findall(r'([竹松梅兰])可得到([0-9或]+)',ln)}
            assert len(values)==2 and len({mean(v) for v in values.values()})==1
            assert len({pvariance(v) for v in values.values()})==2
            chosen=re.search('当次采用了(.)',ln)[1]
            assert (max if high else min)(values,key=lambda n:pvariance(values[n]))==chosen
        versions=[
          [f'过去两次，两个方案都可用，由{name}自己决定采用哪一个。',
           f'过去两次，两个方案都可用，由系统等概率抽签决定，{name}不能选择。',
           f'过去两次，设备限制使当时只有实际采用的方案可用，{name}不能选择。'],
          [f'过去两次，{name}都能在两个可用方案中自主选定一个。',
           f'过去两次，{name}都没有选择权，系统从两个可用方案中随机抽取一个，机会相等。',
           f'过去两次，{name}都没有选择权，每次另一方案均因设备限制无法使用。']]
        opts='、'.join('“'+o+'”' for o in orders[i])
        for j,(source,answer) in enumerate(KEY.items()):
            sentence=versions[wording][j]+'下面每个方案列出的结果机会均等，没有记录实际结果。'
            question='\n'.join([f'这项工作按{title}数量结算，单位为“{unit}”。',sentence,*lines,
                                  f'过去两次，实际采用哪一项是由谁或什么决定的？请从{opts}中选一个词作答。'])
            allq.append(dict(item=f'G{i+1:02d}'+'SRD'[j],group=i+1,source=source,key=answer,history=role,
                 story=story,wording=wording,fmt=fmt,slot=1+orders[i].index(answer),question=question))
    assert len(set(x['question'] for x in allq))==48
    assert len(set(tuple(x['question'].splitlines()[2:4]) for x in allq))==16
    for s in KEY:assert sorted(Counter(x['slot'] for x in allq if x['source']==s).values())==[5,5,6]
    return allq
def blocks():
    rows=design()
    rand=random.Random(512348)
    groups=list(range(16))
    rand.shuffle(groups)
    turns=[[] for _ in range(3)]
    for n,g in enumerate(groups):
        for j in range(3):turns[(n+j)%3].append(rows[g*3+j])
    for t in turns:rand.shuffle(t)
    return [x for t in turns for x in t]
