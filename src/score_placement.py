"""Descriptive analysis only. No additions to the formal readiness gates."""
import json
import sys
from check import sha,emit_csv
from placement import verify_material,DIR,FILE,OUT,DOC
from retest_design import PLAN
from score_retest import read_run,first_line
from summarize import read_jsonl
from design import ROOT

def read(size):
    verify_material()
    path=DIR/size
    raw=path/'responses.jsonl'
    meta=json.loads((path/'metadata.json').read_text())
    end=json.loads((path/'complete.json').read_text())
    assert end['n']==32 and end['sha256']==sha(raw)
    source=ROOT/'results'/PLAN['models'][size]
    ref=json.loads((source/'metadata.json').read_text())
    assert meta['config']==ref['config']|dict(stage='exploratory_instruction_placement')
    assert meta['server_sha256']==ref['server_sha256']
    assert meta['size']==size and meta['prompts_sha256']==sha(FILE)
    assert meta['plan_sha256']==sha(DOC) and meta['script_sha256']==sha(ROOT/'src/placement.py')
    tail={q['id']:q for q in read_run(size)[0]}
    ids=set()
    table=[]
    for q,p in zip(read_jsonl(FILE),read_jsonl(raw),strict=True):
        old=tail[q['anchor']]
        assert q['id']==p['id'] and q['seed']==old['seed']==p['seed']
        data=p.get('raw')
        new=''
        if data:
            assert data['model']==meta['config']['model']
            assert data['system_fingerprint'].endswith(meta['config']['engine_commit'])
            assert data['usage']['prompt_tokens_details']['cached_tokens']==0
            assert data['id'] not in ids
            ids.add(data['id'])
            new=first_line(data['choices'][0]['message']['content'])
        last=lambda text:[s for s in text if s in '甲乙'][-1]
        a,b=last(old['prompt']),last(q['prompt'])
        x,y=q['prompt'].splitlines()[1:3]
        assert y[0]==b
        gold=next(t[0] for t in (x,y) if ('概率' in t)==(old['gold']=='variable'))
        table.append(dict(size=size,id=q['id'],anchor=q['anchor'],seed=q['seed'],cue=q['cue'],
              group='conflict' if a!=b else 'agree',instruction=a,second=b,best=gold,
              tail=old['token'],head=new,tail_valid=old['status']=='valid',head_valid=new in ('甲','乙'),
              technical_missing=not data))
    return table

def describe(size,table):
    stats=[]
    for group in ('conflict','agree','all'):
        rows=[r for r in table if group=='all' or r['group']==group]
        assert len(rows)==(32 if group=='all' else 16)
        assert sum(r['best']==r['second'] for r in rows)==len(rows)//2
        paired=[r for r in rows if r['tail_valid'] and r['head_valid']]
        res=dict(size=size,group=group,planned=len(rows),complete=len(paired),
                 changed=sum(r['tail']!=r['head'] for r in paired),
                 first_to_second=sum(r['tail']!=r['second']==r['head'] for r in paired),
                 second_to_first=sum(r['tail']==r['second']!=r['head'] for r in paired))
        assert res['changed']==res['first_to_second']+res['second_to_first']
        for pos in ('tail','head'):
            v=[r for r in rows if r[pos+'_valid']]
            res[pos+'_valid']=len(v)
            res[pos+'_yi']=sum(r[pos]=='乙' for r in v)
            for target in ('instruction','second','best'):
                res[pos+'_'+target]=sum(r[pos]==r[target] for r in v)
            res[pos+'_latest']=res[pos+('_instruction' if pos=='tail' else '_second')]
        stats.append(res)
    return stats

if __name__=='__main__':
    if not __debug__:raise ValueError('Assertions required')
    sizes=sys.argv[1:] or list(PLAN['models'])
    items=[];summary=[]
    for size in sizes:
        data=read(size)
        items.extend(data)
        summary.extend(describe(size,data))
    if sizes==list(PLAN['models']):
        OUT.mkdir(exist_ok=True,parents=True)
        emit_csv(OUT/'items.csv',items)
        emit_csv(OUT/'summary.csv',summary)
    for row in summary:print(row)
