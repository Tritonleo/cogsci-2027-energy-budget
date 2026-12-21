"""Private one-run collector for DeepSeek's public API response fields."""
from design import BASE, CAP, HOLD, MODEL, LIMIT, IDLE_DATE, sha, render, load, payload, encode
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timezone, timedelta
from pathlib import Path
import getpass, time, sys, re, os, json, urllib.request

RAW=BASE/'raw'
API='https://api.deepseek.com'
HASH='cdae5b45c26b2be6e497ce29e67ea69b4bf49d85585fee2522ef327e80994369'
WORKERS=32

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def connect(secret, body=None):
    url=API+('/models' if body is None else '/chat/completions')
    headers={'Authorization':'Bearer '+secret,'Content-Type':'application/json',
             'Accept':'application/json' if body is None else 'text/event-stream'}
    req=urllib.request.Request(url, data=body, headers=headers)
    return urllib.request.build_opener(NoRedirect).open(req,timeout=360)

def now():
    return datetime.now(timezone.utc).isoformat()

def settle(rec):
    # Official DeepSeek pricing: Beijing Mon-Fri 09:00-12:00 and 14:00-18:00 are peak;
    # all other hours, weekends and Chinese public holidays are idle. 2026-12-20 is Sunday.
    def inside(t):
        dt=datetime.fromisoformat(t).astimezone(timezone(timedelta(hours=8)))
        if dt.date().isoformat()!=IDLE_DATE:return False
        if dt.weekday()>=5:return True
        m=dt.hour*60+dt.minute
        return not (9*60<=m<12*60 or 14*60<=m<18*60)
    peak=2*rec['prompt_tokens']+8*rec['completion_tokens']
    rec['peak_micro_cny']=peak
    rec['micro_cny']=peak//2 if all(inside(rec[k]) for k in ('start_utc','end_utc')) else peak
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
    assert rec['reasoning_content'].strip() and rec['reasoning_tokens']>0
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
        settle(rec)
    except Exception as e:
        rec.update(error=type(e).__name__,http=getattr(e,'code',rec.get('http')),end_utc=now(),micro_cny=HOLD)
    rec['elapsed_ms']=round((time.monotonic()-start)*1000)
    if secret.encode() in encode(rec) or re.search(rb'sk-[a-zA-Z0-9_-]{12,}',encode(rec)):
        return dict(seq=r['seq'],micro_cny=HOLD,error='redacted')
    return rec

def run(qs,folder,secret,send=request,limit=LIMIT,workers=WORKERS):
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
                if sent==96 and pending:break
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
                if count==1 or count==96 or count%100==0 or a.get('error'):
                    print('Archived',count,'of',len(qs),'spent or reserved for completed',spent/1e6,
                          'in flight',len(pending),'status',a.get('error','ok'),flush=True)
    append(folder/'end.json',dict(utc=now(),sent=sent,recorded=count,stop=reason,micro_cny=spent))
    print('Finished',count,reason,spent/1e6,flush=True)

def main():
    if not __debug__:raise SystemExit('Run normally')
    file=BASE/'plan.jsonl'
    assert file.read_bytes()==render() and sha(render())==HASH
    if sys.argv[1:]!=['collect']:return
    if RAW.exists():raise SystemExit('Existing run. Do not resend.')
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
    run(load(file),RAW,secret)

if __name__=='__main__':main()
