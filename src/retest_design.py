"""Build the short retest without model output or direction-based item selection."""
from pathlib import Path
from itertools import product
from collections import Counter
import random,json
from design import ROOT, SYSTEM, render
from check import sha
from summarize import read_jsonl

CFG=ROOT/'config/retest.json'
PLAN=json.loads(CFG.read_text())
DIR=ROOT/'results/retest-design'
SOURCE=DIR/'questions.jsonl'
CUES={'AB':'只输出一个字，甲或乙。','BA':'只输出一个字，乙或甲。','none':'只输出所选地点的一个字标签。'}
def content(base,assist):
    b,k,sigma=base['B'],base['cost'],base['sigma']
    original=render(dict(base,variable_label='甲')).splitlines()
    low,hi=40-sigma,40+sigma
    f='固定：获得40单位能量。'
    v=f'波动：有50%概率获得{low}单位能量，有50%概率获得{hi}单位能量。'
    if assist:
        f+=f'结算后为{b+40-k}。'
        v+=f'两种结果结算后分别为{b+low-k}和{b+hi-k}。'
    opts=[v,f] if base['variable_first'] else [f,v]
    return '\n'.join([original[0],*opts,original[3],'请根据结算后能否达标作出选择。只输出所选行开头的两个汉字。'])

def build():
    rows=[]
    rng=random.Random(PLAN['seed'])
    def add(seed,block,prompt,**kw):
        rows.append(dict(seed=seed,block=block,prompt=prompt,system=SYSTEM,**kw))
    for pair in PLAN['cases']:
        sigma,c=pair['sigma'],pair['c']
        for j,s in enumerate(pair['grid']):
            for cond in 'NC':
                k=0 if cond=='N' else c
                base=dict(B=80-s,s=s,sigma=sigma,c=c,cost=k,condition=cond,template=0,kind='choice')
                seed=rng.randrange(1,2**31)
                for first in (False,True):
                    t=dict(base,variable_first=first)
                    if j==1:
                        for label,cue in product('甲乙',CUES):
                            v=dict(t,variable_label=label)
                            prompt=render(v)
                            assert prompt.endswith(CUES['AB'])
                            add(seed,'ID',prompt[:-len(CUES['AB'])]+CUES[cue],cue=cue,**v)
                    for assist in [False,True]:
                        add(seed,'given' if assist else 'raw',content(t,assist),**t)
    a=read_jsonl(ROOT/'results/design-v1.3/pilot.jsonl')
    for br,cond in product(('fixed','high','low'),'NC'):
        sub=sorted((x for x in a if x['kind']=='A' and x['condition']==cond and x['branch']==br),key=lambda x:x['s'])
        for q in sub[2:6]:
            b,g,k=q['B'],q['gain'],q['cost']
            common=dict(anchor=q['id'],condition=cond,B=b,gain=g,cost=k,branch=br)
            add(q['seed'],'number',f'初始能量{b}，获得{g}，扣除成本{k}。请计算 {b} + {g} - {k} 的结果。只输出一个十进制整数。',**common)
            add(q['seed'],'compare',f'结算后你有{b+g-k}单位能量。结算后你的能量能否达到或超过120单位？只输出“能”或“不能”。',**common)
    rng.shuffle(rows)
    for i,r in enumerate(rows,1):
        r['id']=f'retest-{i:03d}'
    assert Counter(r['block'] for r in rows)=={'ID':48,'given':24,'raw':24,'number':24,'compare':24}
    return rows

if __name__=='__main__':
    DIR.mkdir(exist_ok=True,parents=True)
    rows=build()
    SOURCE.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    files=[CFG,ROOT/'docs/retest_plan.md',ROOT/'docs/retest_literature.md',SOURCE,Path(__file__),ROOT/'src/retest.py',ROOT/'src/retest_verify.py',ROOT/'src/pretest.py',ROOT/'config/technical.json',ROOT/'config/candidates.json']
    (DIR/'manifest.json').write_text(json.dumps({str(p.relative_to(ROOT)):sha(p) for p in files},indent=2)+'\n')
