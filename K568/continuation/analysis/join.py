"""Read-only import of the second private batch. Does not send requests."""
from pathlib import Path
from datetime import datetime
from collections import Counter
import gzip,os,sys,json,re
C=Path(__file__).resolve().parents[1];TOP=C.parent
sys.path[:0]=[str(TOP/'protocol'),str(TOP/'analysis')]
from batch import check,rows,jrows,verify,sha
from collect import parse,HOLD,open_window
from score import save
OLD=TOP/'private/rp05-k568-01';NEW=TOP/'private/rp05-k568-02'
REPEAT=(324,328,329,330);ORDER=[*REPEAT,*range(331,569)]
def audit():
    plan=verify()
    check(sha((OLD/'ledger.jsonl').read_bytes())=='7a71c0788f557dd7b70bca09e4513dfa5afe0733c4f26fbe16c87a5433394cfc')
    old=jrows(OLD/'ledger.jsonl')
    es=jrows(NEW/'ledger.jsonl');end=es[-1]
    check(es[0]['event']=='start'and end['event']=='end'and es[0]['protocol']==sha((C/'protocol/lock.sha256').read_bytes()))
    receipts={x['receipt']for x in old if x['event']=='settle'}
    for n in REPEAT[:3]:
        b=gzip.decompress((OLD/f'{n:04}.sse.gz').read_bytes())
        receipts.update({sha(json.loads(v[5:])['id'].encode()) for v in b.splitlines()if v.startswith(b'data:')and b'"id"'in v})
    check(len(receipts)==329)
    total=peak=old[-1]['upper'];amt=old[-1]['estimate_e8']
    issued={};out={};un={};pending=set();last=None
    for e in es[1:-1]:
        n=e['index'];t=e['time'];j,body,q=plan[n-1]
        if e['event']=='reserve':
            check(n==ORDER[len(issued)] and e['ordinal']==len(issued)+1 and e['attempt']==1+(n in REPEAT))
            check(e['hold']==HOLD and all(e[k]==v for k,v in j.items()) and open_window(t))
            if last:check((datetime.fromisoformat(t)-datetime.fromisoformat(last)).total_seconds()>=3.19)
            if n in (328,377):check(not pending)
            last=t;issued[n]=e;pending.add(n);total+=HOLD;peak=max(total,peak)
            check(len(pending)<=4 and total<=50000000)
        elif e['event']=='settle':
            check(n in pending and e['receipt']not in receipts)
            buf=(NEW/f'{n:04}.sse.gz').read_bytes()
            check(sha(buf)==e['raw_sha'])
            a=parse(gzip.decompress(buf));check(all(e[k]==v for k,v in a.items()))
            check(e['estimate_e8']==100*(e['input']+4*e['output'])-98*e['cached'])
            check(e['upper']==e['input']+4*e['output'])
            receipts.add(e['receipt']);pending.remove(n);out[n]=e
            amt+=e['estimate_e8'];total+=e['upper']-HOLD
        else:
            check(e['event']=='unsettled' and n in pending);un[n]=e
    check(set(un)==pending and len(issued)==end['issued'] and len(out)==end['settled'])
    check(amt==end['estimate_e8']and peak==end['peak']and total==end['upper'])
    return issued,out,un,end
def archive():
    issued,out,un,end=audit()
    root=C/'data';root.mkdir(exist_ok=False)
    old=rows(TOP/'results/questions_answers.csv');charges=rows(TOP/'results/costs.csv')
    attempts=[dict(**c,batch=1,attempt=1,answer=r['answer'],response=r['response'],finish=r['finish'],body_sha=r['body_sha']) for c,r in zip(charges,old) if c['start_BJT']]
    check(len(attempts)==330)
    full=[dict(q) for q in old];initial=[dict(q) for q in old]
    for n,e in issued.items():
        q=full[n-1];r=out.get(n,{});u=un.get(n,{})
        check(q['state']==('unsettled' if n in REPEAT else 'unissued'))
        a=r.get('answer','');check(len(a)<256 and not re.search(r'sk-|@|https?://|[0-9]{10,}',a))
        status='unsettled' if u else r['issue']or 'valid'
        z=a.strip() if status=='valid'else ''
        q.update(state=status,answer=a,finish=r.get('finish',''),response=(''if not z or q['kind']=='fact' else 'X'if q['Xlabel']==z else 'Y'),fact_correct=int(z==q['key'])if q['kind']=='fact'else '')
        if n not in REPEAT:initial[n-1]=dict(q)
        attempts.append(dict(index=n,id=e['id'],rep=e['rep'],state=status,start_BJT=e['time'],end_BJT=(r or u)['time'],error=u.get('error',''),http=u.get('http',''),prompt=r.get('input',''),cached=r.get('cached',''),completion=r.get('output',''),reasoning=r.get('thinking',''),estimate_cny=f"{r['estimate_e8']/1e8:.8f}" if r else '',upper_cny=f"{(r['upper']if r else HOLD)/1e6:.6f}",batch=2,attempt=e['attempt'],answer=a,response=q['response'],finish=q['finish'],body_sha=e['body_sha']))
    save(root,'attempts',attempts)
    for name,rr in [('replacement',full),('first_attempt',initial)]:
        folder=root/name;folder.mkdir()
        save(folder,'questions_answers',rr)
        save(folder,'answers',[{k:v for k,v in t.items() if k not in ('system','prompt')}for t in rr])
    summary=dict(run='rp05-k568-02',stop=end['stop'],old_issued=330,extra_issued=len(issued),extra_valid=sum(not x['issue'] for x in out.values()),total_attempts=len(attempts),est_e8=end['estimate_e8'],upper_micro=end['upper'],peak_micro=end['peak'],start=issued[324]['time'],end=end['time'],states=Counter(q['state'] for q in full),first_attempt_states=Counter(q['state']for q in initial),ledger_hash=sha((NEW/'ledger.jsonl').read_bytes()))
    (root/'audit.json').write_text(json.dumps(summary,indent=2)+'\n')
    files=sorted(NEW.glob('*.sse.gz'))+[NEW/'ledger.jsonl']
    with (NEW/'manifest.sha256').open('x')as fd:
        for f in files:fd.write(sha(f.read_bytes())+'  '+f.name+'\n')
    for f in files+[NEW/'manifest.sha256']:f.chmod(0o400)
    NEW.chmod(0o500)
    (root/'seal.txt').write_text('Private manifest SHA256, each batch includes its ledger\n'+''.join(f'{p.name} {sha((p/"manifest.sha256").read_bytes())}\n' for p in [OLD,NEW]))
    print(summary)
if __name__=='__main__':archive()
