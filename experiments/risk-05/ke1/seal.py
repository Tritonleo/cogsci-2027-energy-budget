"""Check the private archive offline and export deidentified simple responses when all tickets are accounted for."""
from protocol import *
def manifest(folder):
    paths=sorted(f for f in folder.iterdir() if f.name!='run.tmp')
    assert all(p.is_file() and not p.is_symlink() for p in paths)
    return ''.join(sha(p.read_bytes())+'  data/'+p.name+'\n' for p in paths)
def seal(folder,out=None):
    qs=verify()
    with exclusive(folder):
        h,a,c=recover(folder,qs)
        ev=read(folder/'events.jsonl')
        assert ev and len(ev)%2==0
        assert all(x['run']==RUN and x['kind']==('start' if j%2==0 else 'end') for j,x in enumerate(ev))
        assert all(x['order']==order(qs) for x in ev[::2])
        assert ev[0]['spent']==ev[0]['count']==0
        assert all(ev[j-1]['count']==ev[j]['count'] and ev[j-1]['spent']==ev[j]['spent'] for j in range(2,len(ev),2))
        assert len(a)==len(h)==ev[-1]['count'] and c==ev[-1]['spent']
        assert len(h)==len(list(folder.glob('*.gz')))
        peak=max(v['peak'] for v in ev[1::2])
        assert c<=peak<=LIMIT
        ids=set()
        records=[]
        estimates=unknown=0
        for q in qs[:len(h)]:
            t=q['ticket']
            r=a[t]
            assert ev[0]['utc']<=h[t]['utc']<=r['begin']<=r['end']<=ev[-1]['utc']
            raw=gzip.decompress((folder/(t+'.gz')).read_bytes())
            assert sha(raw)==r['raw_sha']
            public=dict(ticket=t,configuration='Kimi K3.1 Pro low CN',run_id=RUN,sha256=q['sha256'],sent=True)
            if 'error' in r:
                assert r['standard']==HOLD
                unknown+=HOLD
                public.update(finish='error',answer='',upper_micro=HOLD)
            else:
                z=parse(raw)
                assert all(r[k]==v for k,v in z.items()) and z['receipt'] not in ids
                ids.add(z['receipt'])
                estimates+=z['tenths_micro']
                ans=z['answer'] if z['finish']=='stop' else ''
                if out:assert not re.search(r'sk-|https?://|@|[0-9]{9}|chatcmpl-|</?[a-z]|BEGIN .*KEY|^[=+@]',ans.strip(),re.I)
                public.update({k:z[k] for k in ('i','o','cached','written','tenths_micro','thinking','finish')})
                public.update(answer=ans,upper_micro=z['standard'])
            records.append(public)
        print('Verified',len(ids),'receipts, estimated',estimates/1e7,'CNY, reserved',unknown/1e6,'upper incl holds',c/1e6)
        if out is None:return
        assert len(h)==N and ev[-1]['stop']=='complete'
        fp=folder.parent/'archive-ke1.sha256'
        if not fp.exists():
            with fp.open('x') as f:f.write(manifest(folder))
        assert manifest(folder)==fp.read_text()
        out.mkdir(exist_ok=False,parents=True)
        report=dict(run=RUN,model=MODEL,region='CN',start=ev[0]['utc'],end=ev[-1]['utc'],requested_reasoning_effort='low',
           order=order(qs),held=len(h),verified=len(ids),archived=len(a),peak_micro=peak,estimate_tenths_micro=estimates,
           held_unknown_micro=unknown,limit_micro=LIMIT,upper_micro=c,files=len(fp.read_text().splitlines()))
        (out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
        (out/'K-scoring.jsonl').write_bytes(b''.join(encode(o)+b'\n' for o in records))
if __name__=='__main__':
    os.umask(0o077)
    seal(Path(sys.argv[1]).resolve(),Path(sys.argv[2]) if len(sys.argv)>2 else None)
