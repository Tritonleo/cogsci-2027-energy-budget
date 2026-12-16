"""One run only, provider-usage ledger, no sampled text other than final responses."""
import sys
import json
import os
import getpass
import re
import importlib.util
import hashlib
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from design import BASE, bank, schedule

RAW=BASE/'raw'
LIMIT=5_000_000
CAP=40_960
HOLD=2048*2 + CAP*8
N=12
QHASH='2db1035bf246d1b9fa82f340645b35cdf7f23892ad5da4ea655b0d51c6f3c956'
SHASH='9e7b629a8381be1d48e6800dc239075733977b9b4ca2527d0dedd229dbe9865c'
spec=importlib.util.spec_from_file_location('transport',BASE.parent/'dsf-human-01'/'collect.py')
tr=importlib.util.module_from_spec(spec)
spec.loader.exec_module(tr)
assert tr.MODEL=='deepseek-flash' and tr.API=='https://api.deepseek.com'
tr.MAXIMUM=CAP
tr.HOLD=HOLD


def data(arm,q):
    body=dict(model=tr.MODEL,thinking={'type':'enabled'},reasoning_effort=arm,top_p=1,
              stream=True,stream_options={'include_usage':True},max_tokens=CAP,
              messages=[dict(role='system',content=q['system']),dict(role='user',content=q['prompt'])])
    msg=tr.encode(body)
    assert msg.isascii() and len(msg)<1350
    return msg


def plan():
    for file,control,expect in [('questions',QHASH,bank()),('schedule',SHASH,schedule())]:
        buf=(BASE/(file+'.jsonl')).read_bytes()
        assert tr.digest(buf)==control and list(map(json.loads,buf.splitlines()))==expect
    qs={r['id']:r for r in bank()}
    assert len(qs)==16 and len(schedule())==32
    for i,r in enumerate(schedule(),1):
        b=data(r['arm'],qs[r['id']])
        yield dict(seq=i,**r,payload_sha256=tr.digest(b)),b


def collect(requests,secret,folder,send=tr.call):
    folder.mkdir(exist_ok=False)
    tr.append(folder/'start.json',dict(start_utc=tr.now(),api=tr.API,model=tr.MODEL,
              version_per_price_page='DeepSeek-V4.1-Flash-1214',limit_micro_cny=LIMIT,
              hold_micro_cny=HOLD,max_tokens=CAP,workers=N,questions_sha256=QHASH,schedule_sha256=SHASH))
    pending={}
    cost=0
    index=0
    why='complete'
    with ThreadPoolExecutor(max_workers=N) as pool:
        while pending or index<len(requests):
            while (why=='complete' and index<len(requests) and len(pending)<N and
                   cost+(len(pending)+1)*HOLD<=LIMIT):
                info,body=requests[index]
                tr.append(folder/'reservations.jsonl',dict(utc=tr.now(),**info,hold_micro_cny=HOLD))
                pending[pool.submit(send,secret,body)]=info
                index+=1
            if not pending:
                if why=='complete': why='budget'
                break
            finished,_=wait(pending,return_when=FIRST_COMPLETED)
            for f in finished:
                ans=f.result()
                meta=pending.pop(f)
                if ans.get('error') or not 0<=ans.get('peak_micro_cny',LIMIT+1)<=HOLD:
                    why='stop_after_uncertain_charge'
                    ans['reserved_micro_cny']=HOLD
                    cost+=HOLD
                else:
                    cost+=ans['peak_micro_cny']
                tr.append(folder/'answers.jsonl',dict(**meta,**ans))
                assert cost+len(pending)*HOLD<=LIMIT
                print('Recorded',index-len(pending),'of 32. Settled or reserved',cost/1e6,
                      'CNY. In flight',len(pending),flush=True)
    tr.append(folder/'end.json',dict(end_utc=tr.now(),sent=index,stop=why,upper_micro_cny=cost))
    print('Done',why,index,round(cost/1e6,6),flush=True)


def main():
    if not __debug__: raise SystemExit('Assertions required.')
    requests=list(plan())
    print('Checked 32 requests. Max tokens',CAP,'budget CNY',LIMIT/1e6,flush=True)
    if sys.argv[1:]!=['collect']: return
    if RAW.exists(): raise SystemExit('Existing run. No retries.')
    token=os.environ.get('DEEPSEEK_API_KEY','')
    if not token and sys.stdin.isatty():
        token=getpass.getpass('DeepSeek credential (masked): ')
    if not re.fullmatch(r'[A-Za-z0-9_-]{15,160}',token): raise SystemExit('No valid credential supplied')
    try:
        with tr.connect(token) as src:
            if tr.MODEL not in [m['id'] for m in json.load(src)['data']]:
                raise SystemExit('Model unavailable.')
    except Exception as err:
        raise SystemExit(f'Model access check failed. HTTP {getattr(err,"code","-")}') from None
    print('Model available. Starting.',flush=True)
    collect(requests,token,RAW)


if __name__=='__main__':
    main()
