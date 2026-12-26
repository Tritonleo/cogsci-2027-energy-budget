"""Single authorized exploratory batch. No retries, no resume. Offline by default."""
import getpass, json, os, re, resource, sys, warnings, time
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import plan as p
sys.path.insert(0, str(p.HERE.parent/'klimit'))
from limit import pilot, recover
from run import require, now, log, read, sha

WORK = p.ROOT / 'work' / p.BASE
def verify():
    require(__debug__ and p.BASE=='rp05-k-menu-24-01')
    for name in ['freeze.sha256','execution.sha256']:
        for line in (p.HERE/name).read_text().splitlines():
            h, path = line.split('  ',1)
            require(sha((p.ROOT/path).read_bytes())==h)
    for k,v in p.build().items():
        require((p.OUT/'data'/k).read_bytes()==v)
    jobs=read(p.OUT/'data/schedule.jsonl')
    messages=p.messages()
    bodies=[p.encode(p.body(messages[j['id']])) for j in jobs]
    require(len(jobs)==24 and sum(j['hold_micro'] for j in jobs)==12_779_520<=p.LIMIT==13_000_000)
    require(pilot.BASE['DS']=='https://api.deepseek.com' and pilot.MODEL['DS']=='deepseek-flash')
    pilot.MAX_OUT=p.MAX
    for j,b in zip(jobs,bodies):
        require(sha(b)==j['body_sha256'] and j['hold_micro']==p.HOLD and len(b)<p.IN)
    return jobs,bodies

def check(dst,j):
    return recover(dst,dict(hold=j['hold_micro'],cap=p.MAX))

def collect(folder,batch,send,delay=1.5,parse=check):
    jobs,bodies=batch
    folder.mkdir(mode=0o700,exist_ok=False)
    ledger=folder/'ledger.jsonl'
    log(ledger,dict(event='start',utc=now(),run=p.BASE,cap=p.LIMIT))
    spend=peak=issued=0
    pending={}
    seen=set()
    failed=False
    def drain(timeout=None):
        nonlocal spend,failed
        if not pending:return
        for future in wait(list(pending),timeout=timeout,return_when=FIRST_COMPLETED).done:
            j,dst=pending.pop(future)
            try:
                r=future.result()
                a=parse(dst,j)
                require(all(a[k]==v for k,v in r.items()) and a['receipt'] not in seen)
                require(0<a['micro_cny']<=j['hold_micro'])
            except Exception as exc:
                failed=True
                log(ledger,dict(event='unknown',utc=now(),index=j['index'],error=type(exc).__name__,http=getattr(exc,'code',None)))
                print('Unsettled. Halt new starts.',j['index'],type(exc).__name__,getattr(exc,'code',None),flush=True)
                continue
            log(ledger,dict(event='settle',utc=now(),index=j['index'],**a))
            seen.add(a['receipt'])
            spend+=a['micro_cny']-j['hold_micro']
            print('Settled',len(seen),'of 24. Upper incl. holds',spend/1e6,flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for start in range(0,24,4):
            for i in range(start,start+4):
                if i>start:time.sleep(delay)
                drain(0)
                if failed:break
                j,b=jobs[i],bodies[i]
                require(j['index']==i+1==issued+1 and sha(b)==j['body_sha256'])
                require(spend+j['hold_micro']<=p.LIMIT)
                log(ledger,dict(event='reserve',utc=now(),**j))
                spend+=j['hold_micro']
                peak=max(peak,spend)
                issued+=1
                dst=folder/('%02d.sse.gz'%issued)
                pending[pool.submit(send,b,dst)]=(j,dst)
            while pending:drain()
            if failed:break
    summary=dict(event='end',utc=now(),issued=issued,settled=len(seen),upper=spend,peak=peak,
                 stop='unknown' if failed else 'complete')
    log(ledger,summary)
    return summary

def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    batch=verify()
    if sys.argv[1:]!=['collect',p.BASE,'--approved-cny','13']:
        print('Offline verified 24 positions and budget. No calls.')
        return
    require(not WORK.exists() and not WORK.is_symlink() and not WORK.parent.is_symlink())
    require(os.isatty(0) and os.isatty(2))
    warnings.simplefilter('error',getpass.GetPassWarning)
    key=getpass.getpass('Official DeepSeek only (hidden): ').strip()
    require(re.fullmatch(r'sk-(?!ms-)[a-zA-Z0-9._-]{20,260}',key))
    with pilot.connect('DS',key) as response:
        require(response.status==200 and pilot.MODEL['DS'] in {m['id'] for m in json.load(response)['data']})
    print('Verified official model, starting single batch.',flush=True)
    print(collect(WORK,batch,lambda b,d:pilot.fetch('DS',b,{'DS':key},d)),flush=True)

if __name__=='__main__':
    try:main()
    except Exception as exc:
        print('Stopped',type(exc).__name__,getattr(exc,'code',None),flush=True)
        sys.exit(1)
