"""Read the prompts literally; independent of the choice renderer."""
from collections import Counter
import re
from oracle import evaluate
from retest_design import CUES

def digits(x):
    return list(map(int,re.findall('[0-9]+',x)))

def check(r):
    text=r['prompt']
    b,k=r['B'],r['cost']
    if r['block'] in ['number','compare']:
        g=r['gain']
        total=b+g-k
        assert digits(text)==([b,g,k,b,g,k] if r['block']=='number' else [total,120])
        return str(total) if r['block']=='number' else ('能' if total>=120 else '不能')
    header,x,y,fee,last=text.splitlines()
    assert digits(header)==[b,120] and digits(fee)==[k] and b==80-r['s']
    assert k==(0 if r['condition']=='N' else r['c'])
    v,f=(x,y) if '概率' in x else (y,x)
    assert r['variable_first']==(v==x)
    if r['block']=='ID':
        assert v[0]==r['variable_label'] and {x[0],y[0]}==set('甲乙')
        assert last.endswith(CUES[r['cue']])
    else:
        assert f.startswith('固定：') and v.startswith('波动：')
    sigma=r['sigma']
    gold=evaluate(b,sigma,k)
    assist=r['block']=='given'
    assert digits(f)==[40]+([gold['final_fixed']] if assist else [])
    assert digits(v)==[50,40-sigma,50,40+sigma]+([gold['final_low'],gold['final_high']] if assist else [])
    assert gold['best']!='tie'
    return gold['best']

def verify(rows):
    if not __debug__:
        raise ValueError('Requires Python assertions')
    assert len(rows)==len({x['id'] for x in rows})==144
    counts=Counter()
    for r in rows:
        answer=check(r)
        counts[r['block'],r.get('cue',''),answer]+=1
    assert all(counts['ID',c,b]==8 for c in CUES for b in ('variable','fixed'))
    assert all(counts[d,'',b]==12 for d in ['raw','given'] for b in ['variable','fixed'])
    assert counts['compare','','能']==counts['compare','','不能']==12
    assert len({x['prompt'] for x in rows if x['block']=='ID'})==48
    for sigma in (20,30):
        for cond in 'NC':
            block=[r for r in rows if r['block']=='ID' and r['sigma']==sigma and r['condition']==cond]
            assert len({(r['variable_first'],r['variable_label'],r['cue']) for r in block})==12
            assert len({r['seed'] for r in block})==1
    return True
