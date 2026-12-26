"""Explicit K-v5 restart after a fully settled prefix. Never reissues a job."""
import fcntl
import gzip
import os
from datetime import datetime
import sys
import time
from pathlib import Path
from contextlib import contextmanager

import run as r

PREFIX = 24
COST = 4_282_448
PEAK = 5_076_508
MANIFEST = 'e15fa68b842ac8bc6fce034b47d1c78ffd570854302995c2ac098175852cd0ac'


def checkpoint(folder, plan):
    r.require(r.sha((r.HERE/'freeze.sha256').read_bytes()) == MANIFEST)
    r.require(folder.is_dir() and not folder.is_symlink() and not folder.parent.is_symlink())
    r.require(folder.stat().st_mode & 0o077 == 0)
    path = folder/'ledger.jsonl'
    r.require(path.is_file() and not path.is_symlink() and path.read_bytes().endswith(b'\n'))
    state = r.review(folder,plan)
    entries = r.read(path)
    n = state['reserved']
    r.require(state['stop']=='interrupted' and n==state['archived']==PREFIX and not state['unsettled'])
    r.require(len(entries)==1+2*n and entries[-1]['event']=='settle')
    r.require(state['upper_micro']==COST and state['peak_micro']==PEAK)
    r.require({f.name for f in folder.iterdir()} ==
              {'ledger.jsonl'} | {f'{i:02d}.sse.gz' for i in range(1,n+1)})
    r.require(all(not x.is_symlink() for x in folder.iterdir()))
    receipts = {x['receipt'] for x in entries if x['event']=='settle'}
    r.require(len(receipts)==n)
    elapsed = (datetime.fromisoformat(r.now())-datetime.fromisoformat(entries[-1]['utc'])).total_seconds()
    r.require(elapsed>=20.5)
    return receipts


@contextmanager
def locked(folder):
    with (folder/'ledger.jsonl').open('rb') as handle:
        fcntl.flock(handle,fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def resume(folder, plan, request, gap=20.5):
    receipts = checkpoint(folder, plan)
    ledger = folder/'ledger.jsonl'
    jobs, qs = plan
    spent, peak, held, archived = COST, PEAK, PREFIX, PREFIX
    last = {p:float('-inf') for p in r.MODEL}
    reason = 'complete'
    for j in jobs[PREFIX:]:
        p = j['provider']
        r.require(j['index']==held+1 and j['hold']==r.HOLD[p])
        if spent+j['hold']>r.LIMIT:
            reason='budget'
            break
        dst=folder/f"{j['index']:02d}.sse.gz"
        r.require(not dst.exists() and not dst.is_symlink())
        payload=r.body(p,qs[j['slot']-1])
        r.require(r.sha(payload)==j['body_sha'])
        time.sleep(max(0,last[p]+gap-time.monotonic()))
        spent+=j['hold']
        held+=1
        peak=max(peak,spent)
        r.log(ledger,dict(event='reserve',utc=r.now(),**j))
        last[p]=time.monotonic()
        try:
            ans=request(p,payload,dst)
            r.require(ans['receipt'] not in receipts and 0<ans['micro_cny']<=j['hold'])
            r.require(ans==r.parse(p,gzip.decompress(dst.read_bytes())))
            receipts.add(ans['receipt'])
        except Exception as exc:
            r.log(ledger,dict(event='unknown',utc=r.now(),index=held,error=type(exc).__name__,
                              http=getattr(exc,'code',None)))
            reason='unknown'
            break
        r.log(ledger,dict(event='settle',utc=r.now(),index=held,raw_sha=r.sha(dst.read_bytes()),**ans))
        spent+=ans['micro_cny']-j['hold']
        archived+=1
        if gap:
            print('Archived',held,'of 64. Upper CNY',spent/1e6,flush=True)
    end=dict(event='end',utc=r.now(),reserved=held,archived=archived,upper_micro=spent,peak_micro=peak,stop=reason)
    r.log(ledger,end)
    return end


def main():
    os.umask(0o077)
    plan=r.verify()
    with locked(r.WORK):
        checkpoint(r.WORK,plan)
        if sys.argv[1:]==['check']:
            print('Offline. Verified 24 settled, zero pending, next 25, carry 4.282448 CNY.')
            return
        r.require(sys.argv[1:]==['resume-after-24','--approved-cny','10'])
        keys=r.preflight()
        print('Models checked, continuing one batch',flush=True)
        end=resume(r.WORK,plan,lambda p,b,d:r.fetch(p,b,keys,d))
        result=r.review(r.WORK,plan)
        r.require(all(end[k]==result[k] for k in ('stop','reserved','archived','upper_micro','peak_micro')))
        print(end,flush=True)


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        print('Stopped for review.',type(exc).__name__,getattr(exc,'code',''),file=sys.stderr)
        sys.exit(1)
