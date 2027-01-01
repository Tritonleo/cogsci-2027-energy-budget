"""One local batch, fixed schedule and stopping protections. Does not resume."""
from batch import *
from auth import connect,authenticate
import time,os,sys,gzip,threading,subprocess
from datetime import datetime,timezone,timedelta
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
TZ=timezone(timedelta(hours=8))
RUN='rp05-k568-01'
R=ROOT/'private'/RUN
HOLD=4096+4*65536
CAP=50000000
def now():return datetime.now(TZ).isoformat(timespec='milliseconds')
def open_window(t):return '2026-12-29T18:00'<=t<'2026-12-30T08:30'
def write(f,b,mode='xb'):
    with f.open(mode) as fd:
        fd.write(b);fd.flush();os.fsync(fd.fileno())
def log(v):write(R/'ledger.jsonl',enc(dict(time=now(),**v))+b'\n','ab')
def parse(raw):
    seen=set();models=set();answers=[];fin=[];usage=[];done=False
    for line in raw.splitlines():
        line=line.strip()
        if not line or line.startswith(b':'):continue
        check(not done and line.startswith(b'data:'),'stream')
        val=line[5:].strip()
        if val==b'[DONE]':done=True;continue
        z=json.loads(val);check(not z.get('error'),'error')
        if z.get('id'):seen.add(sha(z['id'].encode()))
        if z.get('model'):models.add(z['model'])
        if z.get('usage'):usage.append(z['usage'])
        for c in z.get('choices',[]):
            check(c.get('index')==0 and not c.get('error'),'choices')
            d=c.get('delta')or {}
            check(not any(d.get(k)for k in ('tool_calls','function_call','annotations','citations')),'tool')
            answers.append(d.get('content') or '')
            if c.get('finish_reason'):fin.append(c['finish_reason'])
    check(models=={'deepseek-flash'},'model')
    check(len(seen)==1 and len(usage)==1,'missing_usage_or_id')
    u=usage[0];i=u['prompt_tokens'];o=u['completion_tokens'];c=u['prompt_cache_hit_tokens'];t=u['completion_tokens_details']['reasoning_tokens']
    check(all(type(x)==int for x in (i,o,c,t)) and 0<i<=4096 and 0<o<=65536 and 0<=c<=i and 0<=t<=o and u['total_tokens']==i+o,'usage')
    check(not any((u.get('server_tool_use')or {}).values()),'tool')
    answer=''.join(answers)
    why='' if done and fin==['stop'] and answer.strip() in ('甲','乙') else ('length' if 'length' in fin else 'stream' if not done else 'invalid')
    return dict(input=i,output=o,cached=c,thinking=t,upper=i+4*o,estimate_e8=100*(i+4*o)-98*c,receipt=seen.pop(),finish=fin[0] if len(fin)==1 else 'unknown',answer=answer,issue=why)
def send(key,body,i,halt):
    raw=bytearray();dst=R/f'{i:04}.sse.gz';started=time.monotonic()
    try:
        try:
            with connect(key,body) as f:
                check(f.status==200,'http')
                for line in f:
                    raw.extend(line)
                    if line.strip() in (b'data: [DONE]',b'data:[DONE]'):break
                    if time.monotonic()-started>1500 or len(raw)>120000000:raise TimeoutError()
        finally:
            if raw:
                check(key.encode() not in raw and not re.search(rb'sk-[a-zA-Z0-9._-]{16,}',raw),'privacy')
                write(dst,gzip.compress(raw,compresslevel=4,mtime=0))
        a=parse(raw)
        check(gzip.decompress(dst.read_bytes())==raw,'archive')
        if a['issue']:halt.set()
        return dict(**a,raw_sha=sha(dst.read_bytes()))
    except BaseException:
        halt.set()
        raise
def launch(jobs,key):
    os.umask(0o077)
    (ROOT/'private').mkdir(mode=0o700,exist_ok=True)
    R.mkdir(mode=0o700,exist_ok=False)
    log(dict(event='start',run=RUN,cap=CAP,hold=HOLD,protocol=sha((P/'freeze.sha256').read_bytes())))
    total=estimate=settled=issued=peak=0;stop='';seen=set();last=-1000;pending={};halt=threading.Event()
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
        if settled==1 or settled%10==0 or r['issue'] or settled in [84,168,376,568]:
            print(now(),issued,settled,'estimated',estimate/1e8,'upper+reserved',total/1e6,r['issue'],flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for j,body,q in jobs:
            while True:
                for f in list(pending):
                    if f.done():settle(f)
                if halt.is_set():break
                delay=max(0,last+3.2-time.monotonic())
                fence=issued in (1,84,168,376) and pending
                if pending and (fence or len(pending)>=4 or delay or total+HOLD>CAP):
                    wait(pending,timeout=delay if delay>0 else None,return_when=FIRST_COMPLETED)
                    continue
                if delay:time.sleep(delay)
                if total+HOLD>CAP:problem('budget')
                if not open_window(now()):problem('offpeak_end')
                if not(j['index']==issued+1 and sha(body)==j['body_sha']):problem('schedule')
                if halt.is_set():break
                log(dict(event='reserve',**j,hold=HOLD))
                total+=HOLD;peak=max(peak,total);issued+=1
                pending[pool.submit(send,key,body,issued,halt)]=issued
                last=time.monotonic()
                if issued==1:print('First planned item dispatched',now(),flush=True)
                break
            if halt.is_set():break
        while pending:
            for f in wait(pending,return_when=FIRST_COMPLETED)[0]:settle(f)
    end=dict(event='end',issued=issued,settled=settled,estimate_e8=estimate,upper=total,peak=peak,stop=stop or ('complete' if issued==568 else 'halt'))
    log(end);print(end,flush=True)
def main():
    jobs=verify()
    if sys.argv[1:]!=['collect',RUN,'50']:print('verified only',len(jobs));return
    check(not R.exists() and open_window(now()) and __debug__,'run lock')
    def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT).decode().strip()
    check(git('rev-parse','HEAD')==git('rev-parse','rp05-k568-local-freeze-v1^{commit}') and not git('status','--porcelain','--','protocol'),'version')
    key=authenticate()
    check(verify()==jobs and open_window(now()),'freeze')
    launch(jobs,key)
if __name__=='__main__':main()
