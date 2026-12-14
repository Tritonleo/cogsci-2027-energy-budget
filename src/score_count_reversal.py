"""Test the pre-specified card/label template against new numerical reversals."""
import json,sys
from pathlib import Path
from check import sha,emit_csv
from design import ROOT
from summarize import read_jsonl
from count_reversal import PLAN,DIR,OUT,FILE,DOC,verify_material
from score_goal_switch import trial_table,load,first_line

def label_for_card(q):
    return '甲乙'[q['goal']^(q['rule'] if q['kind']=='reward' else 0)]

def observations(size):
    if not __debug__:raise ValueError('Assertions required')
    verify_material()
    p=DIR/size
    m=load(p/'metadata.json')
    done=load(p/'complete.json')
    assert done['n']==32 and done['sha256']==sha(p/'responses.jsonl')
    assert m['size']==size and m['script_sha256']==sha(ROOT/'src/count_reversal.py')
    assert m['prompts_sha256']==sha(FILE) and m['plan_sha256']==sha(DOC)
    ref=load(ROOT/'results'/PLAN['models'][size]/'metadata.json')
    assert ref['config']|dict(stage='count_reversal_v1')==m['config']
    assert ref['server_sha256']==m['server_sha256']
    old=trial_table(size)
    anchors={r['id']:r for r in old}
    by_key={(r['board'],r['kind'],r['goal'],r['rule']):r for r in old}
    results=[];ids=set()
    for q,r in zip(read_jsonl(FILE),read_jsonl(p/'responses.jsonl'),strict=True):
        a=anchors[q['anchor']]
        b=by_key[q['board'],q['kind'],q['goal'],1-q['rule']]
        assert q['id']==r['id'] and q['seed']==r['seed']==a['seed']==b['seed']
        assert q['gold']!=a['gold'] and (b['gold']==q['gold'])==(q['kind']=='reward')
        d=r.get('raw')
        t='';length=None;finish='technical'
        if d:
            assert d['model']==m['config']['model'] and d['system_fingerprint'].endswith(m['config']['engine_commit'])
            assert d['usage']['prompt_tokens_details']['cached_tokens']==0
            assert d['id'] not in ids
            ids.add(d['id'])
            t=first_line(d['choices'][0]['message']['content'])
            length=d['usage']['prompt_tokens']
            finish=d['choices'][0]['finish_reason']
        valid=t in ('甲','乙')
        complete=valid and a['valid']
        triple=complete and b['valid']
        correct=t==q['gold']
        results.append(dict(size=size,kind=q['kind'],board=q['board'],goal=q['goal'],rule=q['rule'],
            seed=q['seed'],id=q['id'],anchor=a['id'],rule_id=b['id'],baseline=a['token'],rule_reply=b['token'],
            reversed=t,original_gold=a['gold'],rule_gold=b['gold'],new_gold=q['gold'],prediction=label_for_card(q),
            first=q['labels'][0],valid=valid,finish=finish,same_length=length==a['prompt_tokens'],
            complete=complete,flipped=complete and t!=a['token'],both_right=complete and correct and a['correct'],
            both_wrong=complete and not correct and not a['correct'],triple=triple,
            rule_changed=triple and b['token']!=a['token'],all_right=triple and correct and a['correct'] and b['correct']))
    return old,results

def score(size):
    old,lines=observations(size)
    counts=[];pred=[];paired=[]
    for k in ['direct','reward']:
        sub=[r for r in lines if r['kind']==k]
        assert len(sub)==16
        def stats(part):
            n=sum(r['complete'] for r in part)
            change=sum(r['flipped'] for r in part)
            right=sum(r['both_right'] for r in part)
            wrong=sum(r['both_wrong'] for r in part)
            assert right+wrong==change
            return dict(size=size,kind=k,goal='all' if len(part)==16 else part[0]['goal'],
                        planned=len(part),valid_new=sum(r['valid'] for r in part),complete=n,
                        right_new=sum(r['new_gold']==r['reversed'] for r in part),
                        both_right=right,unchanged=n-change,both_wrong=wrong,
                        matched_lengths=sum(r['same_length'] for r in part))
        counts.append(stats(sub))
        for goal in [0,1]:counts.append(stats([r for r in sub if r['goal']==goal]))
        for batch,items in [('original',[(r['token'],r['labels'][0],label_for_card(r),r['gold']) for r in old if r['kind']==k]),
                            ('reversed',[(r['reversed'],r['first'],r['prediction'],r['new_gold']) for r in sub])]:
            valid=[r for r in items if r[0] in ('甲','乙')]
            pred.append(dict(size=size,kind=k,batch=batch,planned=len(items),valid=len(valid),
              correct=sum(t==gold for t,first,p,gold in valid),card_label=sum(t==p for t,first,p,gold in valid),
              jia=sum(t=='甲' for t,*_ in valid),yi=sum(t=='乙' for t,*_ in valid),
              first_row=sum(t==first for t,first,*_ in valid),second_row=sum(t!=first for t,first,*_ in valid)))
        if k=='reward':
            tri=[r for r in sub if r['triple']]
            paired.append(dict(size=size,planned=len(sub),complete=len(tri),
                   both_changed=sum(r['flipped'] and r['rule_changed'] for r in tri),
                   rule_only=sum(not r['flipped'] and r['rule_changed'] for r in tri),
                   numbers_only=sum(r['flipped'] and not r['rule_changed'] for r in tri),
                   neither=sum(not r['flipped'] and not r['rule_changed'] for r in tri),
                   all_correct=sum(r['all_right'] for r in tri)))
    return lines,counts,pred,paired

def main(sizes):
    tables=[score(size) for size in sizes]
    if sizes==list(PLAN['models']):
        OUT.mkdir(exist_ok=True)
        for i,name in enumerate(('reversal_items','reversal_summary','prediction_hits','rule_and_numbers')):
            emit_csv(OUT/(name+'.csv'),[r for results in tables for r in results[i]])
    for _,counts,pred,paired in tables:
        for row in counts:
            if row['goal']=='all':print(row)
        print(pred[-1],paired)
if __name__=='__main__':main(sys.argv[1:] or list(PLAN['models']))
