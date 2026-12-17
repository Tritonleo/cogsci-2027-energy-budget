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
    assert len(questions)==len({q['prompt'] for q in questions})==16
    qdict={q['id']:q for q in questions}
    numbers={}
    for q in questions:
        key=q['id']
        text=q['prompt']
        assert text.count('42 ')==text.count('78 ')==1 and text.index('42 ')<text.index('78 ')
        assert 'at x = 35%?' in text and 'is 58%, with equal weights' in text
        rows=[tuple(map(int,m)) for m in re.findall(r'x = (\d+)%, y = (\d+)%',text)]
        table=[(20,28),(35,46),(80,66),(65,60)] if q['table']=='A' else [(20,26),(35,46),(80,60),(65,68)]
        assert rows==(table if q['order']=='second' else [table[1],table[0],*table[2:]])
        assert sum(y for x,y in rows)==200 and sum((x-50)*y for x,y in rows)==1350
        if q['order']=='second':
            a=text.splitlines()
            b=qdict[key.replace('second','first')]['prompt'].splitlines()
            assert a[:2]+[a[3],a[2]]+a[4:]==b
        if q['wording']=='opposite':
            same=qdict[key.replace('opposite','same')]['prompt']
            expect=text.replace('are lost for sure','are retained for sure').replace('the size of the second part','the amount in the first part')
            assert same==expect!=text
        numbers.setdefault((q['table'],q['order']),set()).add(tuple(re.findall(r'\d+',text)))
    assert all(len(v)==1 for v in numbers.values())
    requests=list(plan())
    assert len(requests)==48 and all(m['arm']=='low' for m,_ in requests)
    assert Counter(m['payload_sha256'] for m,_ in requests)==Counter({m['payload_sha256']:3 for m,_ in requests})
    for k in range(3):
        assert {m['id'] for m,b in requests[16*k:16*(k+1)]}==set(qdict)
        assert all(m['repeat']==k+1 for m,b in requests[16*k:16*(k+1)])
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
            if charge==200: assert end['sent']==48
            if charge is None: assert end['sent']<=12
            try:
                collect(requests,None,p,send)
                raise AssertionError()
            except FileExistsError: pass
    print('OK. 16 distinct prompts, 48 requests, row swaps, balanced input, frozen table values, no retry, budget, private stream handling.')

if __name__=='__main__':
    if not __debug__: raise SystemExit('Assertions required.')
    main()
