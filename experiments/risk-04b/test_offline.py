"""Non-network checks for the pilot."""
from score import *
from collect import run, idle, settle, parse
from tempfile import TemporaryDirectory
from pathlib import Path
import io
def main():
    plan=load(BASE/'plan.jsonl')
    assert shab(render())==HASH
    assert [idle('2026-12-21T'+s+':00+08:00',10) for s in ['11:55','12:00','13:49','13:50','14:00','18:01']]==[False,True,True,False,False,True]
    for r in plan:
        assert score(r,{'answer':'甲','finish':'length','done':True})=='?'
        assert score(r,{'answer':'同','finish':'stop','done':True})==('=' if r['group']=='bridge' else '?')
        r['res']='X' if r['role']=='P' and r['when']=='pre' and r['z']=='X' else 'Y'
    a=compute(plan)
    assert a['metrics']['Delta']==[1]*3 and a['Delta_bounds']==[1]*2
    for r in plan:r['res']='?'
    assert interval(plan)==[-4.,4.]
    def dummy(key,r):return dict(seq=r['seq'],response_hash=r['seq'],micro_cny=HOLD)
    with TemporaryDirectory() as tmp:
        p=Path(tmp)/'run'
        run(plan[:20],p,None,send=dummy,limit=3*HOLD,workers=4)
        assert len(load(p/'answers.jsonl'))==3 and load(p/'end.json')[0]['stop']=='budget'
    rec={}
    s={'model':'deepseek-flash','id':'test','choices':[{'delta':{'reasoning_content':'示例','content':'乙'},'finish_reason':'stop'}],'usage':{'prompt_tokens':350,'prompt_cache_hit_tokens':50,'completion_tokens':500,'completion_tokens_details':{'reasoning_tokens':499}}}
    parse(io.BytesIO(b'data: '+encode(s)+b'\n\ndata: [DONE]\n'),rec)
    rec.update(start_utc='2026-12-21T12:00:00+08:00',end_utc='2026-12-21T12:00:04+08:00',elapsed_ms=4000)
    settle(rec)
    assert rec['micro_cny']==2301 and rec['answer']=='乙'
    print('PASS: simulation only, no API.')
if __name__=='__main__':main()
