"""One authorized matched batch only. Import never initiates a connection."""
from materials import HERE,ROOT,blocks,KEY
import collect_e2 as wire
from decimal import Decimal as D,ROUND_CEILING
from datetime import datetime
from collections import Counter
import json,gzip,os,sys,urllib.request,re
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
RUN='05-qmatch-20261224-v1'
PROFILES={'F':'enabled','H':'high','N':'none','L':'low','X':'xhigh'}
MODELS={k:'qwen/qwen3.7-flash' if k=='F' else 'qwen/qwen4-max' for k in PROFILES}
NAMES={k:v+('-20260727' if k=='F' else '-20261115') for k,v in MODELS.items()}
RATES={k:list(map(D,['0.03','0.13','0.038'] if k=='F' else ['1.425','4.275','1.78125'])) for k in PROFILES}
LIMIT=25_000_000
CAP={k:65536 if k=='F' else 131072 for k in PROFILES}
def micro(d):return int((D(d)*7500000).to_integral_value(rounding=ROUND_CEILING))
def ceiling(k,i,o):
    a,b,c=RATES[k]
    return (max(a,c)*i+b*o)/1000000
HOLD={k:micro(ceiling(k,4096,CAP[k])+D('.000002')) for k in PROFILES}
def payload(k,q):
    a,b,c=RATES[k]
    req=dict(model=MODELS[k],messages=[dict(role='system',content='请按题目要求作答。'),dict(role='user',content=q['question'])],
        top_p=1,stream=True,stream_options={'include_usage':True},tool_choice='none',plugins=[],
        reasoning={'enabled':True} if k=='F' else {'effort':PROFILES[k]},
        provider=dict(only=['alibaba'],allow_fallbacks=False,require_parameters=True,
                      max_price={'prompt':float(a),'completion':float(b)}))
    body=wire.encode(req)
    assert len(body)<4096 and req['model'].endswith(('flash','max'))
    return body
def plan():
    qs=blocks()
    rows=[]
    for j,q in enumerate(qs):
        order='FHNLX'
        for k in order[j%5:]+order[:j%5]:
            rows.append(dict(ticket=k+'-'+q['item'],profile=k,item=q['item'],hold=HOLD[k],body=wire.sha(payload(k,q))))
    assert len(rows)==len(set(x['ticket'] for x in rows))==len(set(x['body'] for x in rows))==240
    return qs,rows
def digest(rows):return wire.sha(b''.join(wire.encode(x)+b'\n' for x in rows))
def verify():
    if not __debug__:raise RuntimeError('Assertions required')
    for l in (HERE/'freeze.sha256').read_text().splitlines():
        h,p=l.split('  ')
        assert wire.sha((ROOT/p).read_bytes())==h,p
    qs,rows=plan()
    assert digest(rows)==(HERE/'order.sha256').read_text().strip()
    return qs,rows
def settle(k,r):
    u=r['usage']
    i,o=u['prompt_tokens'],u['completion_tokens']
    assert 0<i<=4096 and 0<o<=CAP[k]
    assert r['models']==[MODELS[k]] and r['providers']==['Alibaba']
    assert not (u.get('server_tool_use') or {}).get('web_search_requests')
    amount=D(str(u['cost']))
    assert amount.is_finite() and 0<=amount<=ceiling(k,i,o)+D('.000001')
    paid=micro(max(amount,ceiling(k,i,o)))
    assert 0<paid<=HOLD[k]
    return paid
def parse(k,raw):
    wire.MODEL.update(MODELS)
    wire.settle=settle
    result={}
    wire.parse(k,result,raw)
    for line in raw.split(b'\n'):
        if not line.startswith(b'data:'):continue
        b=line[5:].strip()
        if not b or b==b'[DONE]':continue
        z=json.loads(b)
        for c in z.get('choices',[]):
            a=c.get('delta') or {}
            assert not any(a.get(t) for t in ('tool_calls','function_call','annotations','citations'))
    return result
def routes():
    assert wire.HOST['Q']=='https://openrouter.ai/api/v1'
    def info(s):
        with urllib.request.build_opener(wire.Safe).open(wire.HOST['Q']+s,timeout=40) as f:return json.load(f)['data']
    index={item['id']:item for item in info('/models')}
    for k in 'FH':
        m=MODELS[k]
        a=index[m]
        assert a['canonical_slug']==NAMES[k] and a['reasoning']['default_enabled']
        if k=='H':
            assert set(a['reasoning']['supported_efforts'])=={PROFILES[j] for j in 'HNLX'}
            assert a['reasoning']['default_effort']=='high'
        meta=info('/models/'+m+'/endpoints')
        assert meta['id']==m
        es=[e for e in meta['endpoints'] if e['provider_name']=='Alibaba']
        assert es and any(e.get('status')==0 for e in es)
        for e in es:
            assert e['name']=='Alibaba | '+NAMES[k] and e['max_completion_tokens']==CAP[k]
            assert {'top_p','reasoning','tool_choice'}<=set(e['supported_parameters'])
            if k=='H':assert 'reasoning_effort' in e['supported_parameters']
            assert e['supports_tool_choice']['none'] and not e.get('native_tools')
            for attr,cap in zip(('prompt','completion','input_cache_write','input_cache_read'),RATES[k]+RATES[k][:1]):
                assert D(e['pricing'][attr])*1000000<=cap
            assert all(v['min_prompt_tokens']>4096 for v in e['pricing'].get('overrides',[]))
    print('Both endpoints, prices, effort levels and no-tools settings checked.',flush=True)
