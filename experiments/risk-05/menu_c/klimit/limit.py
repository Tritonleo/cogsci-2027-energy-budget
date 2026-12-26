"""Fixed 18 matched requests x two limits. No retries or resumption."""
import sys,os,json,gzip,resource,getpass,time,warnings,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'kpilot'))
import run as pilot
from run import require,sha,read,log,encode,now
ROOT=pilot.ROOT
RUN='rp05-k-v5-limit-01'
WORK=ROOT/'work'/RUN
OLD=6567934
CAP=20000000
LIMITS={'S':16384,'L':65536}
GROUPS=[['PC02','WE10','PC01','PA12','WF00','PD11'],
        ['PB11','PE02','PC11','WF10','PD01','PA02'],
        ['RPC01','PC12','WE00','PE12','PB01','RPC11']]

def make():
    pilot.MAX_OUT=16384
    _,qs=pilot.verify()
    msg={q['id']:q for q in qs}
    jobs=[]; payloads=[]
    for g,group in enumerate(GROUPS,1):
        for n,k in enumerate(group):
            q=msg[k]
            orig=pilot.body('DS',q)
            for arm in ('SL' if (n+g)%2 else 'LS'):
                cap=LIMITS[arm]
                raw=encode(dict(json.loads(orig),max_tokens=cap))
                require(len(raw)<4096 and raw.replace(b'"max_tokens":65536',b'"max_tokens":16384')==orig)
                jobs.append(dict(num=len(jobs)+1,group=g,id=k,arm=arm,cap=cap,
                                 body_sha=sha(raw),hold=2*4096+8*cap))
                payloads.append(raw)
    require(len(jobs)==36 and len(set(payloads))==32)
    require(sum(r['hold'] for r in jobs)==12091392 and sum(r['hold'] for r in jobs)+OLD<=CAP)
    require({r['id'] for r in jobs if r['id'].startswith('P')}=={k for k in msg if k.startswith('P')})
    return jobs,payloads

def verify():
    require(__debug__)
    for row in (HERE/'freeze.sha256').read_text().splitlines():
        h,fn=row.split('  ',1)
        require(sha((ROOT/fn).read_bytes())==h)
    jobs,payloads=make()
    require(jobs==read(HERE/'schedule.jsonl'))
    f=ROOT/'reports/risk-05-k-v5-pilot/data/closure.json'
    close=json.loads(f.read_bytes())
    require(close['upper_micro']==OLD and close['unsettled']==0 and close['archived']==64)
    return jobs,payloads

def usage(raw):
    stats=[z['usage'] for line in raw.splitlines() if line.strip().startswith(b'data:')
           and b'"usage"' in line and not line.strip().endswith(b'[DONE]')
           for z in [json.loads(line.strip()[5:])] if z.get('usage')]
    require(len(stats)==1)
    u=stats[0]
    c=u['prompt_cache_hit_tokens']
    t=u['completion_tokens_details']['reasoning_tokens']
    require(0<=c<=u['prompt_tokens'] and 0<=t<=u['completion_tokens'])
    return c,t

def recover(dst,job):
    buf=dst.read_bytes()
    raw=gzip.decompress(buf)
    r=pilot.parse('DS',raw)
    require(r['output']<=job['cap'] and 0<r['micro_cny']<=job['hold'])
    cached,thinking=usage(raw)
    return dict(**r,cached=cached,thinking=thinking,raw_sha=sha(buf))

def collect(folder,plan,fn,delay=1.5):
    jobs,payloads=plan
    pilot.MAX_OUT=65536
    folder.mkdir(mode=0o700,exist_ok=False)
    ledger=folder/'ledger.jsonl'
    log(ledger,dict(event='start',utc=now(),run=RUN,old=OLD,cap=CAP))
    failed=False;pending={};ids=set();cost=peak=issued=0
    def drain(timeout=None):
        nonlocal failed,cost
        if not pending:
            return
        for f in wait(list(pending),timeout=timeout,return_when=FIRST_COMPLETED).done:
            j,dst=pending.pop(f)
            try:
                result=f.result()
                a=recover(dst,j)
                require(all(a[k]==v for k,v in result.items()) and a['receipt'] not in ids)
            except Exception as exc:
                failed=True
                log(ledger,dict(event='unknown',utc=now(),num=j['num'],error=type(exc).__name__,http=getattr(exc,'code',None)))
                print('Unknown, no new requests',j['num'],type(exc).__name__,getattr(exc,'code',None),flush=True)
                continue
            log(ledger,dict(event='settle',utc=now(),num=j['num'],**a))
            ids.add(a['receipt'])
            cost+=a['micro_cny']-j['hold']
            print('Settled',len(ids),'of 36. Hold included',cost/1e6,flush=True)
    with ThreadPoolExecutor(max_workers=12) as pool:
        for g in range(1,4):
            for j,body in zip(jobs,payloads):
                if j['group']!=g:continue
                if issued:time.sleep(delay)
                drain(0)
                if failed:break
                require(j['num']==issued+1 and sha(body)==j['body_sha'] and OLD+cost+j['hold']<=CAP)
                log(ledger,dict(event='reserve',utc=now(),**j))
                cost+=j['hold']; peak=max(cost,peak);issued+=1
                dst=folder/('%02d.sse.gz'%issued)
                pending[pool.submit(fn,body,dst)]=(j,dst)
            while pending:drain()
            if failed:break
            print('Group',g,'settled',cost/1e6,flush=True)
    end=dict(event='end',utc=now(),issued=issued,archived=len(ids),upper=cost,peak=peak,
             stop='unknown' if failed else 'complete')
    log(ledger,end)
    return end

def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    plan=verify()
    if sys.argv[1:]!=['collect','--approved-total-cny','20']:
        print('Offline verified 36 bodies, total ceiling including previous run', (OLD+sum(r['hold'] for r in plan[0]))/1e6)
        return
    require(not WORK.exists() and not WORK.is_symlink() and not WORK.parent.is_symlink())
    require(os.isatty(0) and os.isatty(2))
    warnings.simplefilter('error',getpass.GetPassWarning)
    key=getpass.getpass('Temporary DeepSeek credential (hidden): ').strip()
    require(re.fullmatch(r'sk-(?!ms-)[a-zA-Z0-9._-]{20,260}',key))
    with pilot.connect('DS',key) as f:
        require(f.status==200 and pilot.MODEL['DS'] in {m['id'] for m in json.load(f)['data']})
    print('Official model verified, starting one run',flush=True)
    print(collect(WORK,plan,lambda b,d:pilot.fetch('DS',b,{'DS':key},d)),flush=True)

if __name__=='__main__':
    try:main()
    except Exception as exc:
        print('Stopped',type(exc).__name__,getattr(exc,'code',None),flush=True)
        sys.exit(1)
