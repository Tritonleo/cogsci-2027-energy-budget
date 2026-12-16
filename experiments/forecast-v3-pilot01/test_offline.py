"""Exercise material, transport decoding and budget limits without network access."""
import contextlib
from pathlib import Path
import io
import tempfile
import json
import re
from collections import Counter
from collect import tr,plan,collect,LIMIT,HOLD,CAP
from design import bank,BASE

def main():
    questions=bank()
    prior={json.loads(line)['question'] for line in (BASE.parent/'forecast-v3'/'review.jsonl').read_text().splitlines()}
    keys={'R1':36,'R2':42,'C1':62,'C2':45}
    qdict={q['id']:q for q in questions}
    assert len({q['prompt'] for q in questions})==16
    for q in questions:
        assert q['prompt'] not in prior
        idx=q['id'].split('-')[0]
        assert q['key']==keys.get(idx)
        assert re.findall(r'\d+',q['prompt'])==re.findall(r'\d+',qdict[idx+'-number']['prompt'])
        table=dict((int(x),int(v)) for x,v in re.findall(r'x = (\d+)%, y = (\d+)%',q['prompt']))
        assert len(table)==4 and sum(table.values())==208
        assert sum((k-50)*v for k,v in table.items())==1350
        assert q['shift']==table[q['x']]+q['mean']-sum(table.values())/4
        if q['task']=='forecast':
            assert [62,48,57,45][int(idx[-1])-1]==q['shift']
    for d in ('number','risk'):
        for pre in ('1','2'):
            name='1' if pre=='1' else '4'
            assert qdict['F'+name+'-'+d]['prompt'].splitlines()[:-2]==qdict['C'+pre+'-'+d]['prompt'].splitlines()[:-2]
    requests=list(plan())
    assert Counter((m['arm'],m['id'].split('-')[-1]) for m,_ in requests)=={(a,d):8 for a in ('low','high') for d in ('number','risk')}
    assert len(set(m['payload_sha256'] for m,_ in requests))==32
    for m,data in requests:
        assert json.loads(data)['messages'][1]['content']==qdict[m['id']]['prompt']
    packet={'model':tr.MODEL,'choices':[{'delta':{'content':'49','reasoning_content':'not_saved'},'finish_reason':'stop'}],
            'usage':{'prompt_tokens':120,'completion_tokens':400}}
    test={}
    tr.consume([b'data: '+tr.encode(packet),b'data: [DONE]'],test)
    assert test['answer']=='49' and 'not_saved' not in str(test) and test['peak_micro_cny']==3440
    for charge,why in [(200,'complete'),(HOLD,'budget'),(None,'stop_after_uncertain_charge')]:
        def send(*args):
            return dict(peak_micro_cny=charge) if charge is not None else {'error':'simulation'}
        with tempfile.TemporaryDirectory(dir=BASE) as d,contextlib.redirect_stdout(io.StringIO()):
            p=Path(d)/'raw'
            collect(requests,None,p,send)
            end=json.loads((p/'end.json').read_text())
            assert end['stop']==why and end['upper_micro_cny']<=LIMIT
            if charge==HOLD: assert end['sent']==LIMIT//HOLD
            if charge==200: assert end['sent']==32
            if charge is None: assert end['sent']<=12
            try:
                collect(requests,None,p,send)
                raise AssertionError()
            except FileExistsError: pass
    print('OK. 16 distinct prompts, 32 payloads, matched pairs, lookups, calculations, no retry, budget, private stream handling.')

if __name__=='__main__':
    if not __debug__: raise SystemExit('Assertions required.')
    main()
