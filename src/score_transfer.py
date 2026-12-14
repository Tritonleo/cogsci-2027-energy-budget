"""Score transfer against literal cards. Always distinguish scheduled and valid trials."""
from collections import defaultdict
from itertools import combinations
import json,re,sys
from check import emit_csv,sha
from design import ROOT
from pretest import config
from summarize import read_jsonl
from transfer import FILE,DIR,OUT,PLAN,DOC,GRAMMAR,MODES,verify_material
from reconcile_runs import score_prompt,rawtext,load
from score_retest import first_line

def verify_questions():
    verify_material()
    unique=defaultdict(set)
    for q in read_jsonl(FILE):
        text=q['prompt']
        sums=score_prompt(text)
        if q['mode'] not in MODES:
            assert [q['gold']]==sums
            continue
        rows=text.splitlines()[1:3]
        assert ''.join(r[0] for r in rows)==q['labels'][::1 if q['first']==0 else -1]
        assert sums==q['counts'][::1 if q['first']==0 else -1]
        assert (q['gold']==q['first'])==(sums[0]>sums[1])
        if q['mode'].startswith('blue'):
            printed=[int(re.search(r'蓝色的卡有(\d+)张',r)[1]) for r in rows]
            assert printed==(sums if q['mode']=='blue_same' else sums[::-1])
        unique[q['mode'],q['state']].add((q['first'],q['labels']))
    assert len(unique)==16 and all(len(s)==4 for s in unique.values())

def get_trials(size):
    verify_questions()
    path=DIR/size
    end=load(path/'complete.json')
    meta=load(path/'metadata.json')
    assert end['n']==96
    assert meta['plan_sha256']==sha(DOC) and meta['prompts_sha256']==sha(FILE)
    runner=ROOT/'src/transfer.py' if meta.get('http_timeout_s')==600 else DIR/'runners/initial.py'
    assert meta['script_sha256']==sha(runner)
    assert meta['count_grammar']==GRAMMAR
    ref=load(ROOT/'results'/PLAN['models'][size]/'metadata.json')
    assert ref['server_sha256']==meta['server_sha256']
    assert meta['config']==ref['config']|dict(stage='threshold_transfer')
    raw=[]
    for group in ('count','choice'):
        file=path/group/'responses.jsonl'
        assert sha(file)==end['sha256'][group]
        data=read_jsonl(file)
        assert len(data)==(32 if group=='count' else 64)
        raw+=data
    assert len({r['raw']['id'] for r in raw})==96
    table=[]
    for q,r in zip(read_jsonl(FILE),raw,strict=True):
        assert q['id']==r['id'] and q['seed']==r['seed']
        info=r['raw']
        assert info['model']==meta['config']['model']
        assert info['system_fingerprint'].endswith(meta['config']['engine_commit'])
        assert info['usage']['prompt_tokens_details']['cached_tokens']==0
        tok=first_line(rawtext(r))
        if q['mode'] in MODES:
            answer=q['labels'].find(tok) if tok in ('甲','乙') else None
        else:
            answer=int(tok) if re.fullmatch(r'(?:[0-9]|1[0-9]|20)',tok) else None
        table.append(dict(size=size,id=q['id'],mode=q['mode'],state=q['state'],seed=q['seed'],
            first=q.get('first'),labels=q.get('labels'),probe=q.get('probe'),anchor=q.get('anchor'),
            token=tok,gold=q['gold'],answer=answer,valid=answer is not None,
            correct=(answer==q['gold']) if answer is not None else None,
            finish=info['choices'][0]['finish_reason'],prompt_tokens=info['usage']['prompt_tokens']))
    return table

