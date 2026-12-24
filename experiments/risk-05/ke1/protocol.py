"""Kimi replication of study 05 experiment one. No network calls at import or from the CLI."""
from pathlib import Path
import sys,os,hashlib,gzip,urllib.request,urllib.error,time,json,re
from decimal import Decimal,ROUND_CEILING
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=BASE.parents[1]
sys.path.insert(0,str(BASE))
import experiment1 as e
from collect_e2 import sha,encode,now,append,read,exclusive,Safe
ORIGIN='https://api.moonshot.cn/v1'
MODEL='kimi-k3.1-pro'
RUN='05-ke1-20261224-v1'
DIGEST='178704fb3693570ffe349928fbc2fbacbd78087284c314919df53d2abb2c7839'
MAX=16384
LIMIT=50_000_000
N=1280
def body(q):
    b=encode(dict(model=MODEL,messages=q['messages'],reasoning_effort='low',tool_choice='none',
                  max_completion_tokens=MAX,stream=True,stream_options={'include_usage':True}))
    assert len(b)<4096
    return b
def order(qs):
    return sha(b''.join(body(q)+b'\n' for q in qs))
def plan():
    assert __debug__
    qs=read(HERE/'e1-frozen.jsonl')
    assert len(qs)==N and qs==list(e.packets(e.schedule(1)))
    assert sha(''.join(q['sha256'] for q in qs).encode())==DIGEST
    assert Counter(Counter(q['sha256'] for q in qs).values())=={1:1024,2:128}
    assert all(q['ticket']==f'E1-{j:04d}' and sha(encode(q['messages']))==q['sha256'] for j,q in enumerate(qs,1))
    assert all(q['messages'][0]=={'role':'system','content':'请按题目要求作答。'} and len(q['messages'])==2 and
               q['messages'][1]['role']=='user' and q['messages'][1]['content'].endswith('只回答甲或乙。') for q in qs)
    return qs
def verify():
    if not __debug__:raise RuntimeError('assertions required')
    for l in (HERE/'freeze.sha256').read_text().splitlines():
        h,p=l.split('  ')
        assert sha((ROOT/p).read_bytes())==h
    qs=plan()
    assert order(qs)==(HERE/'order.sha256').read_text().strip()
    return qs
def upper(i,o):return i*13+o*68
HOLD=upper(4096,MAX)
def fees(u):
    i,o=u['prompt_tokens'],u['completion_tokens']
    assert type(i)==type(o)==int and 0<i<=4096 and 0<o<=MAX and u['total_tokens']==i+o
    p=u.get('prompt_tokens_details') or {}
    c=p.get('cached_tokens',0) or 0
    w=p.get('cache_write_tokens',0) or 0
    assert type(c)==type(w)==int and min(c,w)>=0 and c+w<=i
    reason=(u.get('completion_tokens_details') or {}).get('reasoning_tokens')
    assert reason is None or type(reason)==int and 0<=reason<=o
    assert not (u.get('server_tool_use') or {}).get('web_search_requests')
    return dict(i=i,o=o,cached=c,written=w,thinking=reason,standard=upper(i,o),tenths_micro=10*upper(i-c,o)+13*c)
def connect(key,path,payload=None):
    assert (path in ('/models','/users/me/balance') and payload is None) or (path=='/chat/completions' and payload is not None)
    req=urllib.request.Request(ORIGIN+path,data=payload,headers={'Authorization':'Bearer '+key,
        'Content-Type':'application/json','Accept':'text/event-stream' if payload else 'application/json'})
    return urllib.request.build_opener(Safe).open(req,timeout=420 if payload else 40)
def preflight(key):
    assert ORIGIN=='https://api.moonshot.cn/v1'
    assert re.fullmatch('sk-ms-[a-zA-Z0-9._-]{20,260}',key)
    with connect(key,'/models') as f:
        assert any(x['id']==MODEL for x in json.load(f)['data'])
    with connect(key,'/users/me/balance') as f:
        d=json.load(f,parse_float=Decimal)
        assert d.get('status',True)
        value=Decimal(str(d['data']['available_balance']))
        assert value.is_finite() and value>0
    print('Official model verified. Balance positive. Covers planned 38.2 CNY:',value>=Decimal('38.2'),flush=True)
    return int(value*1_000_000)
def parse(raw):
    out=[]
    ids=set()
    models=set()
    usage=[]
    finishes=[]
    done=False
    for line in raw.splitlines():
        line=line.strip()
        if not line or line.startswith(b':'):continue
        assert not done and line.startswith(b'data:')
        value=line[5:].strip()
        if value==b'[DONE]':
            done=True
            break
        z=json.loads(value)
        assert not z.get('error')
        assert isinstance(z['id'],str) and z['id']
        ids.add(sha(z['id'].encode()))
        models.add(z['model'])
        if z.get('usage'):usage.append(z['usage'])
        for c in z['choices']:
            assert c['index']==0
            d=c.get('delta') or {}
            assert not any(d.get(k) for k in ('tool_calls','function_call','annotations','citations'))
            if d.get('content'):out.append(d['content'])
            if c.get('finish_reason'):finishes.append(c['finish_reason'])
    assert done and len(ids)==len(usage)==len(finishes)==1 and models=={MODEL}
    assert finishes[0] in ('length','stop')
    bill=fees(usage[0])
    assert 0<bill['standard']<=HOLD
    return dict(**bill,finish=finishes[0],receipt=ids.pop(),answer=''.join(out),model=MODEL)
