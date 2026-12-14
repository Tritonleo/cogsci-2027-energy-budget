"""Independently reconstruct the Windows branch from literal stimuli and replies."""
import csv
import json
import re
from collections import Counter,defaultdict
from pathlib import Path
import sys
from design import ROOT
from check import sha,emit_csv
from summarize import read_jsonl
from score_retest import first_line,read_run,decode,evaluate_choices,evaluate_arithmetic
from retest_design import SOURCE
sys.path.insert(0,str(ROOT/'experiments/threshold_choice'))
import run_pilot as rp
from analyze_pilot import RUNS,OUT

def csvread(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def rawtext(r):
    return r['raw']['choices'][0]['message']['content']
def load(path):
    return json.loads(path.read_text())

def score_prompt(text):
    head,*lines,tail=text.splitlines()
    b,k,goal,n=map(int,re.findall(r'\d+',head))
    assert goal==120 and n==20
    result=[]
    for line in lines:
        deck=[int(g) for g,m in re.findall(r'收益(\d+)有(\d+)张',line) for _ in range(int(m))]
        assert len(deck)==n
        count=sum(b+v-k>=goal for v in deck)
        if '能达标的卡有' in line:assert line.endswith(f'能达标的卡有{count}张。')
        result.append(count)
    assert len(result)==1 or result[0]!=result[1]
    return result

def audit_windows():
    path=ROOT/'results/retest-7b-win-01'
    out=ROOT/'reports/retest-windows'
    end=load(path/'complete.json')
    meta=load(path/'metadata.json')
    assert meta['system']=='Windows' and end['responses_sha256']==sha(path/'responses.jsonl')
    assert meta['config']==load(ROOT/'results/retest-7b-01/metadata.json')['config']
    assert meta['prompts_sha256']==sha(SOURCE) and meta['runner']['sha256']==sha(ROOT/meta['runner']['path'])
    linux=read_run('7B')[0]
    arch=csvread(out/'7B/scored.csv')
    table=[];windows=[]
    for q,r,l,s in zip(read_jsonl(SOURCE),read_jsonl(path/'responses.jsonl'),linux,arch,strict=True):
        assert q['id']==r['id']==s['id']==l['id'] and q['seed']==r['seed']==l['seed']
        t=first_line(rawtext(r))
        a=decode(q,t)
        assert a and t==s['token'] and s['answer']==a
        assert (a==l['gold'])==(s['correct']=='True')
        windows.append(l|dict(token=t,answer=a,first=(a=='variable')==q.get('variable_first') if 'variable_first' in q else None,correct=a==l['gold']))
        table.append(dict(id=q['id'],block=q['block'],linux=l['token'],windows=t,same=t==l['token']))
    assert len(table)==144
    for calc,archived in zip(evaluate_choices('7B',windows),[z for z in csvread(out/'choice.csv') if z['size']=='7B'],strict=True):
        for k,v in calc.items():assert str(v if v is not None else '')==archived[k],(k,v,archived[k])
    assert evaluate_arithmetic('7B',windows)==evaluate_arithmetic('7B',linux)
    assert not load(out/'decision.json')['ready_for_freeze']
    return table

def audit_branch():
    base,given=rp.materials()
    items={x['id']:x for x in base+given}
    planned=rp.build_rows(base,given)
    components=[];summaries=[]
    for size,run in RUNS.items():
        path=ROOT/'results'/run
        meta=load(path/'metadata.json')
        end=load(path/'complete.json')
        assert meta['size']==size and meta['script_sha256']==sha(Path(rp.__file__))
        assert meta['engine']['sha256']==load(ROOT/'results/retest-7b-win-01/metadata.json')['server_sha256']
        for f,h in meta['materials'].items():assert sha(rp.HERE/'materials'/f)==h
        allrows=read_jsonl(path/'responses.jsonl')
        assert end['n']==len(allrows)==120 and end['errors']==0
        for rec,q in zip(allrows,planned,strict=True):
            assert all(rec[k]==q[k] for k in ('id','seed','variant'))
            assert rec['raw']['model']==meta['config']['model']
            assert rec['raw']['usage']['prompt_tokens_details']['cached_tokens']==0
        for variant in ('base','given'):
            file=path/('responses_'+variant+'.jsonl')
            assert sha(file)==end['responses_sha256'][variant]
            filtered=read_jsonl(file)
            assert filtered==[r for r in allrows if r['variant']==variant]
            d=defaultdict(dict)
            for r in filtered:
                q=items[r['id']]
                vals=score_prompt(q['prompt'])
                token=first_line(rawtext(r))
                if len(vals)==1:
                    assert int(q['gold'])==vals[0]
                    ok=bool(re.fullmatch(r'[0-9]{1,3}',token))
                    components.append(dict(size=size,state=q['state'],probe=q['probe'],id=q['id'],gold=vals[0],
                        token=token,valid=ok,in_range=ok and int(token)<=20,correct=ok and int(token)==vals[0],
                        finish=r['raw']['choices'][0]['finish_reason']))
                else:
                    a,b=[t[0] for t in q['prompt'].splitlines()[1:3]]
                    gold=a if vals[0]>vals[1] else b
                    assert gold==q['gold'] and token in ('甲','乙')
                    d[q['state']][q['option0_first'],q['label_for_0']]=(token==gold,token==a,token=='乙')
            assert len(d)==12 and all(len(z)==4 for z in d.values())
            ans=[a for z in d.values() for a in z.values()]
            cnt=[r for r in components if r['size']==size and variant=='base']
            row=dict(model=size,variant=variant,valid=len(ans),correct=sum(a[0] for a in ans),first=sum(a[1] for a in ans),
                    yi=sum(a[2] for a in ans),order_same=sum(z[0,m][0]==z[1,m][0] for z in d.values() for m in '甲乙'),
                    label_same=sum(z[f,'甲'][0]==z[f,'乙'][0] for z in d.values() for f in (0,1)),
                    comp_valid=sum(a['valid'] for a in cnt),comp_correct=sum(a['correct'] for a in cnt))
            orig=next(r for r in csvread(OUT/'summary.csv') if r['model']==size and r['variant']==variant)
            assert all(str(v)==orig[k] for k,v in row.items())
            row.update(all_four=sum(all(a[0] for a in z.values()) for z in d.values()),
                       in_range=sum(a['in_range'] for a in cnt),capped=sum(a['finish']=='length' for a in cnt))
            summaries.append(row)
    return components,summaries

if __name__=='__main__':
    if not __debug__:raise ValueError('Assertions required')
    pairs=audit_windows()
    counts,summary=audit_branch()
    emit_csv(ROOT/'reports/retest-windows/platform_pairs.csv',pairs)
    emit_csv(OUT/'components.csv',counts)
    emit_csv(OUT/'recount.csv',summary)
    print('Identical responses:',sum(r['same'] for r in pairs))
    for s in summary:print(s)
