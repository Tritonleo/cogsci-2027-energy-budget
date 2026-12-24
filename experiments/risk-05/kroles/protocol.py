"""K3.1 Pro only, inert on import. Keys and full responses stay outside the checkout."""
from pathlib import Path
from decimal import Decimal as D,ROUND_CEILING
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from collections import Counter
import csv,sys,json,os,gzip,urllib.request,re
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=BASE.parents[1]
DRAFT=ROOT/'reports/risk-05-kimi31/next'
sys.path.insert(0,str(BASE))
import collect_e2 as wire

RUN='05-kroles-20261224-v1'
NAME='moonshotai/kimi-k3.1-pro'
SLUG=NAME+'-20261023'
VENDOR='Moonshot AI'
LIMIT=15_000_000
CAPS=[32768,16384,8192,4096]
def micro(usd):return int((D(usd)*7500000).to_integral_value(rounding=ROUND_CEILING))
def price(i,o):return D(2*i+10*o)/1000000
def reserve(cap):return micro(price(4096,cap)+D('0.000002'))
def payload(msg,cap):
    assert cap in CAPS
    b=wire.encode(dict(model=NAME,messages=msg,reasoning={'effort':'low'},top_p=1,max_tokens=cap,
       stream=True,stream_options={'include_usage':True},plugins=[],tool_choice='none',
       provider=dict(only=['moonshotai'],allow_fallbacks=False,require_parameters=True,
                     max_price={'prompt':2,'completion':10})))
    assert len(b)<4096
    return b
def score(text):
    def token(s):
        m=re.fullmatch(r'(?:\*\*([甲乙])(。?)\*\*(。?)|([甲乙])。?)',s.strip())
        return (m[1] or m[4]) if m and not (m[2] and m[3]) else ''
    lines=text.strip().splitlines() or ['']
    labels={token(line) for line in lines}-{''}
    whole=text.strip().removesuffix('。')
    return dict(whole=whole if whole in ('甲','乙') else '',first=token(lines[0]),
                separate=next(iter(labels)) if len(labels)==1 else '',conflict=len(labels)>1)
def plan():
    import random
    from verify import data
    from itertools import product
    raw=wire.read(DRAFT/'unsent.jsonl')
    archive={x['ticket']:x for x in wire.read(BASE/'e2-frozen.jsonl')}
    assert len(raw)==len({x['ticket'] for x in raw})==128
    assert len({wire.sha(wire.encode(x['messages'])) for x in raw})==128
    groups=sorted({x['group'] for x in raw})
    assert len(groups)==16
    slots=list(product(['free','random'],'LH','PD'))
    index={(x['group'],x['source'],x['history'],x['role']):x for x in raw}
    def lines(g,s,h,r):return index[g,s,h,r]['messages'][1]['content'].splitlines()
    for g in groups:
        for s,h,r in slots:
            x=index[g,s,h,r]
            p=archive[x['ticket']]
            assert p['messages']==x['messages'] and p['messages'][0]['content']=='请按题目要求作答。'
            left=lines(g,s,h,r)
            assert left[-1].endswith('只回答甲或乙。')
            other=lines(g,'random' if s=='free' else 'free',h,r)
            assert [j for j,(a,b) in enumerate(zip(left,other)) if a!=b]==[1]
            assert lines(g,s,h,'P')[:-1]==lines(g,s,h,'D')[:-1]
            assert [j for j,(a,b) in enumerate(zip(lines(g,s,'L',r),lines(g,s,'H',r))) if a!=b]==[2,3]
            m=data(dict(prompt=p['messages'][1]['content']))
            leads=[max(m,key=lambda a:m[a][0][i]) for i in range(3)]
            assert leads[1:]==[x['higher_mean'],x['higher_variance']]
            assert (leads[0]==leads[1])==x['success_mean_agree']
            x['higher_success']=leads[0]
    assert len({(x['higher_mean'],x['higher_variance'],x['success_mean_agree'],x['n']) for x in raw})==16
    rng=random.Random(512352)
    rng.shuffle(groups)
    rng.shuffle(slots)
    rows=[]
    for turn in range(8):
        order=list(range(16))
        rng.shuffle(order)
        if rows and groups[order[0]]==rows[-1]['group']:order[:2]=order[:2][::-1]
        for i in order:
            x=index[groups[i],*slots[(i+turn)%8]]
            row=dict(x)
            row.update(ticket='KR-%03d'%(len(rows)+1),original=x['ticket'],position=len(rows)+1,block=turn+1,
                       messages_sha256=wire.sha(wire.encode(x['messages'])))
            rows.append(row)
    assert len({x['original'] for x in rows})==128
    return rows
