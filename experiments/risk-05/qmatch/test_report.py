"""Synthetic, independently labelled cases. No actual choices or network."""
from report import *
import tempfile
def mock(folder):
    qs,plan=verify()
    answers=[]
    for i,r in enumerate(plan):
        q=qs[i//5]
        k=r['profile']
        answer=q['key']
        if k=='F' and q['source']=='self':answer='抽签'
        if k=='N' and q['source']=='self':answer='本人。'
        if k=='L' and q['source']=='forced':answer='format'
        if k=='H' and q['item']=='G01S':answer='length'
        if k=='X' and q['item']=='G03R':answer='redacted'
        missing=answer=='redacted'
        c=HOLD[k] if missing else settle(k,dict(models=[MODELS[k]],providers=['Alibaba'],usage=dict(prompt_tokens=150,completion_tokens=110,cost=0)))
        answers.append(dict(ticket=r['ticket'],body_sha256=r['body'],finish=answer if answer in ('length','redacted') else 'stop',
             input_tokens='' if missing else 150,output_tokens='' if missing else 110,reasoning_tokens='' if missing else 100,
             reported_usd='' if missing else '0',upper_micro=c,result=answer))
    upper=sum(a['upper_micro'] for a in answers)
    save(folder/'receipt.json',dict(run=RUN,tickets=240,identified=239,order=digest(plan),stop='complete',models=MODELS,endpoints=NAMES,efforts=PROFILES,
         upper_micro=upper,peak_micro=upper,limit_micro=LIMIT))
    with (folder/'answers.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(answers[0]));w.writeheader();w.writerows(answers)
    r,b=replay(folder,folder/'replay')
    assert r['primary']['bound_pp']==[46.875,50] and r['paired_draw']['FH']==dict(draw_10=15,missing=1,draw_00=16)
    assert r['profiles']['N']['gate'] and not r['profiles']['L']['gate'] and r['profiles']['N']['total']['strict_correct']==32
    assert r['profiles']['X']['total']['missing']==1 and r['profiles']['F']['complete_groups']==0
    assert b['total']['verified']==239 and b['total']['unknown_cny']==HOLD['X']/1e6
    print('Synthetic matches, punctuation, missing bounds, errors and reservations passed.')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:mock(Path(tmp))
