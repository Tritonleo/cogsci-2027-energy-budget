"""Offline validation of length probe and its exact link to the previously truncated item."""
import csv
import json
import re
import probe as p

d=p.BASE
plan=json.loads((d/'reservation.json').read_text())
r=json.loads((d/'reply.json').read_text())
assert plan['request']==p.body()
assert plan['payload_sha256']==p.old.digest(p.old.encode(p.body()).encode())
assert plan['requests']==1 and plan['upper_micro_cny']==p.PEAK<plan['budget_micro_cny']
assert r['http']==200 and r['model']==p.old.MODEL and r['done']
assert 0<=r['input']<=1536 and 0<=r['reasoning']<=r['output']<=p.LIMIT
assert r['peak_micro_cny']==2*r['input']+8*r['output']<=p.PEAK
assert 0<=r['first_reasoning_ms']<=r['last_reasoning_ms']<=r['elapsed_ms']
if r['answer']:
    assert r['first_answer_ms']<=r['elapsed_ms']
    print('First reasoning to first answer (ms)',r['first_answer_ms']-r['first_reasoning_ms'])
with (p.old.ROOT/'reports/pilot-v2-02/paired.csv').open() as f:
    rows=[x for x in csv.DictReader(f) if x['task']=='predict']
    lost=[x for x in rows if x['finish']=='length']
    assert len(rows)==64 and len(lost)==59
    assert all(not x['answer'] and x['reasoning']==x['limit']==x['output'] for x in lost)
    old=[x for x in rows if x['id']=='Q06' and x['effort']=='high']
    assert len(old)==2 and all(x in lost for x in old)
    assert all([x['system'],x['prompt']]==[m['content'] for m in plan['request']['messages']] for x in old)
valid=r['finish']=='stop' and re.fullmatch('[0-9]{1,3}',r['answer'].strip()) and int(r['answer'])<=100
print('Prior 59/64 length. Valid numeric answer:',bool(valid),'peak CNY:',r['peak_micro_cny']/1e6)