def digest(qs):
    return wire.sha(b''.join(payload(q['messages'],c)+b'\n' for q in qs for c in CAPS))
def verify():
    if not __debug__:raise RuntimeError()
    for l in (HERE/'freeze.sha256').read_text().splitlines():
        h,p=l.split('  ')
        assert wire.sha((ROOT/p).read_bytes())==h,p
    qs=plan()
    assert digest(qs)==(HERE/'order.sha256').read_text().strip()
    return qs
def routes():
    assert wire.HOST['Q']=='https://openrouter.ai/api/v1'
    def read(s):
        with urllib.request.build_opener(wire.Safe).open(wire.HOST['Q']+s,timeout=35) as r:return json.load(r)['data']
    info=next(x for x in read('/models') if x['id']==NAME)
    assert info['canonical_slug']==SLUG and 'low' in info['reasoning']['supported_efforts']
    p=read('/models/'+NAME+'/endpoints')
    assert p['id']==NAME
    es=[e for e in p['endpoints'] if e['provider_name']==VENDOR and e['status']==0 and
        D(e['pricing']['prompt'])<=D('0.000002') and D(e['pricing']['completion'])<=D('0.00001')]
    assert es and {x['tag'] for x in es}=={'moonshotai/mxfp4'}
    for e in es:
        assert e['name']==VENDOR+' | '+SLUG and e['max_completion_tokens']>=max(CAPS)
        assert not e['pricing'].get('overrides') and all(D(e['pricing'].get(t,0))==0 for t in ['request','web_search'])
        assert max(D(e['pricing'].get(x,0)) for x in ('input_cache_read','input_cache_write'))<=D('0.000002')
        assert {'reasoning','reasoning_effort','top_p','tool_choice','max_tokens'}<=set(e['supported_parameters'])
        assert e['supports_tool_choice']['none'] and not e.get('native_tools')
    print('Official standard route and price limits verified.',flush=True)
def settle(k,r):
    u=r['usage']
    i,o=u['prompt_tokens'],u['completion_tokens']
    assert r['models']==[NAME] and r['providers']==[VENDOR] and 0<i<=4096 and 0<o<=max(CAPS)
    assert not (u.get('server_tool_use') or {}).get('web_search_requests')
    cost=D(str(u['cost']))
    assert cost.is_finite() and 0<=cost<=price(i,o)+D('0.000001')
    return micro(max(cost,price(i,o)))
def parse(buf,cap):
    wire.MODEL['K']=NAME
    wire.settle=settle
    r={}
    wire.parse('K',r,buf)
    assert r['usage']['completion_tokens']<=cap and r['micro_cny']<=reserve(cap)
    for line in buf.split(b'\n'):
        if not line.startswith(b'data:'):continue
        b=line[5:].strip()
        if b in (b'',b'[DONE]'):continue
        z=json.loads(b)
        for c in z.get('choices',[]):
            d=c.get('delta') or {}
            assert not any(d.get(k) for k in ['tool_calls','function_call','annotations','citations'])
    return r
def seat(q,cap):
    return dict(run=RUN,ticket=q['ticket'],position=q['position'],cap=cap,hold=reserve(cap),
                body=wire.sha(payload(q['messages'],cap)))
