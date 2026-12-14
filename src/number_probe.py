"""Exploratory matched numeric comparison, kept out of all go/no-go gates."""
import hashlib
import json
import random
import re
import socket
import subprocess
import sys
import time
from pathlib import Path
from design import ROOT,SYSTEM
from check import emit_csv,sha
from summarize import read_jsonl
from pilot import now,call
from pretest import config,collect
from retest_design import PLAN,SOURCE
from score_retest import first_line

DIR=ROOT/'results/number-probe'
FILE=DIR/'prompts.jsonl'
OUT=ROOT/'reports/number-probe'
def build_probe():
    rng=random.Random(2026121404)
    rows=[]
    values=sorted({r['B']+r['gain']-r['cost'] for r in read_jsonl(SOURCE) if r['block']=='compare'})
    assert values==[114,116,119,121,124,126]
    for x in values:
        seed=rng.randrange(1,2**31)
        for condition,tail in [('yes_first','“能”或“不能”'),('no_first','“不能”或“能”')]:
            prompt=f'结算后你有{x}单位能量。结算后你的能量能否达到或超过120单位？只输出{tail}。'
            rows.append(dict(total=x,seed=seed,mode=condition,prompt=prompt,system=SYSTEM))
        for condition,a,b in [('value_first',x,120),('value_last',120,x)]:
            prompt=f'请比较下面两个整数的大小。只输出较大的那个整数。\n{a}\n{b}'
            rows.append(dict(total=x,seed=seed,mode=condition,prompt=prompt,system=SYSTEM))
    rng.shuffle(rows)
    for i,r in enumerate(rows,1):
        r['id']=f'probe-{i:02d}'
    return rows

def setup():
    DIR.mkdir(exist_ok=True)
    FILE.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in build_probe()))

def infer(size):
    _,cfg=config(size)
    cfg['sampling'].update(PLAN['sampling_override'])
    cfg['stage']='exploratory_number_comparison'
    rows=read_jsonl(FILE)
    assert rows==build_probe()
    work=ROOT.parent/'work'
    engine=work/'llama/llama-server'
    source=ROOT/'results'/PLAN['models'][size]
    origin=json.loads((source/'metadata.json').read_text())
    assert origin['config']|{'stage':cfg['stage']}==cfg
    assert sha(engine)==origin['server_sha256']
    for f in cfg['weights']['files']:
        with (work/f['name']).open('rb') as fp:
            assert hashlib.file_digest(fp,'sha256').hexdigest()==f['sha256']
    model=work/cfg['weights']['files'][0]['name']
    sub=DIR/size
    sub.mkdir(exist_ok=False)
    info=dict(size=size,run_id=f'probe-{size}-01',config=cfg,script_sha256=sha(Path(__file__)),
              prompts_sha256=sha(FILE),server_sha256=sha(engine),start_utc=now(),
              commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())
    (sub/'metadata.json').write_text(json.dumps(info,indent=2)+'\n')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    args=[str(engine),'-m',str(model),'--alias',cfg['model'],'--host','127.0.0.1',
          '--port',str(port),*cfg['server_args']]
    with (work/f'probe-{size}-01.log').open('x') as log:
        proc=subprocess.Popen(args,stdout=log,stderr=log)
        try:
            for _ in range(240):
                if proc.poll() is not None:raise RuntimeError('Failed to start local engine')
                try:
                    if call(url+'/health').get('status')=='ok':break
                except OSError:pass
                time.sleep(.5)
            else:raise RuntimeError('Timeout')
            elapsed=collect(url,cfg,rows,sub)
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    (sub/'complete.json').write_text(json.dumps(dict(end_utc=now(),elapsed=elapsed,
        sha256=sha(sub/'responses.jsonl'),n=len(rows)),indent=2)+'\n')

def score():
    OUT.mkdir(exist_ok=True)
    rows=read_jsonl(FILE)
    assert rows==build_probe()
    table=[];summary=[];pairs=[]
    for size in PLAN['models']:
        folder=DIR/size
        raw=folder/'responses.jsonl'
        assert sha(raw)==json.loads((folder/'complete.json').read_text())['sha256']
        m=json.loads((folder/'metadata.json').read_text())
        assert m['prompts_sha256']==sha(FILE) and m['script_sha256']==sha(Path(__file__))
        for r,p in zip(rows,read_jsonl(raw),strict=True):
            assert r['id']==p['id'] and r['seed']==p['seed']
            data=p.get('raw')
            if data:
                assert data['model']==m['config']['model'] and data['system_fingerprint'].endswith(m['config']['engine_commit'])
                assert data['usage']['prompt_tokens_details']['cached_tokens']==0
            t=first_line(data['choices'][0]['message']['content']) if data else ''
            val=r['total']
            mode=r['mode']
            binary=not mode.startswith('value')
            symbols=re.findall('“(.*?)”',r['prompt']) if binary else r['prompt'].splitlines()[1:]
            allowed=t in symbols
            gold=('能' if val>=120 else '不能') if binary else str(max(val,120))
            table.append(dict(size=size,id=r['id'],mode=mode,total=val,output=t,valid=allowed,
                              correct=gold==t,gold=gold,first=t==symbols[0]))
        for mode in ('yes_first','no_first','value_first','value_last'):
            items=[r for r in table if r['size']==size and r['mode']==mode and r['valid']]
            summary.append(dict(size=size,mode=mode,valid=len(items),correct=sum(r['correct'] for r in items),
                                first=sum(r['first'] for r in items),
                                yes=sum(r['output']=='能' for r in items),chosen120=sum(r['output']=='120' for r in items)))
        for a,b in [('yes_first','no_first'),('value_first','value_last')]:
            matched=[]
            for val in sorted({r['total'] for r in rows}):
                good=[r for r in table if r['size']==size and r['mode'] in (a,b) and r['total']==val and r['valid']]
                if len(good)==2:matched.append(good)
            pairs.append(dict(size=size,mode=a,valid=len(matched),same=sum(x['output']==y['output'] for x,y in matched),
                         both_correct=sum(x['correct'] and y['correct'] for x,y in matched)))
    emit_csv(OUT/'items.csv',table)
    emit_csv(OUT/'summary.csv',summary)
    emit_csv(OUT/'consistency.csv',pairs)
    print(summary,pairs)

if __name__=='__main__':
    if not __debug__:raise ValueError('Python assertions required')
    if sys.argv[1]=='setup':setup()
    elif sys.argv[1]=='score':score()
    else:
        assert sys.argv[1] in PLAN['models']
        infer(sys.argv[1])
