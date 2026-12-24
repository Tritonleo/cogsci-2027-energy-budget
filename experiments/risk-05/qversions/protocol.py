"""Isolated three-model pilot. Import does not read any key or start a request."""
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from decimal import Decimal as D,ROUND_CEILING
from datetime import datetime
from pathlib import Path
import os,sys,json,urllib.request,hashlib,gzip,re
from collections import Counter
from design import design,ROOT,BASE
import collect_e2 as wire
HERE=Path(__file__).resolve().parent
RUN='05-versions-20261224-v1'
MODELS={'F':'qwen/qwen3.8-flash','M':'qwen/qwen3.8-max-0902','T':'qwen/qwen4-max'}
NAMES={'F':'qwen/qwen3.8-flash-20260826','M':'qwen/qwen3.8-max-20260902','T':'qwen/qwen4-max-20261115'}
RATES={k:list(map(D,t)) for k,t in {'F':['0.15','0.47','0.2'],'M':['2','6','2.5'],
                                 'T':['1.425','4.275','1.78125']}.items()}
LIMIT=10_000_000
CAP=16384
START=datetime.fromisoformat('2026-12-24T02:13:00+08:00')
END=datetime.fromisoformat('2026-12-24T04:13:00+08:00')
def allowed(ts):return START<=datetime.fromisoformat(ts)<END
def micro(usd):return int((D(usd)*7500000).to_integral_value(rounding=ROUND_CEILING))
def ceiling(k,i,o):
    a,b,c=RATES[k]
    return (max(a,c)*i+b*o)/1000000
HOLD={k:micro(ceiling(k,4096,CAP)+D('.000002')) for k in MODELS}

def payload(k,q):
    a,b,c=RATES[k]
    msg=[dict(role='system',content='请按题目要求作答。'),dict(role='user',content=q['text'])]
    body=wire.encode(dict(model=MODELS[k],messages=msg,top_p=1,max_tokens=CAP,
        stream=True,stream_options={'include_usage':True},reasoning={'enabled':True},
        provider=dict(only=['alibaba'],allow_fallbacks=False,require_parameters=True,
                      max_price={'prompt':float(a),'completion':float(b)})))
    assert len(body)<4096
    return body

def plan():
    questions=design(30)
    assert len(questions)==30 and len({x['text'] for x in questions})==26
    rows=[]
    for j,q in enumerate(questions):
        for k in ('FMT','MTF','TFM')[j%3]:
            rows.append(dict(ticket=k+'-'+q['item'],model=k,item=q['item'],hold=HOLD[k],
                             body=wire.sha(payload(k,q))))
    return questions,rows

def digest(rows):return wire.sha(b''.join(wire.encode(q)+b'\n' for q in rows))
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
    assert 0<i<=4096 and 0<o<=CAP
    assert r['providers']==['Alibaba'] and r['models']==[MODELS[k]]
    amount=D(str(u['cost']))
    assert amount.is_finite() and 0<=amount<=ceiling(k,i,o)+D('.000001')
    paid=micro(max(amount,ceiling(k,i,o)))
    assert 0<paid<=HOLD[k]
    return paid

def parse(k,buf):
    wire.MODEL.update(MODELS)
    wire.settle=settle
    raw={}
    wire.parse(k,raw,buf)
    assert raw['providers']==['Alibaba']
    return raw

def preflight(key):
    assert wire.HOST['Q']=='https://openrouter.ai/api/v1'
    with wire.connect('Q',key) as resp:meta=json.load(resp)['data']
    if meta.get('limit_remaining')==0:raise RuntimeError('limit')
    for k,m in MODELS.items():
        with urllib.request.build_opener(wire.Safe).open(wire.HOST['Q']+'/models/'+m+'/endpoints',timeout=35) as r:
            a=json.load(r)['data']
        assert a['id']==m
        es=[e for e in a['endpoints'] if e.get('provider_name')=='Alibaba']
        assert es and any(e.get('status')==0 for e in es)
        for e in es:
            assert e['name']=='Alibaba | '+NAMES[k]
            assert e['max_completion_tokens']>=CAP
            assert {'top_p','reasoning','max_tokens'}<=set(e['supported_parameters'])
            for attr,cap in zip(['prompt','completion','input_cache_write','input_cache_read'],RATES[k]+RATES[k][:1]):
                assert D(e['pricing'][attr])*1000000<=cap
    print('Account, routes and tariffs checked.',flush=True)