def send(key,q,h):
    b=payload(q['messages'],h['cap'])
    assert h['body']==wire.sha(b)
    buf=bytearray()
    r=dict(ticket=q['ticket'],begin=wire.now(),micro_cny=h['hold'])
    try:
        with wire.connect('Q',key,b) as f:
            r['http']=f.status
            for l in f:
                buf.extend(l)
                if l.strip() in (b'data: [DONE]',b'data:[DONE]'):break
        assert r['http']==200
        r.update(parse(buf,h['cap']))
    except Exception as ex:
        r.update(error=type(ex).__name__,status=getattr(ex,'code',None))
    if any(key.encode() in x or re.search(rb'(?<![A-Za-z0-9_-])sk-[a-zA-Z0-9_-]{16,}',x) for x in [buf,wire.encode(r)]):
        buf.clear()
        r=dict(ticket=q['ticket'],begin=r['begin'],error='redacted',micro_cny=h['hold'])
    r.update(end=wire.now(),raw_sha256=wire.sha(buf))
    return r,gzip.compress(buf,compresslevel=4,mtime=0)
def recover(folder,qs):
    hs=wire.read(folder/'holds.jsonl')
    rs=wire.read(folder/'answers.jsonl')
    h={z['ticket']:z for z in hs}
    a={z['ticket']:z for z in rs}
    assert len(h)==len(hs)<=len(qs)==128 and len(a)==len(rs) and set(a)<=set(h)
    for x,q in zip(hs,qs):
        assert all(x[t]==v for t,v in seat(q,x['cap']).items())
    for t,r in a.items():
        assert r['micro_cny']==(h[t]['hold'] if 'error' in r else settle('K',r))
    cost=sum(a[t]['micro_cny'] if t in a else z['hold'] for t,z in h.items())
    assert 0<=cost<=LIMIT
    return h,a,cost
def status(folder,qs):
    h,a,c=recover(folder,qs)
    print(dict(seats=len(h),archived=len(a),pending=len(h)-len(a),including_holds=c/1e6,
      upper=sum(z['micro_cny'] for z in a.values())/1e6,
      errors=Counter(z['error'] for z in a.values() if 'error' in z),length=sum(z.get('finish')=='length' for z in a.values())),flush=True)
def collect(folder,key,expected):
    qs=verify()
    os.umask(0o077)
    assert folder.is_dir() and not folder.is_symlink() and folder.stat().st_mode&0o077==0
    with wire.exclusive(folder):
        h,a,c=recover(folder,qs)
        assert len(h)==len(a)==expected<128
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
        wire.append(events,dict(run=RUN,kind='start',utc=wire.now(),count=expected,spent=c,ordered=digest(qs)))
        active={}
        ids={z for r in a.values() for z in r.get('response_ids',[])}
        n=expected
        reason=''
        peak=c
        with ThreadPoolExecutor(max_workers=5) as pool:
            while active or n<len(qs):
                while not reason and n<len(qs) and len(active)<5:
                    if n>=1 and len(a)<1:break
                    cap=next((v for v in CAPS if c+reserve(v)<=LIMIT),None)
                    if cap is None or cap<max(CAPS) and active:break
                    row=seat(qs[n],cap)
                    wire.append(folder/'holds.jsonl',dict(row,utc=wire.now()))
                    c+=row['hold']
                    peak=max(peak,c)
                    assert c<=LIMIT
                    active[pool.submit(send,key,qs[n],row)]=row
                    n+=1
                if not active:
                    reason=reason or 'budget'
                    break
                done,_=wait(active,return_when=FIRST_COMPLETED)
                for f in done:
                    row=active.pop(f)
                    r,buf=f.result()
                    t=r['ticket']
                    assert t==row['ticket'] and t not in a
                    with (folder/(t+'.gz')).open('xb') as g:
                        g.write(buf);g.flush();os.fsync(g.fileno())
                    wire.append(folder/'answers.jsonl',r)
                    a[t]=r
                    c+=r['micro_cny']-row['hold']
                    assert 0<c<=LIMIT
                    if 'error' in r:
                        print('Review',t,r.get('status'),r['error'],flush=True)
                        reason='review'
                    if ids.intersection(r.get('response_ids',[])):reason='duplicate'
                    ids.update(r.get('response_ids',[]))
                    if len(a)==1 or len(a)%16==0:
                        print('Archived',len(a),'pending',len(active),'upper incl. holds',c/1e6,flush=True)
        e=dict(run=RUN,kind='end',stop=reason or 'complete',count=n,spent=c,peak=peak,utc=wire.now())
        wire.append(events,e)
        print(e,flush=True)
