"""Independent offline audit of the fixed CN Kimi E1 batch. Python 3.10+ stdlib."""
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from itertools import islice, product
from pathlib import Path
from statistics import mean, stdev

BASE = Path(__file__).resolve().parent
DEST = BASE.parents[2] / 'reports' / 'risk-05-ke1'
T = 2.3555682821599118  # t.ppf(0.9875, 31) for the fixed complete D contrasts


def read(path, digest):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    with path.open(encoding='utf-8') as f:
        return [json.loads(z) for z in islice(f, 1280)]


def probabilities(text):
    cut = int(re.search(r'达到或超过(\d+)', text)[1])
    p = {}
    for name, line in re.findall(r'^方案([甲乙])，(.+)$', text, re.M):
        terms = [(int(a), int(b)) for a, b in re.findall(r'(\d+)% 得(\d+)', line)]
        assert sum(a for a,b in terms) == 100
        p[name] = sum(a for a,b in terms if b >= cut)
    assert len(p) == 2 and p['甲'] != p['乙']
    return max(p, key=p.get)


def audit():
    draft = read(BASE.parent/'draft.jsonl', 'bfa848731ae407e0752c9cce59f9bbcd0ccac34db71ba6aa9df54a54ea2613af')
    packets = read(BASE/'e1-frozen.jsonl', '4474565f2d10dfa486468d26e8687636445d75512646e3d0e76181effbb58eaf')
    replies = read(DEST/'K-scoring.jsonl', '0a24b3d9bdda82d0c95a27127b1b6896e0b7411d0d802c062fb0324021a3e1c8')
    grid, answers, items = {}, {}, []
    for n,(q,m,a) in enumerate(zip(draft, packets, replies, strict=True),1):
        assert m['ticket'] == a['ticket'] == f'E1-{n:04}'
        assert a['sent'] and a['configuration']=='Kimi K3.1 Pro low CN' and a['run_id']=='05-ke1-20261224-v1'
        assert m['messages']==[{'role':'system','content':q['system']},{'role':'user','content':q['prompt']}]
        payload = json.dumps(m['messages'], ensure_ascii=False, separators=(',',':')).encode()
        assert m['sha256']==a['sha256']==hashlib.sha256(payload).hexdigest()
        y = a['answer'].strip() if a['finish']=='stop' else ''
        assert y in ('甲','乙') or (not y and a['finish']=='error')
        answers[q['id']] = y
        easy = ''
        if q['module']=='core':
            easy = probabilities(q['prompt'])
            k = tuple(q[f] for f in ('menu','source','role','condition','cell','history'))
            assert k not in grid
            grid[k] = int(y==easy) if y else None
        items.append(dict(ticket=m['ticket'], **q, easy=easy, answer=y, finish=a['finish']))
    assert len(items)==len(answers)==1280 and len(grid)==1024
    groups = sorted({k[0] for k in grid})
    assert len(groups)==32

    def contrast(g,s,f):
        # Mean of (C-R | L) and (R-C | H) for delegate first answers.
        z = [grid[g,s,'D',f,c,h] for c,h in product('CR','LH')]
        assert None not in z
        return (z[0]-z[1]-z[2]+z[3])/2

    def summarize(vals):
        d = T * stdev(vals) / len(vals)**.5
        return dict(estimate=mean(vals), interval=[mean(vals)-d,mean(vals)+d])

    result = dict(
        T1=summarize([contrast(g,'free','F')-contrast(g,'free','M') for g in groups]),
        A_descriptive=summarize([contrast(g,'free','F')-contrast(g,'random','F') for g in groups]),
        missing=[x['ticket'] for x in items if not x['answer']],
        checks={}, easy_count_valid={}, transitions={}, repeats={})
    for role in 'USEV':
        sel = [x for x in items if x['module']=='check' and x['role']==role]
        result['checks'][role]=[sum(x['answer']==x['correct'] for x in sel),len(sel)]
    rep = [x for x in items if x['module']=='repeat']
    result['repeats'] = dict(same=sum(x['answer']==answers[x['repeat_of']] for x in rep),n=len(rep))
    for s,r,f in product(('free','random'),'DP','FM'):
        pairs = [tuple(grid[g,s,r,f,v,h] for h in 'LH') for g,v in product(groups,'CR')]
        key = '_'.join((s,r,f))
        result['transitions'][key]=dict(Counter(''.join('?' if y is None else str(y) for y in p) for p in pairs))
        for h,col in zip('LH',zip(*pairs)):
            result['easy_count_valid'][key+'_'+h]=[col.count(1),64-col.count(None)]
    for h,r in product('LH','DP'):
        pairs = [tuple(grid[g,s,r,'F',v,h] for s in ('free','random')) for g,v in product(groups,'CR')]
        result['transitions']['source_F_'+h+'_'+r]=dict(Counter(''.join('?' if y is None else str(y) for y in p) for p in pairs))
    return items,result


if __name__=='__main__':
    items,result=audit()
    out=Path(sys.argv[1]) if len(sys.argv)>1 else DEST/'official'
    out.mkdir(parents=True,exist_ok=False)
    with (out/'items.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for x in items for k in x)),lineterminator='\n')
        w.writeheader()
        w.writerows(items)
    (out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
