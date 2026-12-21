"""The 04B proposal is byte-locked; add call hashes separately from the prompts."""
import json,hashlib
from design import BASE, prev, build, serial, sha
from verify import check
MODEL='deepseek-flash'
LIMIT=8_000_000
CAP=12288
HOLD=2*2048+8*CAP
PLAN='1af40149eca4b9d6969e5dcc98c71634817b88cbb81a82cc32aca468a0d9ebdc'
def encode(d):return prev.encode(d).encode()
def shab(b):return hashlib.sha256(b).hexdigest()
def load(p):return list(map(json.loads,p.read_text().splitlines()))
def payload(r):
    return encode(dict(model=MODEL,thinking={'type':'enabled'},reasoning_effort='low',
        top_p=1,max_tokens=CAP,stream=True,stream_options={'include_usage':True},
        messages=[dict(role='system',content=r['system']),dict(role='user',content=r['prompt'])]))
def render():
    rows=build()
    assert sha(serial(rows))==PLAN
    for r in rows:
        assert len(payload(r))<1800
        r['payload_hash']=shab(payload(r))
    return serial(rows).encode()
if __name__=='__main__':
    check()
    p=BASE/'plan.jsonl'
    data=render()
    if p.exists():assert data==p.read_bytes()
    else:p.write_bytes(data)
    rows=load(p)
    src={r['payload_hash'] for r in load(prev.OLD.parent/'plan.jsonl')}
    assert all(r['payload_hash'] in src for r in rows if r['role'] in ('000','B11'))
    assert len(set(r['payload_hash'] for r in rows))==1296
    print(shab(data))
