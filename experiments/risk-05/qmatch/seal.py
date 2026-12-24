"""Protected raw records -> deidentified, independently checked short answers and usage."""
import sys,gzip,csv,os,re,json
from pathlib import Path
from protocol import verify,wire,parse,recover,HOLD,KEY,LIMIT,RUN,digest,MODELS,NAMES,PROFILES
from decimal import Decimal as D
os.umask(0o077)
def manifest(root):
    files=sorted(p for p in root.iterdir() if p.name!='run.tmp')
    assert all(f.is_file() and not f.is_symlink() for f in files)
    return ''.join(f'{wire.sha(x.read_bytes())}  data/{x.name}\n' for x in files)
def check(root,out=None):
    assert root.name=='data'
    qs,rows=verify()
    with wire.exclusive(root):
        h,a,cost=recover(root,rows)
        ev=wire.read(root/'events.jsonl')
        assert len(h)==len(a)==ev[-1]['count'] and ev[-1]['kind']=='end' and ev[-1]['spent']==cost
        assert all(e['run']==RUN and (e['kind']!='start' or e['ordered']==digest(rows)) for e in ev)
        assert all((e['kind']=='start')==(j%2==0) for j,e in enumerate(ev))
        assert all(ev[j]['spent']==ev[j-1]['spent'] and ev[j]['count']==ev[j-1]['count'] for j in range(2,len(ev),2))
        assert len(list(root.glob('*.gz')))==len(h)
        peak=max(e['peak'] for e in ev if e['kind']=='end')
        assert 0<cost<=peak<=LIMIT
        if out:
            assert ev[-1]['stop'] in ('budget','complete') and (len(h)==240 or cost+rows[len(h)]['hold']>LIMIT)
            fp=root.parent/'archive-qmatch.sha256'
            if not fp.exists():
                with fp.open('x') as f:f.write(manifest(root))
            assert fp.read_text()==manifest(root)
        seen=set()
        verified=[]
        for spec in rows[:len(h)]:
            t,k=spec['ticket'],spec['profile']
            r=a[t]
            assert ev[0]['utc']<=h[t]['utc']<=r['begin']<=r['end']<=ev[-1]['utc']
            raw=gzip.decompress((root/(t+'.gz')).read_bytes())
            assert wire.sha(raw)==r['raw_sha256']
            item=dict(ticket=t,body_sha256=spec['body'],finish='',input_tokens='',output_tokens='',reasoning_tokens='',
                      reported_usd='',upper_micro=r['micro_cny'],result='')
            if 'error' in r:
                assert r['error']=='redacted' and not raw and r['micro_cny']==HOLD[k]
                item.update(finish='redacted',result='redacted')
            else:
                z=parse(k,raw)
                assert r['http']==200 and all(r[m]==v for m,v in z.items())
                assert len(z['response_ids'])==1 and seen.isdisjoint(z['response_ids'])
                seen.update(z['response_ids'])
                u=r['usage']
                rt=u['completion_tokens_details']['reasoning_tokens']
                assert 0<=rt<=u['completion_tokens']
                item.update(finish=r['finish'],input_tokens=u['prompt_tokens'],output_tokens=u['completion_tokens'],
                            reasoning_tokens=rt,reported_usd=str(u['cost']))
                if out:
                    y=r['answer'].strip()
                    result='length' if r['finish']=='length' else y if y.removesuffix('。') in KEY.values() else 'format'
                    item['result']=result
            verified.append(item)
        print('Verified',len(verified),'records,',len(seen),'distinct provider replies, conservative CNY',cost/1e6)
        if not out:return
        assert fp.read_text()==manifest(root)
        out.mkdir(exist_ok=True,parents=True)
        with (out/'answers.csv').open('x',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(verified[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(verified)
        receipt=dict(run=RUN,start=ev[0]['utc'],end=ev[-1]['utc'],stop=ev[-1]['stop'],tickets=len(h),
                     identified=len(seen),private_files=len(fp.read_text().splitlines()),upper_micro=cost,peak_micro=peak,
                     provider='Alibaba',models=MODELS,endpoints=NAMES,efforts=PROFILES,limit_micro=LIMIT,
                     no_returned_tool_calls_or_searches=True,order=digest(rows))
        with (out/'receipt.json').open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
        print(json.dumps(receipt))
if __name__=='__main__':check(Path(sys.argv[1]).resolve(),Path(sys.argv[2]) if len(sys.argv)>2 else None)