def send(key,q):
    raw=bytearray()
    r=dict(ticket=q['ticket'],begin=now(),standard=HOLD)
    try:
        with connect(key,'/chat/completions',body(q)) as f:
            assert f.status==200
            for l in f:
                raw.extend(l)
                if l.strip() in (b'data: [DONE]',b'data:[DONE]'):break
            rates={n:v for n,v in f.headers.items() if n.lower() in
                   ('x-ratelimit-limit-requests','x-ratelimit-limit-rpm','x-ratelimit-limit-concurrency') and v.isdigit()}
        r.update(parse(raw),limits=rates)
    except Exception as ex:
        r.update(error=type(ex).__name__,status=getattr(ex,'code',None))
    if any(key.encode() in v or re.search(rb'(?<![a-zA-Z0-9_-])sk-[a-zA-Z0-9._-]{16,}',v) for v in [raw,encode(r)]):
        raw.clear()
        r=dict(ticket=q['ticket'],begin=r['begin'],error='redacted',standard=HOLD)
    r.update(end=now(),raw_sha=sha(raw))
    return r,gzip.compress(raw,compresslevel=4,mtime=0)
def slot(q):
    return dict(ticket=q['ticket'],run=RUN,hold=HOLD,sha256=q['sha256'],payload=sha(body(q)))
def recover(folder,qs):
    hs=read(folder/'holds.jsonl')
    rs=read(folder/'answers.jsonl')
    h={z['ticket']:z for z in hs}
    a={z['ticket']:z for z in rs}
    assert len(h)==len(hs)<=N and len(a)==len(rs) and set(a)<=set(h)
    for x,q in zip(hs,qs):
        assert all(x[k]==v for k,v in slot(q).items())
    for r in rs:
        if 'error' in r:assert r['standard']==HOLD
        else:
            assert r['model']==MODEL and r['standard']==upper(r['i'],r['o'])<=HOLD
            assert r['tenths_micro']==10*upper(r['i']-r['cached'],r['o'])+13*r['cached']
    total=sum(a[t]['standard'] if t in a else HOLD for t in h)
    assert 0<=total<=LIMIT
    return h,a,total
def status(folder,qs):
    h,a,c=recover(folder,qs)
    print(dict(held=len(h),archived=len(a),pending=len(h)-len(a),left=N-len(h),incl_holds=c/1e6,
       settled_upper=sum(r['standard'] for r in a.values() if 'error' not in r)/1e6,
       estimate=sum(r.get('tenths_micro',0) for r in a.values())/1e7,
       error_counts=dict(Counter(r.get('status') or r['error'] for r in a.values() if 'error' in r)),
       length=sum(r.get('finish')=='length' for r in a.values()),
       format=sum(e.classify(dict(r,sent=True))=='format' for r in a.values())),flush=True)
def collect(folder,key,expected,profile):
    qs=verify()
    os.umask(0o077)
    assert folder.is_dir() and not folder.is_symlink() and not folder.stat().st_mode&0o077
    jobs,min_gap={'tier0':(1,20.5),'tier1':(12,0.69),'tier2':(18,0.69)}[profile]
    with exclusive(folder):
        h,a,c=recover(folder,qs)
        assert len(h)==len(a)==expected<N
        events=folder/'events.jsonl'
        if h:
            prev=read(events)[-1]
            assert prev['kind']=='end' and prev['count']==expected and prev['spent']==c and prev['stop']=='review'
            assert all('error' not in r or r.get('status')==429 for r in a.values())
        else:assert not any(x.name!='run.tmp' for x in folder.iterdir())
        available=preflight(key)
        allowed=min(LIMIT,c+available)
        assert c+HOLD<=allowed
        append(events,dict(kind='start',run=RUN,utc=now(),order=order(qs),count=expected,profile=profile,spent=c))
        receipts={r['receipt'] for r in a.values() if 'receipt' in r}
        assert len(receipts)==sum('receipt' in r for r in a.values())
        n=expected
        peak=c
        reason=''
        active={}
        next_slot=0.
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            while active or n<N:
                room=not reason and n<N and len(active)<jobs and c+HOLD<=allowed and (len(a)>0 or n==0)
                if room and qs[n]['sha256'] in {z['sha256'] for z in active.values()}:room=False
                if room and next_slot<=time.monotonic():
                    q=qs[n]
                    x=slot(q)
                    append(folder/'holds.jsonl',dict(x,utc=now()))
                    c+=HOLD
                    peak=max(peak,c)
                    assert c<=allowed<=LIMIT
                    active[pool.submit(send,key,q)]=x
                    n+=1
                    next_slot=time.monotonic()+min_gap
                    continue
                if not active:
                    if room:
                        time.sleep(max(0,next_slot-time.monotonic()))
                        continue
                    reason=reason or ('budget' if allowed==LIMIT else 'balance')
                    break
                done,_=wait(active,timeout=max(0,next_slot-time.monotonic()) if room else None,return_when=FIRST_COMPLETED)
                for future in done:
                    x=active.pop(future)
                    r,buf=future.result()
                    t=r['ticket']
                    assert t==x['ticket'] and t not in a
                    with (folder/(t+'.gz')).open('xb') as f:
                        f.write(buf);f.flush();os.fsync(f.fileno())
                    append(folder/'answers.jsonl',r)
                    a[t]=r
                    c+=r['standard']-HOLD
                    assert c<=allowed
                    if 'error' in r:
                        reason='review'
                        print('Review',t,r['error'],r.get('status'),flush=True)
                    elif r['receipt'] in receipts:reason='duplicate'
                    else:receipts.add(r['receipt'])
                    if len(a)==1 or len(a)%64==0:
                        print('Archived',len(a),'in flight',len(active),'incl holds',c/1e6,
                              'truncated',sum(v.get('finish')=='length' for v in a.values()),flush=True)
        end=dict(kind='end',run=RUN,utc=now(),count=n,spent=c,peak=peak,stop=reason or 'complete')
        append(events,end)
        print(end,flush=True)
