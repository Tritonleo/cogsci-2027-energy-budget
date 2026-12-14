"""Reconstruct selections, goal changes and rule reversals from the archived calls."""
from collections import defaultdict
import json,sys
from check import emit_csv,sha
from design import ROOT
from summarize import read_jsonl
from score_retest import first_line
from goal_switch import DIR,DOC,OUT,FILE,PLAN,verify_material

def load(p):
    return json.loads(p.read_text())

def trial_table(size):
    if not __debug__:raise ValueError('Assertions required')
    verify_material()
    folder=DIR/size
    meta=load(folder/'metadata.json')
    end=load(folder/'complete.json')
    raw=folder/'responses.jsonl'
    assert end['n']==80 and end['sha256']==sha(raw)
    assert meta['size']==size and meta['plan_sha256']==sha(DOC)
    assert meta['prompts_sha256']==sha(FILE) and meta['script_sha256']==sha(ROOT/'src/goal_switch.py')
    old=load(ROOT/'results'/PLAN['models'][size]/'metadata.json')
    assert meta['server_sha256']==old['server_sha256']
    assert meta['config']==old['config']|{'stage':'goal_switch_v1'}
    table=[]
    ids=set()
    for q,r in zip(read_jsonl(FILE),read_jsonl(raw),strict=True):
        assert q['id']==r['id'] and q['seed']==r['seed']
        d=r.get('raw')
        token='';finish='technical';length=None
        if d:
            assert d['model']==meta['config']['model']
            assert d['system_fingerprint'].endswith(meta['config']['engine_commit'])
            assert d['id'] not in ids
            ids.add(d['id'])
            assert d['usage']['prompt_tokens_details']['cached_tokens']==0
            token=first_line(d['choices'][0]['message']['content'])
            finish=d['choices'][0]['finish_reason']
            length=d['usage']['prompt_tokens']
        ok=token in ('甲','乙')
        wins_q=token==q['qualifying_winner']
        table.append(dict(size=size,id=q['id'],board=q['board'],seed=q['seed'],kind=q['kind'],
            rule=q['rule'],goal=q['goal'],labels=q['labels'],blue_first=q['blue_first'],gold=q['gold'],
            token=token,valid=ok,correct=ok and token==q['gold'],first_row=token==q['labels'][0],
            qualifying=ok and wins_q if q['kind']!='control' else None,
            last_column=ok and wins_q==bool(q['blue_first']) if q['kind']!='control' else None,
            finish=finish,prompt_tokens=length))
    assert len(table)==80
    return table

def make_pairs(table):
    contrasts=[('card_goal','direct','goal'),('reward_goal','reward','goal'),
               ('reward_rule','reward','rule'),('irrelevant_rule','direct','rule'),
               ('aligned','control','goal')]
    pairs=[]
    for name,kind,change in contrasts:
        groups=defaultdict(list)
        other='rule' if change=='goal' else 'goal'
        for q in table:
            if q['kind']==kind:groups[q['board'],q[other]].append(q)
        assert len(groups)==(8 if name=='aligned' else 16)
        for (board,fixed),sub in sorted(groups.items()):
            a,b=sorted(sub,key=lambda q:q[change])
            assert a[change]==0 and b[change]==1 and a['seed']==b['seed']
            expected_change=name in ('card_goal','reward_goal','reward_rule')
            assert (a['gold']!=b['gold'])==expected_change
            complete=a['valid'] and b['valid']
            changed=complete and a['token']!=b['token']
            both=a['correct'] and b['correct']
            neither=complete and not (a['correct'] or b['correct'])
            pairs.append(dict(size=a['size'],contrast=name,board=board,fixed_dimension=other,fixed_value=fixed,
                id_a=a['id'],id_b=b['id'],gold_a=a['gold'],gold_b=b['gold'],a=a['token'],b=b['token'],
                complete=complete,expected_change=expected_change,changed=changed,both_correct=both,
                both_wrong=neither,same_length=a['prompt_tokens']==b['prompt_tokens']))
    return pairs

def summarize(table):
    size=table[0]['size']
    pairs=make_pairs(table)
    comparisons=[];groups=[];boards=[]
    for name in ('card_goal','reward_goal','reward_rule','irrelevant_rule','aligned'):
        s=[r for r in pairs if r['contrast']==name]
        complete=sum(x['complete'] for x in s)
        changed=sum(x['changed'] for x in s)
        both=sum(x['both_correct'] for x in s)
        wrong=sum(x['both_wrong'] for x in s)
        if s[0]['expected_change']:assert changed==both+wrong
        else:assert complete-changed==both+wrong
        comparisons.append(dict(size=size,contrast=name,planned=len(s),complete=complete,
            both_correct=both,unchanged=complete-changed,changed=changed,both_wrong=wrong,
            same_prompt_length=sum(x['same_length'] for x in s),screen_12_of_16=(both>=12 if s[0]['expected_change'] else None)))
    for kind in ('direct','reward','control'):
        s=[r for r in table if r['kind']==kind]
        for i in range(1,9):
            sub=[r for r in s if r['board']==i]
            assert len(sub)==(2 if kind=='control' else 4)
            boards.append(dict(size=size,kind=kind,board=i,planned=len(sub),valid=sum(x['valid'] for x in sub),
                correct=sum(x['correct'] for x in sub),all_correct=all(x['correct'] for x in sub)))
        for r in ('all',0,1):
            sub=[x for x in s if r=='all' or x['rule']==r]
            groups.append(dict(size=size,kind=kind,rule=r,planned=len(sub),valid=sum(x['valid'] for x in sub),
                correct=sum(x['correct'] for x in sub),yi=sum(x['token']=='乙' for x in sub),
                first_row=sum(x['first_row'] for x in sub),
                qualifying=sum(x['qualifying'] for x in sub) if kind!='control' else None,
                last_column=sum(x['last_column'] for x in sub) if kind!='control' else None,
                perfect_boards=sum(x['all_correct'] for x in boards if x['kind']==kind) if r=='all' else None))
    return table,pairs,comparisons,groups,boards

def main(sizes):
    data=[summarize(trial_table(s)) for s in sizes]
    if sizes==list(PLAN['models']):
        OUT.mkdir(exist_ok=True)
        for j,n in enumerate(('items','pairs','contrasts','accuracy','boards')):
            emit_csv(OUT/(n+'.csv'),[r for batch in data for r in batch[j]])
    for _,_,p,g,_ in data:
        print(g[0]['size'],[(x['contrast'],x['both_correct'],x['unchanged'],x['both_wrong']) for x in p])
        print([(x['kind'],x['correct'],x['valid'],x['yi'],x['first_row'],x['last_column'],x['perfect_boards']) for x in g if x['rule']=='all'])

if __name__=='__main__':main(sys.argv[1:] or list(PLAN['models']))
