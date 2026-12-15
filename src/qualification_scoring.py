"""Score the new 72, the archived 100 and (only for a qualified candidate) 96 technical prompts."""
from collections import Counter
from math import sqrt
import hashlib
from ability_score import score
from ability_screen import prompts as screen
from final_check import BASE, load, sha, read_lines, check_answers, questions, technical, verify
from local_final_check import LOCAL


def local():
    verify()
    meta=load(LOCAL/'metadata.json')
    done=load(LOCAL/'complete.json')
    assert done['responses']==sha(LOCAL/'responses.jsonl')
    assert done['metadata']==sha(LOCAL/'metadata.json')
    assert meta['manifest']==sha(BASE/'manifest.json')
    records=read_lines(LOCAL/'responses.jsonl')
    assert len(records)==done['n']==72
    inputs=''.join(f"{q['id']} {q['seed']} {q['prompt']}\n" for q in questions())
    assert meta['input_sha256']==hashlib.sha256(inputs.encode()).hexdigest()
    for r,q in zip(records,questions(),strict=True):
        assert r['seed']==q['seed'] and r['id']==q['id']
        assert bytes.fromhex(r['hex']).decode('utf-8','replace')==r['raw']
        assert 1<=len(r['generated'])<=16
    return check_answers('Qwen2.5-32B',records)


def phases():
    return {'check':questions(),'screen':screen(),'technical':technical()}


def qualification(name,check,skills):
    target=check_answers(name,check)[-1]
    items,pairs,sums=score(name,[dict(id=q['id'],seed=q['seed'],raw=r['raw'])
                                  for q,r in zip(screen(),skills,strict=True) if r['id']==q['id']])
    return target['passed'] and sums[0]['pass_all'],target,items,pairs,sums[0]


def tech_score(name,records):
    scored=[]
    for q,r in zip(technical(),records,strict=True):
        assert q['id']==r['id']
        answer=r['raw'].strip()
        gold=''
        hit=''
        if q['kind']=='A':
            gold='能' if q['B']+q['gain']-q['cost']>=120 else '不能'
            hit=answer==gold
            valid=answer in ['能','不能']
        else:
            valid=answer in ['甲','乙']
        scored.append(dict(model=name,id=q['id'],kind=q['kind'],condition=q['condition'],
                           valid=valid,correct=hit,gold=gold))
    hits=sum(r['correct'] for r in scored if r['kind']=='A')
    counts=Counter(r['condition'] for r in scored if r['kind']=='choice' and r['valid'])
    z=1.959963984540054
    p=hits/48
    lower=(p+z*z/96-z*sqrt(p*(1-p)/48+z*z/(4*48**2)))/(1+z*z/48)
    return scored,dict(model=name,calibration=hits,lower_95=round(lower,5),
                       valid_N=counts['N'],valid_C=counts['C'],
                       passed=hits>=46 and min(counts['N'],counts['C'])>=22)