def send(key,row,q):
    k=row['model']
    req=payload(k,q)
    assert wire.sha(req)==row['body']
    buf=bytearray()
    res=dict(ticket=row['ticket'],model=k,begin=wire.now(),micro_cny=row['hold'],sent=False)
    try:
        assert allowed(res['begin'])
        res['sent']=True
        with wire.connect('Q',key,req) as r:
            res['http']=r.status
            for line in r:
                buf.extend(line)
                if line.strip() in (b'data: [DONE]',b'data:[DONE]'):break
        assert res['http']==200
        res.update(parse(k,buf))
    except Exception as e:
        res.update(error=type(e).__name__,status=getattr(e,'code',None))
    if any(key.encode() in x or re.search(rb'sk-[a-zA-Z0-9_-]{16,}',x) for x in [buf,wire.encode(res)]):
        buf.clear()
        res=dict(ticket=row['ticket'],model=k,begin=res['begin'],sent=res['sent'],error='redacted',micro_cny=row['hold'])
    res.update(end=wire.now(),raw_sha256=wire.sha(buf))
    return res,gzip.compress(buf,compresslevel=4,mtime=0)

def recover(folder,rows):
    holds=wire.read(folder/'holds.jsonl')
    answers=wire.read(folder/'answers.jsonl')
    assert len(holds)<=90
    for a,b in zip(holds,rows):
        assert a['run']==RUN and all(a[k]==v for k,v in b.items()) and allowed(a['utc'])
    h={a['ticket']:a for a in holds}
    rs={a['ticket']:a for a in answers}
    assert len(rs)==len(answers) and len(h)==len(holds) and set(rs)<=set(h)
    for ticket,r in rs.items():
        k=h[ticket]['model']
        assert r['model']==k
        assert r['micro_cny']==(HOLD[k] if 'error' in r else settle(k,r))
    cost=sum(rs[t]['micro_cny'] if t in rs else v['hold'] for t,v in h.items())
    assert 0<=cost<=LIMIT
    return h,rs,cost

def state(folder,rows):
    h,a,cost=recover(folder,rows)
    return dict(reserved=len(h),archived=len(a),pending=len(h)-len(a),upper=cost/1e6,
                by_model=dict(Counter(r['model'] for r in a.values())),
                errors=dict(Counter(r['error'] for r in a.values() if 'error' in r)),
                truncated=sum(r.get('finish')=='length' for r in a.values()))

def collect(folder,key):
    qs,rows=verify()
    os.umask(0o077)
    assert folder.is_dir() and not folder.is_symlink() and folder.stat().st_mode&0o077==0
    assert allowed(wire.now())
    with wire.exclusive(folder):
        h,answers,spent=recover(folder,rows)
        assert len(h)==len(answers)<90
        if h:assert wire.read(folder/'events.jsonl')[-1]['kind']=='end'
        preflight(key)
        active={}
        ids={z for r in answers.values() for z in r.get('response_ids',[])}
        n=len(h)
        wire.append(folder/'events.jsonl',dict(run=RUN,kind='start',utc=wire.now(),ordered=digest(rows),count=n,spent=spent))
        reason=''
        with ThreadPoolExecutor(max_workers=12) as pool:
            while active or n<len(rows):
                while not reason and n<len(rows) and len(active)<12:
                    if n>=3 and len(answers)<3:break
                    row=rows[n]
                    k=row['model']
                    if n>=78 and any(p['ticket'][2:]==qs[n//3]['repeat_of'] for p in active.values()):break
                    if spent+row['hold']>LIMIT:break
                    stamp=wire.now()
                    if not allowed(stamp):
                        reason='window'
                        break
                    wire.append(folder/'holds.jsonl',dict(row,run=RUN,utc=stamp))
                    spent+=row['hold']
                    active[pool.submit(send,key,row,qs[n//3])]=row
                    n+=1
                if not active:
                    reason=reason or 'budget'
                    break
                done,_=wait(active,return_when=FIRST_COMPLETED)
                for f in done:
                    row=active.pop(f)
                    r,buf=f.result()
                    ticket=r['ticket']
                    assert ticket==row['ticket'] and ticket not in answers
                    with (folder/(ticket+'.gz')).open('xb') as g:
                        g.write(buf);g.flush();os.fsync(g.fileno())
                    wire.append(folder/'answers.jsonl',r)
                    answers[ticket]=r
                    spent+=r['micro_cny']-row['hold']
                    assert 0<spent<=LIMIT
                    if 'error' in r:
                        print('Review',ticket,r.get('status'),r['error'],flush=True)
                        reason='review'
                    if ids.intersection(r.get('response_ids',[])):reason='duplicate'
                    ids.update(r.get('response_ids',[]))
                    if len(answers)==3 or len(answers)%15==0:
                        print('archived',len(answers),'pending',len(active),'upper including holds',spent/1e6,flush=True)
        e=dict(run=RUN,kind='end',stop=reason or 'complete',count=n,spent=spent,utc=wire.now())
        wire.append(folder/'events.jsonl',e)
        print(e,flush=True)
if __name__=='__main__':
    print(RUN,digest(plan()[1]),HOLD)
