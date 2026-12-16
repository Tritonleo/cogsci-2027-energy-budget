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
    from itertools import product
    from design import ARMS, DOMAINS, FORMATS
    target={'A':[(20,28),(35,46),(65,60),(80,66)],
            'B':[(20,26),(35,46),(65,68),(80,60)]}
    pattern=r'x = (\d+)%, y = (\d+)%'
    assert len({q['prompt'] for q in questions})==16
    earlier={q['id']:q['prompt'] for q in map(json.loads,(BASE.parent/'forecast-v3-pilot01'/'questions.jsonl').read_text().splitlines())}
    pairs={}
    for q in questions:
        p=q['prompt']
        rows=[tuple(map(int,m)) for m in re.findall(pattern,p)]
        exp=target[q['table']]
        assert rows==(exp if q['order']=='original' else exp[:2]+exp[2:][::-1])
        assert sum(y for x,y in rows)==200 and sum((x-50)*y for x,y in rows)==1350
        assert 'at x = 35%?' in p and 'is 58%, with equal weights.' in p
        assert rows[1][1]+8==54 and len({y for x,y in rows})==4
        if q['order']=='swapped':
            assert rows[2][0]==80 and rows[3][0]==65 and len({rows[1][1]+8,rows[2][1]+8,rows[3][1]+8,58})==4
        if q['wording']=='opposite':
            ref=earlier['F1-'+q['domain']].splitlines()
            assert p.splitlines()[:2]==ref[:2] and p.splitlines()[-3:]==ref[-3:]
        key=q['domain'],q['wording'],q['table']
        pairs.setdefault(key,{})[q['order']]=p.splitlines()
        assert (' 78 ' if q['wording']=='opposite' else ' 42 ') in p
    for group in pairs.values():
        a,b=group['original'],group['swapped']
        assert a[:4]+[a[5],a[4]]+a[6:]==b
    requests=list(plan())
    assert len({(r['arm'],r['id']) for r,data in requests})==32
    qdict={q['id']:q for q in questions}
    for j in range(0,32,8):
        assert {(r['arm'],qdict[r['id']]['domain'],qdict[r['id']]['wording'])
                for r,_ in requests[j:j+8]}==set(product(ARMS,DOMAINS,FORMATS))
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
    print('OK. 16 distinct prompts, 32 payloads, row swaps, balanced input, frozen table values, no retry, budget, private stream handling.')

if __name__=='__main__':
    if not __debug__: raise SystemExit('Assertions required.')
    main()
