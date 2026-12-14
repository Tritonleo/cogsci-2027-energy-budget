"""Exploratory pairing: identical change to the blue column under two questions."""
import sys
from collections import defaultdict
from goal_switch import OUT,FILE,PLAN
from check import emit_csv
from summarize import read_jsonl
from score_goal_switch import trial_table

def compare(rows):
    prompts={q['id']:q['prompt'] for q in read_jsonl(FILE)}
    pairs=[];complete_boards=0
    for b in range(1,9):
        group=[r for r in rows if r['board']==b]
        both=True
        for g in (0,1):
            aligned,=[q for q in group if q['kind']=='control' and q['goal']==g]
            conflict,=[q for q in group if q['kind']=='direct' and q['rule']==aligned['rule'] and q['goal']==g]
            assert conflict['labels']==aligned['labels'] and conflict['seed']==aligned['seed']
            assert (conflict['gold']!=aligned['gold'])==bool(g)
            assert prompts[conflict['id']].splitlines()[-1]==prompts[aligned['id']].splitlines()[-1]
            complete=conflict['valid'] and aligned['valid']
            right=conflict['correct'] and aligned['correct']
            pairs.append(dict(size=rows[0]['size'],board=b,goal='blue' if g else 'qualifying',
                from_id=conflict['id'],to_id=aligned['id'],from_reply=conflict['token'],to_reply=aligned['token'],
                from_gold=conflict['gold'],to_gold=aligned['gold'],complete=complete,
                switched=complete and aligned['token']!=conflict['token'],both_correct=right))
            both=both and right
        complete_boards+=int(both)
    totals=dict(size=rows[0]['size'],boards=8,all_four=complete_boards)
    for g in ('qualifying','blue'):
        part=[r for r in pairs if r['goal']==g]
        assert len(part)==8
        for k in ('complete','switched','both_correct'):
            totals[g+'_'+k]=sum(r[k] for r in part)
    return pairs,totals

if __name__=='__main__':
    sizes=sys.argv[1:] or list(PLAN['models'])
    runs=[compare(trial_table(m)) for m in sizes]
    for _,s in runs:print(s)
    if sizes==list(PLAN['models']):
        OUT.mkdir(exist_ok=True)
        emit_csv(OUT/'blue_pairs.csv',[r for rows,_ in runs for r in rows])
        emit_csv(OUT/'blue_summary.csv',[s for _,s in runs])
