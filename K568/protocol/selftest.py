from collect import *
import tempfile
import collect as m
def demo(i,finish='stop',answer=' 甲'):
    r={'model':'deepseek-flash','id':'synthetic-'+str(i),'choices':[{'index':0,'delta':{'content':answer},'finish_reason':finish}],'usage':dict(prompt_tokens=320,completion_tokens=8000,total_tokens=8320,prompt_cache_hit_tokens=100,completion_tokens_details={'reasoning_tokens':7999})}
    return b'data: '+enc(r)+b'\n\ndata: [DONE]\n'
assert parse(demo(1))['estimate_e8']==3222200
assert parse(demo(3,'length'))['issue']=='length'
assert parse(demo(3,answer='丙'))['issue']=='invalid'
assert not open_window('2026-12-30T08:30')
assert HOLD==266240 and CAP==50000000
tests=batch()
def fake(key,body,i,halt):
    r=parse(demo(i,'length'if i==2 else 'stop'))
    if r['issue']:halt.set()
    return r
with tempfile.TemporaryDirectory()as tmp:
    m.R=Path(tmp)/'trial';m.ROOT=Path(tmp);m.send=fake
    m.launch(tests[:5],None)
    logrows=jrows(m.R/'ledger.jsonl');assert logrows[-1]['stop']=='length' and logrows[-1]['issued']==2
    m.R=Path(tmp)/'limited';m.CAP=HOLD
    m.launch(tests[:2],None)
    assert jrows(m.R/'ledger.jsonl')[-1]['stop']=='budget'
print('Offline controls pass')
