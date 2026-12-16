"""Q06, one high-effort call with the provider's maximum completion budget."""
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.request

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'pilot-v2-02'))
import retest as old

BASE=old.ROOT/'results'/HERE.name
LIMIT=393216
PEAK=1536*2+LIMIT*8

def body():
    assert old.manifest()==json.loads(old.PLAN.read_text())
    request=dict(old.schedule())['Q06-high-4096']
    request.update(max_tokens=LIMIT,stream=True,stream_options={'include_usage':True})
    assert request['model']=='deepseek-flash' and request['reasoning_effort']=='high'
    assert 0<PEAK==3148800<5000000
    return request

def consume(lines,t0):
    times={}
    raw=[]
    reason_chunks=0
    previous=0
    finish=model=usage=response_id=None
    done=False
    for line in lines:
        elapsed=round((time.monotonic()-t0)*1000)
        if elapsed-previous>=45000:
            print('Connection active at',elapsed,'ms. Reasoning chunks:',reason_chunks,flush=True)
            previous=elapsed
        if not line.startswith(b'data:'):
            continue
        data=line[5:].strip()
        if data==b'[DONE]':
            done=True
            break
        packet=json.loads(data)
        if 'error' in packet:
            break
        if packet.get('model'):
            model=packet['model']
        if packet.get('id'):
            response_id=packet['id']
        usage=packet.get('usage') or usage
        for part in packet.get('choices') or []:
            delta=part.get('delta') or {}
            # No trace output. Only timestamp the arrival of reasoning and answer chunks.
            if delta.get('reasoning_content'):
                times.setdefault('first_reasoning_ms',elapsed)
                times['last_reasoning_ms']=elapsed
                reason_chunks+=1
            if delta.get('content'):
                times.setdefault('first_answer_ms',elapsed)
                raw.append(delta['content'])
            if part.get('finish_reason'):
                finish=part['finish_reason']
                times['finish_ms']=elapsed
    elapsed=round((time.monotonic()-t0)*1000)
    usage=usage or {}
    inp=usage.get('prompt_tokens')
    out=usage.get('completion_tokens')
    rec=dict(**times,elapsed_ms=elapsed,done=done,reasoning_chunks=reason_chunks,
             model=model,finish=finish,answer=''.join(raw),input=inp,output=out,
             cached=usage.get('prompt_cache_hit_tokens'),
             reasoning=(usage.get('completion_tokens_details') or {}).get('reasoning_tokens'),
             response_hash=old.digest(response_id.encode()) if response_id else None)
    if type(inp)==type(out)==int:
        rec['peak_micro_cny']=inp*2+out*8
    return rec

def run():
    if BASE.exists():
        sys.exit('Existing reservation. Do not retry.')
    req=body()
    assert old.API=='https://api.deepseek.com'
    payload=old.encode(req).encode()
    secret=os.environ.pop('DEEPSEEK_API_KEY','')
    if not secret:
        assert sys.stdin.isatty()
        secret=getpass.getpass('API key (hidden): ')
    if not secret or any(c.isspace() for c in secret):
        sys.exit('Missing API credential.')
    request=urllib.request.Request(old.API+'/chat/completions',data=payload,
                        headers={'Content-Type':'application/json','Authorization':'Bearer '+secret,
                                 'Accept':'text/event-stream'})
    opener=urllib.request.build_opener(old.NoRedirect)
    BASE.mkdir(parents=True,exist_ok=False)
    old.write_new(BASE/'reservation.json',dict(start_utc=old.now(),api=old.API,
                  run=HERE.name,source='Q06-high-4096',request=req,payload_sha256=old.digest(payload),
                  upper_micro_cny=PEAK,budget_micro_cny=5000000,requests=1))
    t0=time.monotonic()
    print('Reserved one call. Streaming.',flush=True)
    try:
        with opener.open(request,timeout=3600) as stream:
            rec=consume(stream,t0)
            rec['http']=stream.status
        if secret in old.encode(rec) or re.search(r'sk-[A-Za-z0-9_-]{12,}',old.encode(rec)):
            raise ValueError('Unexpected credential-like content')
    except Exception as e:
        rec=dict(error=type(e).__name__,http=getattr(e,'code',None),
                 elapsed_ms=round((time.monotonic()-t0)*1000))
    rec['end_utc']=old.now()
    old.write_new(BASE/'reply.json',rec)
    print('Archived once. No retries.')

if __name__=='__main__':
    if not __debug__:
        sys.exit('Validation required.')
    if sys.argv[1:]==['collect']:
        run()
    elif sys.argv[1:]==['check']:
        print(body())
