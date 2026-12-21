"""Private one-run collector for DeepSeek's public API response fields."""
from design import BASE, CAP, HOLD, MODEL, LIMIT, shab as sha, load, payload, encode
from verify import validate, HASH
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timezone, timedelta
from pathlib import Path
import getpass, time, sys, re, os, json, urllib.request

RAW=BASE/'raw'
API='https://api.deepseek.com'
WORKERS=40
EARLIEST=datetime.fromisoformat('2026-12-21T18:00:00+08:00')
LAST=datetime.fromisoformat('2026-12-22T08:50:00+08:00')

def eligible(t):
    return EARLIEST<=datetime.fromisoformat(t)<LAST and idle(t,10)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def connect(secret, body=None):
    if not eligible(now()): raise RuntimeError('Outside authorized window')
    url=API+('/models' if body is None else '/chat/completions')
    headers={'Authorization':'Bearer '+secret,'Content-Type':'application/json',
             'Accept':'application/json' if body is None else 'text/event-stream'}
    req=urllib.request.Request(url, data=body, headers=headers)
    return urllib.request.build_opener(NoRedirect).open(req,timeout=360)

def now():
    return datetime.now(timezone.utc).isoformat()

def idle(t,guard=0):
    dt=datetime.fromisoformat(t).astimezone(timezone(timedelta(hours=8)))
    m=dt.hour*60+dt.minute
    # Avoid the two peak periods, including a 10-minute sending buffer.
    return dt.weekday()>=5 or (m<540-guard or 720<=m<840-guard or m>=1080)
def settle(rec):
    # Use published price, integer micro-yuan rounded up per call, including cache hits.
    peak=2*rec['prompt_tokens']+8*rec['completion_tokens']
    rec['peak_micro_cny']=peak
    hit=rec['cache_hit_tokens'] or 0
    assert 0<=hit<=rec['prompt_tokens']
    hundredths=100*(rec['prompt_tokens']-hit)+2*hit+400*rec['completion_tokens']
    rate=1 if all(idle(rec[k]) for k in ('start_utc','end_utc')) and rec['elapsed_ms']<600000 else 2
    rec['rate']=rate
    rec['micro_cny']=(hundredths*rate+99)//100
    assert 0<rec['micro_cny']<=peak<=HOLD

def append(path,r):
    with path.open("ab") as f:
        f.write(encode(r)+b"\n")
        f.flush()
        os.fsync(f.fileno())

def parse(stream,rec):
    rec.update(answer='',reasoning_content='',done=False,finish=None)
    for line in stream:
        if not line.startswith(b'data:'): continue
        buf=line[5:].strip()
        if buf==b'[DONE]':
            rec['done']=True
            break
        if not buf:continue
        obj=json.loads(buf)
        if obj.get('error'):raise ValueError('service')
        if obj.get('id'):rec['response_hash']=sha(obj['id'].encode())
        if obj.get('model'):rec['model']=obj['model']
        for ch in obj.get('choices') or []:
            d=ch.get('delta') or {}
            rec['answer']+=d.get('content') or ''
            rec['reasoning_content']+=d.get('reasoning_content') or ''
            if ch.get('finish_reason'):rec['finish']=ch['finish_reason']
        u=obj.get('usage')
        if u:
            rec.update(prompt_tokens=u['prompt_tokens'],completion_tokens=u['completion_tokens'],
                       cache_hit_tokens=u.get('prompt_cache_hit_tokens'),
                       reasoning_tokens=(u.get('completion_tokens_details') or {}).get('reasoning_tokens'))
    assert rec['done'] and rec['model']==MODEL and rec['finish'] in ('stop','length')
    assert 0<rec['prompt_tokens']<=2048 and 0<rec['completion_tokens']<=CAP and rec['response_hash']
    assert isinstance(rec['reasoning_content'],str)
    rec['reasoning_sha256']=sha(rec['reasoning_content'].encode())