def summarize(size,table):
    counts=[];choices=[];changes=[];by_state=[];predictions=[]
    for mode in ('old_count','new_count'):
        group=[r for r in table if r['mode']==mode]
        for state in sorted({r['state'] for r in group}):
            a,b=sorted((r for r in group if r['state']==state),key=lambda r:r['probe'])
            assert a['probe']==0 and b['probe']==1 and a['gold']!=b['gold']
            valid=a['valid'] and b['valid']
            direction='missing'
            if valid:
                v=a['answer']-b['answer']
                direction='tie' if v==0 else ('correct' if v*(a['gold']-b['gold'])>0 else 'wrong')
            predictions.append(dict(size=size,mode=mode,state=state,gold0=a['gold'],gold1=b['gold'],
                count0=a['answer'],count1=b['answer'],both_exact=bool(a['correct'] and b['correct']),direction=direction))
        p=[r for r in predictions if r['mode']==mode]
        counts.append(dict(size=size,mode=mode,n=len(group),valid=sum(r['valid'] for r in group),
                exact=sum(bool(r['correct']) for r in group),states=len(p),both_exact=sum(r['both_exact'] for r in p),
                **{'direction_'+k:sum(r['direction']==k for r in p) for k in ('correct','wrong','tie','missing')}))
    by={}
    for mode in MODES:
        group=[r for r in table if r['mode']==mode]
        valid=[r for r in group if r['valid']]
        by[mode]={(r['state'],r['first'],r['labels']):r for r in valid}
        assert len(by[mode])==len(valid)
        res=dict(size=size,mode=mode,n=len(group),valid=len(valid),correct=sum(r['correct'] for r in valid),
            yi=sum(r['token']=='乙' for r in valid),first=sum(r['first']==r['answer'] for r in valid))
        for swap in ('order','label'):
            pairs=defaultdict(list)
            for r in valid:pairs[r['state'],r['labels' if swap=='order' else 'first']].append(r['answer'])
            res[swap+'_pairs']=sum(len(v)==2 for v in pairs.values())
            res[swap+'_same']=sum(len(v)==2 and v[0]==v[1] for v in pairs.values())
        good=res['valid']>=.9*res['n']
        for f in ['yi','first']:good &= max(res[f],res['valid']-res[f])<.9*res['valid']
        for f in ['order','label']:good &= res[f+'_pairs']>=.9*8 and res[f+'_same']>=.75*res[f+'_pairs']
        res['format_screen']=good
        for state in sorted({r['state'] for r in group}):
            sub=[r for r in valid if r['state']==state]
            by_state.append(dict(size=size,mode=mode,state=state,valid=len(sub),
                    correct=sum(r['correct'] for r in sub),yi=sum(r['token']=='乙' for r in sub)))
        res['perfect_states']=sum(x['correct']==4 for x in by_state if x['mode']==mode)
        choices.append(res)
    for x,y in combinations(MODES,2):
        pairs=[(by[x][k],by[y][k]) for k in by[x].keys()&by[y].keys()]
        assert all(a['seed']==b['seed'] and a['gold']==b['gold'] for a,b in pairs)
        changes.append(dict(size=size,mode1=x,mode2=y,valid_pairs=len(pairs),
          changed=sum(a['answer']!=b['answer'] for a,b in pairs),
          right_to_wrong=sum(a['correct'] and not b['correct'] for a,b in pairs),
          wrong_to_right=sum(b['correct'] and not a['correct'] for a,b in pairs)))
    return counts,choices,changes,by_state,predictions

def main(sizes):
    assert __debug__
    outputs=[[] for _ in range(6)]
    for size in sizes:
        t=get_trials(size)
        for rows,add in zip(outputs,(t,*summarize(size,t)),strict=True):rows.extend(add)
    if sizes==list(PLAN['models']):
        OUT.mkdir(exist_ok=True)
        for name,rows in zip(['items','counts','choices','changes','states','directions'],outputs,strict=True):
            emit_csv(OUT/(name+'.csv'),rows)
    for r in outputs[1]+outputs[2]+[r for r in outputs[3] if r['mode1']=='blue_same']:print(r)

if __name__=='__main__':main(sys.argv[1:] or list(PLAN['models']))
