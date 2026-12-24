"""Reviewed continuation for this one 800-ticket snapshot. No alternate or empty ledger."""
from protocol import *
from seal import manifest
SNAPSHOT='eae0fade12f9526cc9eab22184ea4915d6550eaea9e163b3bbe78ddd729f030e'
def guard(folder,qs):
    h,a,c=recover(folder,qs)
    assert len(h)==len(a)==800 and c==24991518 and LIMIT==50000000
    assert list(h)==[x['ticket'] for x in qs[:800]] and qs[800]['ticket']=='E1-0801'
    assert sha(manifest(folder).encode())==SNAPSHOT
    assert {t for t,r in a.items() if 'error' in r}=={'E1-0516','E1-0553'}
    for t in ('E1-0516','E1-0553'):
        r=a[t]
        assert r['error']=='RemoteDisconnected' and r['raw_sha']==sha(b'') and r['standard']==HOLD
    ev=read(folder/'events.jsonl')
    assert len(ev)==2 and ev[0]['order']==order(qs) and ev[0]['kind']=='start' and ev[0]['count']==0
    assert ev[-1]['stop']=='review' and ev[-1]['count']==800 and ev[-1]['spent']==c and ev[-1]['kind']=='end'
    assert len({r['receipt'] for r in a.values() if 'receipt' in r})==798
    return a,c
def collect(folder,key,expected,profile):
    qs=verify()
    os.umask(0o077)
    assert expected==800 and profile=='tier1-slow'
    assert folder.is_dir() and not folder.is_symlink() and not folder.stat().st_mode&0o077
    jobs,min_gap=10,.85
    with exclusive(folder):
        a,c=guard(folder,qs)
        events=folder/'events.jsonl'
        available=preflight(key)
        allowed=min(LIMIT,c+available)
        assert c+HOLD<=allowed
        append(events,dict(kind='start',run=RUN,utc=now(),order=order(qs),count=expected,profile='tier1-slow',spent=c))
        receipts={r['receipt'] for r in a.values() if 'receipt' in r}
        assert len(receipts)==sum('receipt' in r for r in a.values())
        n=expected
        peak=c
        reason=''
        active={}
        next_slot=0.
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            while active or n<N:
                room=not reason and n<N and len(active)<jobs and c+HOLD<=allowed and (len(a)>expected or n==expected)
                if room and qs[n]['sha256'] in {z['sha256'] for z in active.values()}:room=False
                if room and next_slot<=time.monotonic():
                    q=qs[n]
                    x=slot(q)
                    append(folder/'holds.jsonl',dict(x,utc=now()))
                    c+=HOLD
                    peak=max(peak,c)
                    assert c<=allowed<=LIMIT
                    active[pool.submit(send,key,q)]=x
                    n+=1
                    next_slot=time.monotonic()+min_gap
                    continue
                if not active:
                    if room:
                        time.sleep(max(0,next_slot-time.monotonic()))
                        continue
                    reason=reason or ('budget' if allowed==LIMIT else 'balance')
                    break
                done,_=wait(active,timeout=max(0,next_slot-time.monotonic()) if room else None,return_when=FIRST_COMPLETED)
                for future in done:
                    x=active.pop(future)
                    r,buf=future.result()
                    t=r['ticket']
                    assert t==x['ticket'] and t not in a
                    with (folder/(t+'.gz')).open('xb') as f:
                        f.write(buf);f.flush();os.fsync(f.fileno())
                    append(folder/'answers.jsonl',r)
                    a[t]=r
                    c+=r['standard']-HOLD
                    assert c<=allowed
                    if 'error' in r:
                        reason='review'
                        print('Review',t,r['error'],r.get('status'),flush=True)
                    elif r['receipt'] in receipts:reason='duplicate'
                    else:receipts.add(r['receipt'])
                    if len(a)==1 or len(a)%64==0:
                        print('Archived',len(a),'in flight',len(active),'incl holds',c/1e6,
                              'truncated',sum(v.get('finish')=='length' for v in a.values()),flush=True)
        end=dict(kind='end',run=RUN,utc=now(),count=n,spent=c,peak=peak,stop=reason or 'complete')
        append(events,end)
        print(end,flush=True)
