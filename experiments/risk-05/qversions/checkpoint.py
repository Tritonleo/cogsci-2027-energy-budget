"""Terminal progress and costs only. Do not publish answers from an unfinished run."""
from protocol import wire,verify,RUN,HOLD,LIMIT,MODELS,NAMES,allowed,parse,recover,digest
from pathlib import Path
from decimal import Decimal as D
from collections import Counter
import sys,os,csv,json,gzip
os.umask(0o077)

def checkpoint(folder,out):
    qs,rows=verify()
    with wire.exclusive(folder):
        holds,records,charge=recover(folder,rows)
        events=wire.read(folder/'events.jsonl')
        assert len(holds)==len(records)<len(rows) and len(records)==events[-1]['count']
        assert events[-1]['kind']=='end' and events[-1]['stop']=='budget'
        assert events[-1]['spent']==charge and charge+rows[len(holds)]['hold']>LIMIT
        assert all(e['run']==RUN and (e['kind']!='start' or e['ordered']==digest(rows)) for e in events)
        files=sorted(f for f in folder.iterdir() if f.name!='run.tmp')
        assert all(f.is_file() and not f.is_symlink() for f in files)
        manifest=''.join(f'{wire.sha(f.read_bytes())}  data/{f.name}\n' for f in files)
        fp=folder.parent/'checkpoint.sha256'
        if not fp.exists():
            with fp.open('x') as f:f.write(manifest)
        assert fp.read_text()==manifest
        assert len(list(folder.glob('*.gz')))==len(records)
        ids=set()
        rollout=[]
        ledger=[]
        for spec in rows:
            ticket=spec['ticket']
            q=qs[int(ticket[-2:])-1]
            k=spec['model']
            d=dict(ticket=ticket,model=k,original=q['original'],kind=q['kind'],body_sha256=spec['body'],
                   state='unsent',output_tokens='',reported_usd='',known_upper_micro=0,unknown_micro=0)
            rollout.append(d)
            if ticket not in holds:continue
            h,r=holds[ticket],records[ticket]
            assert r['sent'] and allowed(r['begin']) and h['utc']<=r['begin']<=r['end']
            raw=gzip.decompress((folder/(ticket+'.gz')).read_bytes())
            assert wire.sha(raw)==r['raw_sha256']
            ledger.extend([(h['utc'],1,h['hold']),(r['end'],0,r['micro_cny']-h['hold'])])
            if 'error' in r:
                assert r['error']=='redacted' and not raw and r['micro_cny']==HOLD[k]
                d.update(state='redacted',unknown_micro=HOLD[k])
                continue
            parsed=parse(k,raw)
            assert r['http']==200 and all(r[key]==v for key,v in parsed.items())
            assert len(r['response_ids'])==1 and not ids.intersection(r['response_ids'])
            ids.update(r['response_ids'])
            d.update(state=r['finish'],output_tokens=r['usage']['completion_tokens'],reported_usd=str(r['usage']['cost']),known_upper_micro=r['micro_cny'])
        peak=bal=0
        for _,_,c in sorted(ledger):
            bal+=c
            peak=max(peak,bal)
        assert charge==bal and peak<=LIMIT
        def totals(a):
            cnt=Counter(v['state'] for v in a)
            total=sum(D(v['reported_usd'] or '0') for v in a)
            known=sum(v['known_upper_micro'] for v in a)
            unknown=sum(v['unknown_micro'] for v in a)
            return dict(planned=len(a),reserved=len(a)-cnt['unsent'],archived=len(a)-cnt['unsent'],pending=0,
                        stop=cnt['stop'],length=cnt['length'],redacted=cnt['redacted'],unsent=cnt['unsent'],
                        reported_usd=str(total),reference_cny=round(float(total*D('7.1782')/D('1.0707')),6),
                        known_upper_cny=known/1e6,unknown_cny=unknown/1e6,inclusive_cny=(known+unknown)/1e6)
        bill=dict(run=RUN,began=events[0]['utc'],ended=events[-1]['utc'],reason='budget',next_ticket=rows[len(holds)]['ticket'],
             next_hold_cny=rows[len(holds)]['hold']/1e6,peak_cny=peak/1e6,limit_cny=LIMIT/1e6,remaining_cny=(LIMIT-charge)/1e6,
             private_files=len(files),verified_distinct=len(ids),by_model={k:dict(model=MODELS[k],endpoint=NAMES[k],**totals([d for d in rollout if d['model']==k])) for k in MODELS},
             total=totals(rollout))
        assert round(bill['total']['inclusive_cny']*1e6)==charge
        out.mkdir(exist_ok=True,parents=True)
        with (out/'progress.csv').open('x',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rollout[0]),lineterminator='\n');w.writeheader();w.writerows(rollout)
        with (out/'billing.json').open('x') as f:json.dump(bill,f,indent=2);f.write('\n')
        print(json.dumps(bill,indent=2))
if __name__=='__main__':checkpoint(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))
