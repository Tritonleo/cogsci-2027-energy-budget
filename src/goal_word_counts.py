"""Post-hoc breakdown of literal answer frequencies by the exact requested attribute."""
from goal_switch import OUT,PLAN
from check import emit_csv
from score_goal_switch import trial_table

def breakdown():
    out=[]
    for size in PLAN['models']:
        rows=trial_table(size)
        for word,goal in [('达标卡',0),('蓝色卡',1)]:
            for subtype in ('all','direct','control'):
                part=[q for q in rows if q['kind'] in ('control','direct') and q['goal']==goal
                      and subtype in ('all',q['kind'])]
                assert len(part)==2*sum(q['gold']=='甲' for q in part)
                out.append(dict(size=size,goal=word,subset=subtype,n=len(part),
                    valid=sum(q['valid'] for q in part),correct=sum(q['correct'] for q in part),
                    correct_jia=sum(q['gold']=='甲' for q in part),chosen_jia=sum(q['token']=='甲' for q in part),
                    chosen_yi=sum(q['token']=='乙' for q in part)))
    return out

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    emit_csv(OUT/'by_word.csv',breakdown())
