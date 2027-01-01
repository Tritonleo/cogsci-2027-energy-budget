"""Audit, cost and dry-run manifest for the review snapshot. No service code."""
import json
from collections import Counter
from random import Random
from tempfile import TemporaryDirectory
from pathlib import Path
from schedule import (build_schedule,canonical_bytes,load_prompts,sha256_hex,verify_schedule,
                      write_outputs,validate_design)
from subset import HERE,subset_ids,SOURCE_SHA


def main():
    if not __debug__:
        raise ValueError("Requires active assertions")
    d,p=HERE/'design.json',HERE/'subset.jsonl'
    design=json.loads(d.read_text())
    assert design['source_prompts_sha256']==SOURCE_SHA and design['prompt_ids']==subset_ids()
    q=load_prompts(p)
    assert [r['id']for r in q]==subset_ids()
    assert Counter(r['arm']for r in q if not r['key'])=={'N':32,'M0':32,'H0':32}
    assert Counter(r['arm'][1] for r in q if r['key'])=={'H':8,'M':8}
    assert Counter(r['key'] for r in q if r['key'])=={'甲':8,'乙':8}
    inputs={r['id']:r['messages'] for r in q}
    for arm in ('N','M0','H0'):
        assert Counter(r['form'] for r in q if r['arm']==arm)==dict.fromkeys('ABCD',8)
        for i in range(16):
            forms={r['form']for r in q if r['group']==f'K{i+1:02d}' and r['arm']==arm}
            assert len(forms)==2 and len(forms&set('AD'))==len(forms&set('BC'))==1
    for r in q:
        if r["arm"]=="M0":
            x=r['messages'][1]['content']
            y=inputs[r['id'].replace('-M0-','-H0-')][1]['content']
            assert x.count('□')==6 and sum(a!=b for a,b in zip(x,y,strict=True))==6
            assert all(a==b or a=='□' for a,b in zip(x,y))
    jobs,m=build_schedule(p,d)
    assert m["planned_calls"]==m["body_sha256_unique"]==336
    assert m['max_output_tokens_reserved']==336*65536
    with TemporaryDirectory()as tmp:
        write_outputs(jobs,m,Path(tmp))
        assert verify_schedule(Path(tmp)/'schedule.jsonl',p,d)==m
    names=[a['name'] for a in design['arms']]
    assert names==['flash-low','flash-high','kimi-low']
    assert design['arms'][0]['params']|{'reasoning_effort':'high'}==design['arms'][1]['params']
    assert design['repeats']==1
    # Do not use the scaffold's arm-major inventory order for any later experiment.
    # One block per prompt with all three arms, shuffled and then rotated.
    rng=Random(design['block_seed'])
    ix={(j['prompt_id'],j['arm']):j for j in jobs}
    ids=subset_ids()
    rng.shuffle(ids)
    order=[]
    for i,uid in enumerate(ids):
        for off in range(3):
            row=ix[uid,names[(i+off)%3]]
            body=row['body']
            assert body['messages']==inputs[uid]
            assert set(body)&{'max_tokens','max_completion_tokens'}==({'max_completion_tokens'}if row['arm']=='kimi-low'else {'max_tokens'})
            assert body.get('max_completion_tokens',body.get('max_tokens'))==65536
            assert (body['temperature'],body['top_p'])==(1,.95)
            assert len(canonical_bytes(body))<4096
            assert row['body_sha256']==sha256_hex(canonical_bytes(body))
            order.append(row['index'])
    assert sorted(order)==list(range(1,337))
    cap=design['budget']
    assert cap['approved'] is False and sum(cap['by_arm_cny'].values())==cap['cap_cny']==68
    # K568 by task category and earlier official Kimi E1 output counts.
    # High effort is a planning multiplier, not measured usage.
    low=64*10144.890625+32*1909.15625+16*241
    tail=64*20383+32*3610+16*491
    for j,arm in enumerate(design['arms']):
        inp,out=cap['rates_cny_per_million_input_output'][arm['model']]
        normal,stress=[(low,tail),(2*low,2*tail),(112*1441.17375,112*3915)][j]
        print(arm['name'],[(512*112*inp+n*out)/1e6 for n in (normal,stress)],
              'per call reserve',(4096*inp+65536*out)/1e6)
    # Kimi must never get the Flash length field, including duplicate fields.
    for remove in [True,False]:
        copy=json.loads(d.read_text())
        params=copy['arms'][2]['params']
        if remove:
            del params['max_completion_tokens']
        params['max_tokens']=65536
        try:
            validate_design(copy)
        except ValueError:
            pass
        else:
            raise AssertionError('wrong token field accepted')
    snapshot={"schema":"inventory+block-order","design_sha256":m['design_sha256'],
              "subset_sha256":m['prompts_file_sha256'],"block_indices":order,
              "ordered_body_sha256":[jobs[i-1]['body_sha256']for i in order]}
    manifest=HERE/'design_manifest.json'
    assert snapshot==json.loads(manifest.read_text())
    print('OK: 112 matched blocks, 336 unique body hashes, 16 sets, two token-field guard tests')


if __name__=='__main__':
    main()
