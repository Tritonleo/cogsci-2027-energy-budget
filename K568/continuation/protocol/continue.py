"""One follow-up with disjoint attempts. Requires original frozen local archive."""
from pathlib import Path
import sys,subprocess
BASE=Path(__file__).resolve().parents[2]
CP=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/'protocol'))
from batch import *
import collect as orig
from collect import now,open_window,send,log,authenticate,HOLD,CAP,parse
import os,time,threading
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
PRE=orig.R
RUN='rp05-k568-02'
R=ROOT/'private'/RUN
orig.R=R
PRE_UPPER=9597608
PRE_AMT=851759520
ORDER=[324,328,329,330]+list(range(331,569))
def validated():
    for ln in (CP/'lock.sha256').read_text().splitlines():
        s,n=ln.split('  ',1);check(sha((CP/n).read_bytes())==s,n)
    check(sha((P/'freeze.sha256').read_bytes())=='addd8cb5d3a2c93e77dc0ad8e5c6acd99c89e7492dbed12e2e06c223f58281ba')
    check(sha((PRE/'ledger.jsonl').read_bytes())=='7a71c0788f557dd7b70bca09e4513dfa5afe0733c4f26fbe16c87a5433394cfc')
    es=jrows(PRE/'ledger.jsonl')
    old={r['index']:r for r in es if r['event']=='settle'}
    reserved=[r for r in es if r['event']=='reserve']
    check([r['index'] for r in reserved]==list(range(1,331)))
    check(es[-1]['event']=='end' and len(old)==326 and sum(r['upper'] for r in old.values())+4*HOLD==PRE_UPPER)
    check(sum(r['estimate_e8'] for r in old.values())==PRE_AMT)
    plan=verify()
    check(len(ORDER)==242 and ORDER==[i for i in range(1,569)if i not in old])
    check(all(r['body_sha']==plan[r['index']-1][0]['body_sha']for r in reserved))
    ids={r['receipt'] for r in old.values()}
    import gzip
    for n in (324,328,329):
        data=gzip.decompress((PRE/f'{n:04}.sse.gz').read_bytes())
        ir={sha(json.loads(v[5:])['id'].encode()) for v in data.splitlines()if v.startswith(b'data:')and b'"id"'in v}
        check(len(ir)==1 and not ids.intersection(ir));ids.update(ir)
    check(len(ids)==329)
    batch=[plan[i-1]for i in ORDER]
    check([r['body_sha']for r in rows(CP/'dispatch.csv')]==[j['body_sha']for j,b,q in batch])
    check('All systems are operating as expected' in (CP/'official-status.txt').read_text())
    return batch,ids
def launch(jobs,key,receipts):
    os.umask(0o077)
    (ROOT/'private').mkdir(mode=0o700,exist_ok=True)
    R.mkdir(mode=0o700,exist_ok=False)
    log(dict(event='start',run=RUN,cap=CAP,hold=HOLD,protocol=sha((CP/'lock.sha256').read_bytes())))
    total=peak=PRE_UPPER;estimate=PRE_AMT;settled=issued=0;stop='';seen=set(receipts);last=-1000;pending={};halt=threading.Event()
    def problem(reason):
        nonlocal stop
        halt.set();stop=stop or reason
    def settle(f):
        nonlocal total,estimate,settled
        i=pending.pop(f)
        try:
            r=f.result()
            check(r['receipt'] not in seen,'duplicate')
            check(0<=r['estimate_e8']<=100*r['upper']<=100*HOLD,'cost')
        except BaseException as e:
            kind=type(e).__name__
            if type(e)==ValueError and str(e) in ('stream','model','error','missing_usage_or_id','duplicate','usage','privacy','cost','choices','tool','archive'):kind=str(e)
            problem(kind)
            log(dict(event='unsettled',index=i,error=kind,http=getattr(e,'code',None)))
            print('Protected stop',i,kind,getattr(e,'code',None),flush=True)
            return
        if r['issue']:problem(r['issue'])
        log(dict(event='settle',index=i,**r))
        total+=r['upper']-HOLD;estimate+=r['estimate_e8'];settled+=1;seen.add(r['receipt'])
        if settled==1 or settled%10==0 or r['issue'] or settled in [50,242]:
            print(now(),issued,settled,'estimated',estimate/1e8,'upper+reserved',total/1e6,r['issue'],flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for j,body,q in jobs:
            while True:
                for f in list(pending):
                    if f.done():settle(f)
                if halt.is_set():break
                delay=max(0,last+3.2-time.monotonic())
                fence=issued in (1,50) and pending
                if pending and (fence or len(pending)>=4 or delay or total+HOLD>CAP):
                    wait(pending,timeout=delay if delay>0 else None,return_when=FIRST_COMPLETED)
                    continue
                if delay:time.sleep(delay)
                if total+HOLD>CAP:problem('budget')
                if not open_window(now()):problem('offpeak_end')
                if not(j['index']==ORDER[issued] and sha(body)==j['body_sha']):problem('schedule')
                if halt.is_set():break
                log(dict(event='reserve',**j,hold=HOLD,attempt=2 if j['index']<=330 else 1,ordinal=issued+1))
                total+=HOLD;peak=max(peak,total);issued+=1
                pending[pool.submit(send,key,body,j['index'],halt)]=j['index']
                last=time.monotonic()
                if issued==1:print('First planned item dispatched',now(),flush=True)
                break
            if halt.is_set():break
        while pending:
            for f in wait(pending,return_when=FIRST_COMPLETED)[0]:settle(f)
    end=dict(event='end',issued=issued,settled=settled,estimate_e8=estimate,upper=total,peak=peak,stop=stop or ('complete' if issued==242 else 'halt'))
    log(end);print(end,flush=True)
def main():
    jobs,ids=validated()
    if sys.argv[1:]!=['collect',RUN,'50']:print('verified only',len(jobs));return
    def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT).decode().strip()
    check(__debug__ and open_window(now()) and not R.exists(),'one shot')
    check(git('rev-parse','HEAD')==git('rev-parse','rp05-k568-local-amendment-v1^{commit}') and not git('status','--porcelain','--','protocol','continuation/protocol'),'freeze')
    key=authenticate()
    check((jobs,ids)==validated() and open_window(now()))
    launch(jobs,key,ids)
if __name__=='__main__':main()