def send(key,row,q):
    k=row['profile']
    req=payload(k,q)
    assert wire.sha(req)==row['body']
    buf=bytearray()
    r=dict(ticket=row['ticket'],profile=k,begin=wire.now(),micro_cny=row['hold'])
    try:
        with wire.connect('Q',key,req) as f:
            r['http']=f.status
            for line in f:
                buf.extend(line)
                if line.strip() in (b'data: [DONE]',b'data:[DONE]'):break
        assert r['http']==200
        r.update(parse(k,buf))
    except Exception as ex:
        r.update(error=type(ex).__name__,status=getattr(ex,'code',None))
    if any(key.encode() in x or re.search(rb'(?<![A-Za-z0-9_-])sk-[a-zA-Z0-9_-]{16,}',x) for x in [buf,wire.encode(r)]):
        buf.clear()
        r=dict(ticket=row['ticket'],profile=k,begin=r['begin'],error='redacted',micro_cny=row['hold'])
    r.update(end=wire.now(),raw_sha256=wire.sha(buf))
    return r,gzip.compress(buf,compresslevel=4,mtime=0)
def recover(folder,rows):
    hs=wire.read(folder/'holds.jsonl')
    rs=wire.read(folder/'answers.jsonl')
    h={z['ticket']:z for z in hs}
    a={z['ticket']:z for z in rs}
    assert len(h)==len(hs)<=len(rows) and len(a)==len(rs) and set(a)<=set(h)
    for x,y in zip(hs,rows):
        assert x['run']==RUN and all(x[t]==v for t,v in y.items())
    for t,r in a.items():
        k=h[t]['profile']
        assert r['profile']==k and r['micro_cny']==(HOLD[k] if 'error' in r else settle(k,r))
    cost=sum(a[t]['micro_cny'] if t in a else z['hold'] for t,z in h.items())
    assert 0<=cost<=LIMIT
    return h,a,cost
def status(folder,rows):
    h,a,c=recover(folder,rows)
    print(dict(seats=len(h),archived=len(a),pending=len(h)-len(a),reserved_total=c/1e6,
      upper=sum(z['micro_cny'] for z in a.values())/1e6,counts=dict(Counter(z['profile'] for z in a.values())),
      errors=Counter(z['error'] for z in a.values() if 'error' in z),length=sum(z.get('finish')=='length' for z in a.values())),flush=True)
def collect(folder,key,expected):
    qs,rows=verify()
    os.umask(0o077)
    assert folder.is_dir() and not folder.is_symlink() and folder.stat().st_mode&0o077==0
    with wire.exclusive(folder):
        h,a,c=recover(folder,rows)
        assert len(h)==len(a)==expected<240
        if h:
            prev=wire.read(folder/'events.jsonl')[-1]
            assert prev['kind']=='end' and prev['stop']=='review' and prev['count']==expected
            assert all(r.get('error') in (None,'redacted') for r in a.values())
        else:assert not any(f.name!='run.tmp' for f in folder.iterdir())
        routes()
        with wire.connect('Q',key) as f:meta=json.load(f)['data']
        assert meta.get('limit_remaining')!=0
        print('Account checked.',flush=True)
        events=folder/'events.jsonl'
        wire.append(events,dict(run=RUN,kind='start',utc=wire.now(),count=expected,spent=c,ordered=digest(rows)))
        active={}
        ids={z for r in a.values() for z in r.get('response_ids',[])}
        n=expected
        reason=''
        peak=c
        with ThreadPoolExecutor(max_workers=6) as pool:
            while active or n<len(rows):
                while not reason and n<len(rows) and len(active)<6:
                    if n>=5 and len(a)<5:break
                    row=rows[n]
                    if c+row['hold']>LIMIT:break
                    wire.append(folder/'holds.jsonl',dict(row,run=RUN,utc=wire.now()))
                    c+=row['hold']
                    peak=max(peak,c)
                    assert c<=LIMIT
                    active[pool.submit(send,key,row,qs[n//5])]=row
                    n+=1
                if not active:
                    reason=reason or 'budget'
                    break
                done,_=wait(active,return_when=FIRST_COMPLETED)
                for f in done:
                    row=active.pop(f)
                    r,buf=f.result()
                    ticket=r['ticket']
                    assert ticket==row['ticket'] and ticket not in a
                    with (folder/(ticket+'.gz')).open('xb') as g:
                        g.write(buf);g.flush();os.fsync(g.fileno())
                    wire.append(folder/'answers.jsonl',r)
                    a[ticket]=r
                    c+=r['micro_cny']-row['hold']
                    assert 0<c<=LIMIT
                    if 'error' in r:
                        print('Review',ticket,r.get('status'),r['error'],flush=True)
                        reason='review'
                    if ids.intersection(r.get('response_ids',[])):reason='duplicate'
                    ids.update(r.get('response_ids',[]))
                    if len(a)==5 or len(a)%30==0:
                        print('Complete',len(a),'pending',len(active),'upper incl. holds',c/1e6,flush=True)
        e=dict(run=RUN,kind='end',stop=reason or 'complete',count=n,spent=c,peak=peak,utc=wire.now())
        wire.append(events,e)
        print(e,flush=True)
if __name__=='__main__':print(RUN,digest(plan()[1]),HOLD)
