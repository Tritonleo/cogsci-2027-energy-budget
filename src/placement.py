"""Move just the response instruction. Pair new responses with archived trials."""
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import time

from check import sha,emit_csv
from design import ROOT
from pilot import call,now
from pretest import config,collect
from retest_design import PLAN,CUES,SOURCE
from retest_verify import check
from score_retest import read_run,first_line
from summarize import read_jsonl

DIR=ROOT/'results/placement'
FILE=DIR/'prompts.jsonl'
DOC=ROOT/'docs/placement_plan.md'
OUT=ROOT/'reports/placement'

def build_placement():
    rows=[]
    for r in read_jsonl(SOURCE):
        if r['block']!='ID' or r['cue']=='none':continue
        check(r)
        instruction=CUES[r['cue']]
        prompt=instruction+r['prompt'].removesuffix(instruction)
        assert prompt[len(instruction):]+instruction==r['prompt']
        assert len(r['prompt'])==len(prompt)
        rows.append(r|dict(id='head-'+r['id'],anchor=r['id'],prompt=prompt))
    assert len(rows)==len({r['prompt'] for r in rows})==32
    return rows

def setup():
    DIR.mkdir(exist_ok=False)
    FILE.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in build_placement()))
    files=[DOC,FILE,SOURCE,Path(__file__),ROOT/'src/pretest.py',ROOT/'src/pilot.py']
    (DIR/'manifest.json').write_text(json.dumps({str(f.relative_to(ROOT)):sha(f) for f in files},indent=2)+'\n')

def verify_material():
    for p,d in json.loads((DIR/'manifest.json').read_text()).items():
        assert sha(ROOT/p)==d
    assert read_jsonl(FILE)==build_placement()

def infer(size):
    _,cfg=config(size)
    cfg['sampling'].update(PLAN['sampling_override'])
    cfg['stage']='exploratory_instruction_placement'
    rows=read_jsonl(FILE)
    verify_material()
    read_run(size)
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
    info=dict(size=size,run_id=f'placement-{size}-01',config=cfg,script_sha256=sha(Path(__file__)),
              prompts_sha256=sha(FILE),plan_sha256=sha(DOC),server_sha256=sha(engine),start_utc=now(),
              commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())
    (sub/'metadata.json').write_text(json.dumps(info,indent=2)+'\n')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    args=[str(engine),'-m',str(model),'--alias',cfg['model'],'--host','127.0.0.1',
          '--port',str(port),*cfg['server_args']]
    with (work/f'placement-{size}-01.log').open('x') as log:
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

if __name__=='__main__':
    if not __debug__:raise ValueError('Assertions required')
    if sys.argv[1]=='setup':setup()
    else:
        assert sys.argv[1] in PLAN['models']
        infer(sys.argv[1])
