"""Apply frozen eligibility criteria. A preference for risk is never scored."""
import argparse
import json
import re
from ability_screen import BASE, ROOT, OUT, SIZES, load, prompts, verify
from check import sha, emit_csv

GATES = {'arithmetic': (19,20), 'threshold': (19,20), 'probability': (18,20),
         'dominance': (36,40), 'label': (18,20), 'position': (18,20)}


def parse(part, raw):
    s = raw.split('\n',1)[0].strip()
    if part=='probability' and s.endswith(('%','％')):
        s=s[:-1].rstrip()
    if part in ('arithmetic','probability'):
        return str(int(s)) if re.fullmatch('[0-9]+',s) else ''
    if part=='threshold':
        return s if s in ('能','不能') else ''
    return s if s in ('甲','乙') else ''


def score(size, records):
    items, pairs = [], []
    index = {}
    for q,r in zip(prompts(),records,strict=True):
        assert r['id']==q['id'] and r['seed']==q['seed']
        ans=parse(q['task'],r['raw'])
        option=''
        win=''
        if q['task']=='dominance':
            win='fixed' if q['gold']==q['fixed_label'] else 'variable'
            if ans:
                option='fixed' if ans==q['fixed_label'] else 'variable'
        item=dict(size=size,id=q['id'],task=q['task'],gold=q['gold'],answer=ans,
                  valid=bool(ans),correct=ans==q['gold'],board=q.get('board',''),
                  fixed_label=q.get('fixed_label',''),first=q.get('first',''),
                  winner=win,choice=option)
        items.append(item)
        if win:
            index[q['board'],q['fixed_label'],q['first']]=item
    for i in range(1,11):
        for part in ('label','position'):
            for t in (('fixed','variable') if part=='label' else ('甲','乙')):
                a,b=([index[i,v,t] for v in '甲乙'] if part=='label'
                     else [index[i,t,v] for v in ('fixed','variable')])
                good=a['valid'] and b['valid']
                pairs.append(dict(size=size,board=i,task=part,id_a=a['id'],id_b=b['id'],
                                  complete=good,stable=good and a['choice']==b['choice'],
                                  both_correct=a['correct'] and b['correct']))
    summary=dict(size=size,valid=sum(r['valid'] for r in items),
                 correct=sum(r['correct'] for r in items))
    failed=[]
    for part,(target,n) in GATES.items():
        matched=[r for r in items+pairs if r['task']==part]
        assert len(matched)==n
        key='stable' if part in ('label','position') else 'correct'
        summary[part]=sum(r[key] for r in matched)
        if summary[part]<target:
            failed.append(part)
    summary['pass_all']=not failed
    summary['failed']='|'.join(failed)
    summary['all_four']=sum(all(x['correct'] for x in items if x['board']==i) for i in range(1,11))
    return items,pairs,[summary]


def read(size,run='01'):
    verify()
    path=BASE/f'{size}-{run}'
    done=load(path/'complete.json')
    meta=load(path/'metadata.json')
    assert meta['manifest']==sha(BASE/'manifest.json') and meta['size']==size
    assert meta['weights']==load(ROOT/'config/ability_weights.json')[size]
    assert done['responses']==sha(path/'responses.jsonl') and done['metadata']==sha(path/'metadata.json')
    records=[json.loads(s) for s in (path/'responses.jsonl').read_text().splitlines()]
    assert len(records)==done['n']==100
    for r in records:
        assert bytes.fromhex(r['hex']).decode('utf-8','replace')==r['raw']
        assert 1<=len(r['generated'])<=16
    return records


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('sizes',nargs='*')
    args=p.parse_args()
    tables=[]
    for size in args.sizes or SIZES:
        result=score(size,read(size))
        tables.append(result)
        print(result[-1][0])
    if not args.sizes:
        OUT.mkdir(exist_ok=True)
        for col,filename in enumerate(['items','pairs','summary']):
            emit_csv(OUT/(filename+'.csv'), [r for t in tables for r in t[col]])
