"""04B budget amendment. Resume only the unsubmitted suffix, without changing any request."""
from collect import (BASE,RAW,API,MODEL,WORKERS,HOLD,CAP,HASH,request,connect,render,
                     sha,load,now,append,idle,ThreadPoolExecutor,FIRST_COMPLETED,wait)
import os,sys,time,json,re,getpass
from pathlib import Path
TOTAL=25_000_000

def prefix(folder,qs):
    start=load(folder/'start.json')[0]
    assert start['plan']==HASH and start['limit']==8_000_000 and start['hold']==HOLD
    first=load(folder/'end.json')[0]
    if first['stop']!='budget':raise RuntimeError('Expected stop at original budget')
    if (folder/'resume.json').exists() or (folder/'end_8.json').exists():raise RuntimeError('Already resumed')
    paid=first['micro_cny']
    h=load(folder/'holds.jsonl');a=load(folder/'answers.jsonl')
    n=len(h)
    assert 0<n<len(qs) and len(a)==n==first['sent']==first['recorded']
    assert sum(r['micro_cny'] for r in a)==paid<=8_000_000 and paid+HOLD>8_000_000
    assert [r['seq'] for r in h]==list(range(1,n+1)) and sorted(r['seq'] for r in a)==list(range(1,n+1))
    assert all(not r.get('error') and r['done'] for r in a)
    assert all(r['payload_hash']==qs[r['seq']-1]['payload_hash'] for r in a+h)
    ids={r['response_hash'] for r in a}
    assert len(ids)==n
    return n,paid,ids

def suffix(folder,qs,secret,send=request,limit=TOTAL,workers=WORKERS):
    n,spent,seen=prefix(folder,qs)
    os.rename(folder/'end.json',folder/'end_8.json')
    append(folder/'resume.json',dict(utc=now(),plan=HASH,previous_sent=n,
           previous_micro_cny=spent,limit_including_prefix=limit,hold=HOLD,
           workers=workers,cap=CAP,model=MODEL,host=API))
    print('Continuing after',n,'paid',spent/1e6,'total ceiling',limit/1e6,flush=True)
    count=sent=n
    pending={}
    reason='complete'
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while pending or sent<len(qs):
            while reason=='complete' and sent<len(qs) and len(pending)<workers and spent+(len(pending)+1)*HOLD<=limit:
                if sent==1296 and pending:break
                if send is request and not idle(now(),10):
                    if pending:break
                    time.sleep(30);continue
                q=qs[sent]
                assert q['seq']==sent+1
                if q['payload_hash'] in pending.values():break
                append(folder/'holds.jsonl',dict(seq=q['seq'],utc=now(),payload_hash=q['payload_hash'],reserved=HOLD))
                pending[pool.submit(send,secret,q)]=q['payload_hash']
                sent+=1
            if not pending:
                if reason=='complete':reason='budget'
                break
            dones,_=wait(pending,return_when=FIRST_COMPLETED)
            for f in dones:
                pending.pop(f)
                a=f.result()
                if a.get('error') or a.get('response_hash') in seen:reason='review'
                seen.add(a.get('response_hash'))
                spent+=a['micro_cny']
                append(folder/'answers.jsonl',a)
                count+=1
                assert spent+len(pending)*HOLD<=limit
                if count==1296 or count%50==0 or a.get('error'):
                    print('Archived',count,'total',spent/1e6,'in flight',len(pending),'status',a.get('error','ok'),flush=True)
    append(folder/'end.json',dict(utc=now(),sent=sent,recorded=count,stop=reason,micro_cny=spent))
    print('Finished',count,reason,spent/1e6,flush=True)

def main():
    if not __debug__:raise SystemExit('Run normally')
    assert sha(render())==HASH and (BASE/'plan.jsonl').read_bytes()==render()
    if sys.argv[1:]!=['continue04b']:return
    os.umask(0o077)
    qs=load(BASE/'plan.jsonl')
    n,spent,_=prefix(RAW,qs)
    assert idle(now(),10)
    secret=os.environ.get('DEEPSEEK_API_KEY','')
    if not secret and sys.stdin.isatty():secret=getpass.getpass('DeepSeek credential (input hidden): ')
    if not re.fullmatch(r'[A-Za-z0-9_-]{15,160}',secret):raise SystemExit('No credential')
    try:
        with connect(secret) as resp:
            if MODEL not in [m['id'] for m in json.load(resp)['data']]:raise SystemExit('Unknown alias')
    except Exception as e:
        raise SystemExit('Model check failed HTTP '+str(getattr(e,'code','-'))) from None
    suffix(RAW,qs,secret)
if __name__=='__main__':main()
