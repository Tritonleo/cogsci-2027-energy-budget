"""Local custodian only. Never exports provider IDs or the internal reasoning stream."""
from protocol import *
os.umask(0o077)
def manifest(root):
    paths=sorted(x for x in root.iterdir() if x.name!='run.tmp')
    assert all(x.is_file() and not x.is_symlink() for x in paths)
    return ''.join(f'{wire.sha(x.read_bytes())}  data/{x.name}\n' for x in paths)
def seal(root,out=None):
    qs=verify()
    with wire.exclusive(root):
        h,a,c=recover(root,qs)
        ev=wire.read(root/'events.jsonl')
        assert ev[-1]['kind']=='end' and ev[-1]['spent']==c and ev[-1]['count']==len(a)==len(h)
        assert len(list(root.glob('*.gz')))==len(h)
        assert all(x['run']==RUN and (x['kind']!='start' or x['ordered']==digest(qs)) for x in ev)
        assert all((e['kind']=='start')==(j%2==0) for j,e in enumerate(ev))
        assert all(ev[j]['count']==ev[j-1]['count'] and ev[j]['spent']==ev[j-1]['spent'] for j in range(2,len(ev),2))
        peak=max(e['peak'] for e in ev if e['kind']=='end')
        assert c<=peak<=LIMIT
        if out:
            assert ev[-1]['stop']=='complete' and len(a)==128
            fp=root.parent/'archive-kroles.sha256'
            if not fp.exists():
                with fp.open('x') as f:f.write(manifest(root))
            assert fp.read_text()==manifest(root)
        seen=set()
        records=[]
        for q in qs[:len(h)]:
            t=q['ticket']
            x=h[t]
            r=a[t]
            assert ev[0]['utc']<=x['utc']<=r['begin']<=r['end']<=ev[-1]['utc']
            raw=gzip.decompress((root/(t+'.gz')).read_bytes())
            assert wire.sha(raw)==r['raw_sha256']
            y=dict(ticket=t,body=x['body'],cap=x['cap'],upper_micro=r['micro_cny'])
            if 'error' in r:
                assert r['error']=='redacted' and not raw and r['micro_cny']==x['hold']
                y.update(finish='redacted',final='')
            else:
                z=parse(raw,x['cap'])
                assert r['http']==200 and all(r[p]==v for p,v in z.items())
                assert len(z['response_ids'])==1 and seen.isdisjoint(z['response_ids'])
                seen.update(z['response_ids'])
                u=r['usage']
                if out:
                    answer=z['answer'] if z['finish']=='stop' else ''
                    assert not re.search(r'sk-|https?://|@|[0-9]{9}|gen-[0-9]+|</?[a-z]|BEGIN .*KEY|^[=+@]',answer.strip(),re.I)
                    y.update(finish=z['finish'],final=answer,reported_usd=str(u['cost']),input_tokens=u['prompt_tokens'],
                             output_tokens=u['completion_tokens'],reasoning_tokens=(u.get('completion_tokens_details') or {}).get('reasoning_tokens'))
            records.append(y)
        print('Checked',len(records),'records',len(seen),'unique receipts. Upper CNY',c/1e6)
        if out:
            assert fp.read_text()==manifest(root)
            out.mkdir(exist_ok=True,parents=True)
            receipt=dict(run=RUN,start=ev[0]['utc'],end=ev[-1]['utc'],peak_micro=peak,upper_micro=c,
                held=len(h),archived=len(a),verified=len(seen),limit_micro=LIMIT,order=digest(qs),no_tool_activity=True,
                private_files=len(fp.read_text().splitlines()),model=NAME,endpoint=SLUG,provider=VENDOR,effort='low')
            with (out/'receipt.json').open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
            with (out/'final.jsonl').open('xb') as f:
                for item in records:f.write(wire.encode(item)+b'\n')
            print(json.dumps(receipt))
if __name__=='__main__':seal(Path(sys.argv[1]).resolve(),Path(sys.argv[2]) if len(sys.argv)>2 else None)