def request(secret,r):
    rec={'start_utc':now(),'seq':r['seq'],'payload_hash':r['payload_hash']}
    start=time.monotonic()
    try:
        body=payload(r)
        assert sha(body)==r['payload_hash']
        with connect(secret,body) as stream:
            rec['http']=stream.status
            parse(stream,rec)
        rec['end_utc']=now()
        rec['elapsed_ms']=round((time.monotonic()-start)*1000)
        settle(rec)
    except Exception as e:
        rec.update(error=type(e).__name__,http=getattr(e,'code',rec.get('http')),end_utc=now(),micro_cny=HOLD)
    rec['elapsed_ms']=round((time.monotonic()-start)*1000)
    if secret.encode() in encode(rec) or re.search(rb'sk-[a-zA-Z0-9_-]{12,}',encode(rec)):
        return dict(seq=r['seq'],micro_cny=HOLD,error='redacted')
    return rec

def run(qs,folder,secret,send=request,limit=LIMIT,workers=WORKERS):
    assert 0<limit<=LIMIT
    if send is request and not eligible(now()):raise SystemExit('Outside authorized window')
    folder.mkdir(exist_ok=False)
    append(folder/'start.json',dict(utc=now(),model=MODEL,host=API,plan=HASH,
          advertised='DeepSeek-V4.1-Flash-1214',limit=limit,hold=HOLD,cap=CAP,workers=workers))
    pending={}
    spent=0
    sent=0
    count=0
    seen=set()
    reason='complete'
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while pending or sent<len(qs):
            while reason=='complete' and sent<len(qs) and len(pending)<(workers if count else 1) and spent+(len(pending)+1)*HOLD<=limit:
                if sent in (768,816,912) and pending:break
                if send is request and not eligible(now()):
                    reason='window'
                    break
                r=qs[sent]
                if r['payload_hash'] in pending.values():break
                append(folder/'holds.jsonl',dict(seq=r['seq'],utc=now(),payload_hash=r['payload_hash'],reserved=HOLD))
                pending[pool.submit(send,secret,r)]=r['payload_hash']
                sent+=1
            if not pending:
                if reason=='complete':reason='budget'
                break
            done,_=wait(pending,return_when=FIRST_COMPLETED)
            for f in done:
                pending.pop(f)
                a=f.result()
                if a.get('error') or a.get('response_hash') in seen:reason='review'
                seen.add(a.get('response_hash'))
                spent+=a['micro_cny']
                append(folder/'answers.jsonl',a)
                count+=1
                assert spent+len(pending)*HOLD<=limit
                if count==1 or count==768 or count%50==0 or a.get('error'):
                    print('Archived',count,'of',len(qs),'spent or reserved for completed',spent/1e6,
                          'in flight',len(pending),'status',a.get('error','ok'),flush=True)
    append(folder/'end.json',dict(utc=now(),sent=sent,recorded=count,stop=reason,micro_cny=spent))
    print('Finished',count,reason,spent/1e6,flush=True)

def main():
    if not __debug__:raise SystemExit('Run normally')
    rows=validate()
    if sys.argv[1:]!=['collect']:
        print(len(rows),'validated. No network requests.')
        return
    if RAW.exists():raise SystemExit('Existing run. Do not resend.')
    if not eligible(now()):raise SystemExit('Outside authorized off-peak window')
    os.umask(0o077)
    secret=os.environ.get('DEEPSEEK_API_KEY','')
    if not secret and sys.stdin.isatty():secret=getpass.getpass('DeepSeek credential (input hidden): ')
    if not re.fullmatch(r'[A-Za-z0-9_-]{15,160}',secret):raise SystemExit('No credential')
    try:
        with connect(secret) as resp:
            if MODEL not in [m['id'] for m in json.load(resp)['data']]:raise SystemExit('Unknown alias')
    except Exception as e:
        raise SystemExit('Model check failed HTTP '+str(getattr(e,'code','-'))) from None
    print('Model verified. Starting.',flush=True)
    run(rows,RAW,secret)

if __name__=='__main__':main()
