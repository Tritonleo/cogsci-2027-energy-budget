"""Study 05 E2. One ledger, no retries. Offline by default. Uses stdlib only."""
import os, sys, re, json, hashlib, gzip, time, urllib.request, urllib.error
from contextlib import contextmanager
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
from collections import Counter

BASE=Path(__file__).resolve().parent
RAW=BASE/'e2-data'
RUN='05-e2-20261222-v1'
MODEL={'DS':'deepseek-flash','Q':'qwen/qwen3.7-flash'}
HOST={'DS':'https://api.deepseek.com','Q':'https://openrouter.ai/api/v1'}
HOLD={'DS':140000,'Q':20000}
WORKERS={'DS':64,'Q':32}
CAP=16384
LIMIT=85_000_000
START=datetime.fromisoformat('2026-12-22T18:00:00+08:00')
END=datetime.fromisoformat('2026-12-23T08:50:00+08:00')
DIGEST='24cbf06630b13fb2e9b69fd542a25246339749a7ca890726e3da85280155cba1'
def now():return datetime.now(timezone.utc).isoformat()
def sha(data):return hashlib.sha256(data).hexdigest()
def encode(record):return json.dumps(record,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def read(path):
    if not path.is_file():return []
    with path.open('rb') as f:return [json.loads(line) for line in f]
def append(path,record):
    with path.open('ab') as f:
        f.write(record if isinstance(record,bytes) else encode(record)+b'\n')
        f.flush()
        os.fsync(f.fileno())

def verify():
    if not __debug__:raise RuntimeError('Assertions required')
    for filename in ['manifest.sha256','freeze-e2.sha256']:
        for line in (BASE/filename).read_text().splitlines():
            ref,file=line.split('  ')
            assert ref==sha((BASE/file).read_bytes()),file
    plan=read(BASE/'e2-frozen.jsonl')
    assert len(plan)==3008 and sha(''.join(p['sha256'] for p in plan).encode())==DIGEST
    for i,p in enumerate(plan,1):
        assert p['ticket']==f'E2-{i:04d}' and p['sha256']==sha(encode(p['messages']))
        for k in MODEL:assert len(payload(k,p))<3500
    return plan

def payload(k,p):
    base=dict(model=MODEL[k],messages=p['messages'],top_p=1,max_tokens=CAP,stream=True,
              stream_options={'include_usage':True})
    if k=='Q':
        base.update(reasoning={'enabled':True},provider={'only':['alibaba'],'allow_fallbacks':False,
             'require_parameters':True,'max_price':{'prompt':0.03,'completion':0.13}})
    else:base.update(thinking={'type':'enabled'},reasoning_effort='low')
    return encode(base)

class Safe(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None

def connect(k,key,body=None):
    part='/chat/completions' if body else ('/key' if k=='Q' else '/user/balance')
    req=urllib.request.Request(HOST[k]+part,data=body,headers={'Authorization':'Bearer '+key,
        'Content-Type':'application/json','Accept':'text/event-stream' if body else 'application/json'})
    return urllib.request.build_opener(Safe).open(req,timeout=420 if body else 30)

def allowed(k,ts):
    return (k=='Q' or START<=datetime.fromisoformat(ts)) and datetime.fromisoformat(ts)<END

def settle(k,r):
    u=r['usage']
    inp,out=u['prompt_tokens'],u['completion_tokens']
    assert 0<inp<=4096 and 0<out<=CAP
    if k=='DS':
        h=u.get('prompt_cache_hit_tokens') or 0
        assert 0<=h<=inp
        factor=1 if all(allowed(k,r[f]) for f in ('begin','end')) else 2
        cost=(factor*(100*(inp-h)+2*h+400*out)+99)//100
    else:
        usd=Decimal(str(u['cost']))
        assert usd.is_finite() and usd>=0
        upper=Decimal('0.000000038')*inp+Decimal('0.00000013')*out
        assert usd<=upper+Decimal('0.000001')
        cost=int((max(usd,upper)*7500000).to_integral_value(rounding=ROUND_CEILING))
    assert 0<cost<=HOLD[k]
    return cost

def parse(k,r,raw):
    names,providers,ids=set(),set(),set()
    ans,reason,details=[],[],[]
    done=False
    for line in raw.split(b'\n'):
        if not line.startswith(b'data:'):continue
        data=line[5:].strip()
        if not data:continue
        if data==b'[DONE]':
            done=True
            break
        o=json.loads(data)
        if o.get('error'):raise ValueError('API error')
        if o.get('id'):ids.add(o['id'])
        if o.get('model'):names.add(o['model'])
        if o.get('provider'):providers.add(o['provider'])
        if o.get('usage'):r['usage']=o['usage']
        for c in o.get('choices',[]):
            if c.get('error'):raise ValueError('generation error')
            d=c.get('delta') or {}
            ans.append(d.get('content') or '')
            reason.append(d.get('reasoning_content') or d.get('reasoning') or '')
            if not (d.get('reasoning_content') or d.get('reasoning')):
                details.extend(x.get('text') or '' for x in d.get('reasoning_details') or [])
            if c.get('finish_reason'):r['finish']=c['finish_reason']
    r.update(answer=''.join(ans),reasoning=''.join(reason) or ''.join(details),
             models=sorted(names),providers=sorted(providers),response_ids=sorted(ids),done=done)
    if names!={MODEL[k]} or (k=='Q' and providers!={'Alibaba'}): raise RuntimeError('identity')
    if not (len(ids)==1 and done and r.get('finish') in ('stop','length') and 'usage' in r):
        raise ValueError('incomplete')
    r['micro_cny']=settle(k,r)

def send(k,p,key):
    b=payload(k,p)
    r=dict(configuration=k,ticket=p['ticket'],sha256=p['sha256'],run_id=RUN,sent=True,
           begin=now(),micro_cny=HOLD[k],body_sha256=sha(b),answer='',finish=None)
    buf=bytearray()
    try:
        if not allowed(k,r['begin']):
            r['sent']=False
            raise RuntimeError('window')
        with connect(k,key,b) as resp:
            r['http']=resp.status
            for line in resp:
                buf.extend(line)
                if line.strip() in (b'data: [DONE]',b'data:[DONE]'):break
        r['end']=now()
        parse(k,r,buf)
    except Exception as exc:
        if isinstance(exc,urllib.error.HTTPError):
            r['http']=exc.code
            try:buf.extend(exc.read(32768))
            except Exception:pass
        r.update(end=now(),error=type(exc).__name__,micro_cny=HOLD[k])
        if not r.get('done'):r['finish']=None
    if any(key.encode() in t or re.search(rb'sk-[a-zA-Z0-9_-]{16,}',t) for t in (buf,encode(r))):
        buf.clear()
        r=dict(configuration=k,ticket=p['ticket'],sha256=p['sha256'],run_id=RUN,sent=True,begin=r['begin'],
               end=now(),error='redacted',micro_cny=HOLD[k],body_sha256=sha(b),answer='',finish=None)
    r['raw_sha256']=sha(buf)
    return r,gzip.compress(buf,compresslevel=4,mtime=0)

def recover(root,plan):
    hs,answers={},{}
    for source,target in [('holds',hs),('answers',answers)]:
        for k in MODEL:
            for r in read(root/f'{k}-{source}.jsonl'):
                x=k,r['ticket']
                assert x not in target and r['configuration']==k and r['run_id']==RUN
                i=int(x[1][3:])-1
                assert 0<=i<len(plan) and x[1]==plan[i]['ticket'] and plan[i]['sha256']==r['sha256']
                assert r['body_sha256']==sha(payload(k,plan[i]))
                if source=='holds':
                    assert r['micro_cny']==HOLD[k]
                elif r.get('error'):
                    assert r['micro_cny']==HOLD[k]
                elif 'usage' in r:
                    assert r['micro_cny']==settle(k,r)
                else:
                    assert r['micro_cny']==HOLD[k]
                target[x]=r
    assert set(answers)<=set(hs)
    for k in MODEL:
        seen=[x[1] for x in hs if x[0]==k]
        assert seen==[p['ticket'] for p in plan[:len(seen)]]
    reserved=sum(answers.get(x,h)['micro_cny'] for x,h in hs.items())
    assert reserved<=LIMIT
    return hs,answers,reserved

def collect(k,key,plan,root=RAW,workers=None,limit=LIMIT,request=send):
    hs,answers,spent=recover(root,plan)
    idx=sum(x[0]==k for x in hs)
    if idx==len(plan):raise SystemExit('Already dispatched. No calls.')
    pending={}
    known={y for a in answers.values() for y in a.get('response_ids',[])}
    count=sum(x[0]==k for x in answers)
    assert 0<limit<=LIMIT and 0<(workers or WORKERS[k])<=WORKERS[k]
    n=workers or WORKERS[k]
    append(root/'events.jsonl',dict(utc=now(),kind='start',model=k,from_index=idx,workers=n,
        run=RUN,spent_micro=spent,unsettled=len(hs)-len(answers),digest=DIGEST))
    reason=''
    successes=0
    with ThreadPoolExecutor(max_workers=n) as pool:
        while pending or idx<len(plan):
            while (not reason and idx<len(plan) and len(pending)<(n if successes else 1)
                   and spent+HOLD[k]<=limit):
                if request is send and not allowed(k,now()):
                    reason='window'
                    break
                p=plan[idx]
                if p['sha256'] in pending.values():break
                append(root/f'{k}-holds.jsonl',dict(configuration=k,run_id=RUN,ticket=p['ticket'],
                    sha256=p['sha256'],body_sha256=sha(payload(k,p)),utc=now(),micro_cny=HOLD[k]))
                spent+=HOLD[k]
                pending[pool.submit(request,k,p,key)]=p['sha256']
                idx+=1
            if not pending:
                reason=reason or 'budget'
                break
            done,_=wait(pending,return_when=FIRST_COMPLETED)
            for f in done:
                r,gz=f.result()
                assert r['sha256']==pending.pop(f) and 0<r['micro_cny']<=HOLD[k]
                fn=f"{k}-frames-{(int(r['ticket'][3:])-1)//32:02d}.gz"
                path=root/fn
                r.update(frame=fn,offset=path.stat().st_size if path.exists() else 0,size=len(gz))
                append(path,gz)
                append(root/f'{k}-answers.jsonl',r)
                spent+=r['micro_cny']-HOLD[k]
                count+=1
                assert spent<=limit
                if set(r.get('response_ids',[])) & known:reason='duplicate ID'
                known.update(r.get('response_ids',[]))
                if r.get('error'):
                    reason='review'
                    print('Review',r['ticket'],r.get('http'),r['error'],flush=True)
                else:successes+=1
                if count==1 or count%100==0:
                    print(k,count,'archived',len(pending),'in flight, settled upper CNY',
                          round((spent-len(pending)*HOLD[k])/1e6,6),flush=True)
    end=dict(utc=now(),kind='end',model=k,sent=idx,archived=count,stop=reason or 'complete',spent_micro=spent)
    append(root/'events.jsonl',end)
    print(end,flush=True)
    return end

@contextmanager
def exclusive(root):
    with (root/'run.tmp').open('a+b') as lock:
        if os.name=='nt':
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield

def preflight(k,key):
    try:
        with connect(k,key) as resp:info=json.load(resp)
        if k=='DS' and not info.get('is_available'):
            raise SystemExit('Insufficient DeepSeek balance')
        if k=='Q' and info['data'].get('limit_remaining')==0:
            raise SystemExit('OpenRouter key limit reached')
        route='/models' if k=='DS' else '/models/qwen/qwen3.7-flash/endpoints'
        req=urllib.request.Request(HOST[k]+route,headers={'Authorization':'Bearer '+key} if k=='DS' else {})
        with urllib.request.build_opener(Safe).open(req,timeout=45) as resp:items=json.load(resp)['data']
        if k=='DS':
            if not any(m['id']==MODEL[k] for m in items):raise SystemExit('Missing Flash route')
        else:
            matched=[e for e in items['endpoints'] if e['provider_name']=='Alibaba' and
                     e['name']=='Alibaba | qwen/qwen3.7-flash-20260727']
            if not matched:raise SystemExit('Qwen provider changed')
            e=matched[0]
            if not {'reasoning','top_p','max_tokens'}<=set(e['supported_parameters']):
                raise SystemExit('Qwen parameters unavailable')
            if e['max_completion_tokens']<CAP:raise SystemExit('Qwen token limit too small')
            for name,max_rate in [('prompt','0.00000003'),('completion','0.00000013'),
                                  ('input_cache_write','0.000000038'),('input_cache_read','0.00000003')]:
                if Decimal(str(e['pricing'][name]))>Decimal(max_rate):
                    raise SystemExit('Price changed')
    except Exception as exc:
        raise SystemExit(k+' account or endpoint check failed: '+str(getattr(exc,'code',type(exc).__name__))) from None
    print('Account and route check OK',k,flush=True)

def main():
    plan=verify()
    if len(sys.argv)==1:
        print('Offline verified',len(plan),'E2 only')
        return
    if len(sys.argv)!=3 or sys.argv[1] not in ('check','collect') or sys.argv[2] not in (*MODEL,'both'):
        raise SystemExit('Check command and configuration')
    mode,which=sys.argv[1:]
    os.umask(0o077)
    from local_input_e2 import protected
    with exclusive(BASE):
        holds,_,_=recover(RAW,plan)
        stages=[k for k in (('DS','Q') if which=='both' else (which,))
                if sum(x[0]==k for x in holds)<len(plan)]
        if not stages:raise SystemExit('Already dispatched. No calls.')
        if mode=='collect' and not all(allowed(k,now()) for k in stages):
            raise SystemExit('Outside sending window')
        keys=protected(stages,mode)
        for k in stages:preflight(k,keys[k])
        if mode=='check':return
        verify()
        RAW.mkdir(exist_ok=True)
        for k in stages:
            if k!=stages[0]:preflight(k,keys[k])
            result=collect(k,keys.pop(k),plan)
            if result['stop']!='complete':raise SystemExit('Stopped for '+result['stop'])

if __name__=='__main__':main()
