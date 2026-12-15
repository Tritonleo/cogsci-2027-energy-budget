"""One locked directory per configuration. Never scores answers during collection."""
import argparse
import concurrent.futures
import fcntl
import getpass
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from ability_run import WORK, decode
from caraco import ROOT, BASE, LOCAL, MODELS, frozen, load, dump, sha
from deepseek_qualify import send, price
from formal_run import one, estimate, SETTINGS, MODEL
from pilot import now

BUDGET = 5_000_000
ATTEMPTS = 3


def write(path,obj):
    with path.open('x') as f:
        f.write(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')


def metadata(size):
    return dict(name=size,start_utc=now(),protocol=sha(BASE/'manifest.json'),
                source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())


def audit(rows,records,model,lib):
    seq=''.join(' '.join(map(str,t))+'\n' for r in records for t in (r['prompt_tokens'],r['generated']))
    back=subprocess.check_output([WORK/'ability-vocab',lib,model], input=seq, text=True,
                                 stderr=subprocess.DEVNULL).splitlines()
    assert len(back)==224
    for q,r,p,a in zip(rows,records,back[::2],back[1::2],strict=True):
        chat=('<|im_start|>system\n'+q['system']+'<|im_end|>\n<|im_start|>user\n'+
              q['prompt']+'<|im_end|>\n<|im_start|>assistant\n')
        assert q['id']==r['id'] and p=='0 '+chat.encode().hex()
        assert a==str(int(r['finish']=='eog'))+' '+r['hex']


def local(size,rows,cache,d):
    candidates=load(ROOT/'config/candidates.json')['models']
    weights=load(ROOT/'config/ability_weights.json')
    for n,model in zip(LOCAL[:3],candidates,strict=True):
        if n in weights:
            assert weights[n]==model
        weights[n]=model
    model=weights[size]
    for f in model['files']:
        path=cache/f['name']
        with path.open('rb') as inp:
            assert path.stat().st_size==f['bytes']
            assert hashlib.file_digest(inp,'sha256').hexdigest()==f['sha256']
        print('verified',path.name,flush=True)
    first=cache/model['files'][0]['name']
    exe,lib=WORK/'ability-batch',WORK/'llama'
    cfg=load(ROOT/'config/technical.json')
    assert sha(WORK/'engine.tar.gz')==cfg['linux_archive_sha256']
    version=subprocess.check_output([lib/'llama-server','--version'],stderr=subprocess.STDOUT,text=True)
    assert cfg['engine_commit'] in version
    inputs=''.join(f"{q['id']} {q['seed']} {q['prompt']}\n" for q in rows)
    meta=dict(**metadata(size),weights=model,engine=version.strip(),binary=sha(exe),
              audit_binary=sha(WORK/'ability-vocab'),input_sha256=hashlib.sha256(inputs.encode()).hexdigest(),
              sampling=dict(temperature=.7,top_p=.9,top_k=40,max_tokens=16,stop=['\n']))
    d.mkdir()
    write(d/'metadata.json',meta)
    start=time.monotonic()
    with (WORK/f'caraco-01-{size}.log').open('a') as err:
        p=subprocess.run([exe,lib,first],input=inputs,stderr=err,stdout=subprocess.PIPE,text=True)
    if p.returncode:
        write(d/'failure.json',dict(end_utc=now(),code=p.returncode,partial=p.stdout))
        raise RuntimeError('Batch failed')
    try:
        records=decode(p.stdout,rows)
    except Exception:
        (d/'unparsed.tsv').write_text(p.stdout)
        raise
    out=d/'responses.jsonl'
    out.write_text(''.join(dump(r)+'\n' for r in records))
    audit(rows,records,first,lib)
    write(d/'complete.json',dict(end_utc=now(),n=len(records),elapsed=round(time.monotonic()-start,3),
                                 responses=sha(out),metadata=sha(d/'metadata.json'),token_roundtrip=True))
    print(size,'archived',len(records),'token round trip OK',flush=True)


def flash(rows,d):
    # Fixed per-item allotments also bound spend after a crash or partial collection.
    worst=sum(map(estimate,rows))*ATTEMPTS
    assert worst<=BUDGET
    key=os.environ.pop('DEEPSEEK_API_KEY','') or getpass.getpass('DeepSeek API (hidden): ')
    if not key or any(c.isspace() for c in key):
        raise SystemExit('No valid credential provided')
    status,models=send(key)
    if status!=200 or MODEL not in {r['id'] for r in models.get('data',[])}:
        raise SystemExit(f'GET /models failed or alias absent, status={status}')
    if not d.exists():
        d.mkdir()
        write(d/'metadata.json',dict(**metadata('flash-low'),settings=SETTINGS,
              endpoint='https://api.deepseek.com',peak_micro_cny=[2,8],limit_micro_cny=BUDGET,
              max_calls=ATTEMPTS*len(rows),worst_case_micro_cny=worst))
    meta=load(d/'metadata.json')
    assert meta['protocol']==sha(BASE/'manifest.json') and meta['settings']==SETTINGS
    journal=d/'ledger.jsonl'
    counts={r['id']:0 for r in rows}
    done={}
    if journal.exists():
        for x in map(json.loads,journal.read_text().splitlines()):
            if x['event']=='reserve':
                counts[x['id']]+=1
            elif x['status']==200:
                assert not x.get('unexpected') and x['served']==MODEL
                assert x['id'] not in done
                done[x['id']]=x
    with journal.open('a') as log, concurrent.futures.ThreadPoolExecutor(4) as pool:
        def record(event):
            log.write(dump(event)+'\n')
            log.flush()
            os.fsync(log.fileno())
        while len(done)<len(rows):
            todo=[q for q in rows if q['id'] not in done and counts[q['id']]<ATTEMPTS]
            if not todo:
                raise RuntimeError('Technical attempts exhausted')
            group=todo[:4 if done else 1]
            for q in group:
                k=q['id']
                counts[k]+=1
                record(dict(event='reserve',time_utc=now(),id=k,attempt=counts[k],bound=estimate(q)))
            batch=list(pool.map(lambda q:one(key,q,counts[q['id']]),group))
            for r in batch:
                record(dict(event='response',**r))
            for q,r in zip(group,batch,strict=True):
                if r['status']==200:
                    assert not r.get('unexpected') and r['served']==MODEL and price(MODEL,r)<=estimate(q)
                    done[q['id']]=r
                elif r['status'] in (401,402,403,404):
                    raise RuntimeError('HTTP '+str(r['status']))
            print('received',len(done),'attempts',sum(counts.values()),flush=True)
    out=d/'responses.jsonl'
    out.write_text(''.join(dump(done[q['id']])+'\n' for q in rows))
    write(d/'complete.json',dict(end_utc=now(),n=len(done),responses=sha(out),metadata=sha(d/'metadata.json'),
        ledger=sha(journal),attempts=sum(counts.values()),effective_peak_micro_cny=sum(price(MODEL,r) for r in done.values()),
        upper_micro_cny=sum(price(MODEL,done[q['id']])+(counts[q['id']]-1)*estimate(q) for q in rows)))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Require assertions enabled')
    parser=argparse.ArgumentParser()
    parser.add_argument('name',choices=MODELS)
    parser.add_argument('--cache',type=Path,default=WORK)
    args=parser.parse_args()
    qs=frozen()
    d=BASE/args.name
    with (WORK/('caraco-01-'+args.name+'.lock')).open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (d/'complete.json').exists():
            raise SystemExit('Already completed')
        if args.name=='flash-low':
            flash(qs,d)
        else:
            local(args.name,qs,args.cache.resolve(),d)
