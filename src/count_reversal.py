"""Counterfactual addition. Change only the numerals in two rows of each prompt."""
from pathlib import Path
import hashlib,json,random,re,socket,subprocess,sys,time
import pretest
from design import ROOT
from pretest import config,collect
from transfer import long_call
from check import sha
from pilot import now,call
from summarize import read_jsonl
from retest_design import PLAN
import goal_switch as old

DOC=ROOT/'docs/count_reversal_plan.md'
DIR=ROOT/'results/count-reversal'
FILE=DIR/'prompts.jsonl'
OUT=ROOT/'reports/goal-switch'

def build():
    old.verify_material()
    rows=read_jsonl(old.FILE)
    rules={q['board']:q['rule'] for q in rows if q['kind']=='control'}
    result=[]
    for q in rows:
        if q['kind']=='control' or rules[q['board']]!=q['rule']:continue
        lines=q['prompt'].splitlines()
        before=lines[2:4]
        for i in (0,1):
            opposite=iter(re.findall('[0-9]+',before[1-i]))
            lines[2+i]=re.sub('[0-9]+',lambda m:next(opposite),before[i])
        new='\n'.join(lines)
        assert re.sub('[0-9]+','',new)==re.sub('[0-9]+','',q['prompt'])
        assert new!=q['prompt']
        reverse=lambda label:'乙' if label=='甲' else '甲'
        result.append(q|dict(anchor=q['id'],id='swap-'+q['id'],gold=reverse(q['gold']),
                      qualifying_winner=reverse(q['qualifying_winner']),prompt=new))
    random.Random(2026121422).shuffle(result)
    assert len(result)==len({x['prompt'] for x in result})==32
    assert not ({r['prompt'] for r in rows}&{q['prompt'] for q in result})
    return result

def setup():
    DIR.mkdir(exist_ok=False)
    FILE.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in build()))
    files=[DOC,FILE,old.FILE,old.DOC,Path(__file__),ROOT/'src/transfer.py',ROOT/'src/pretest.py',ROOT/'src/pilot.py',
           ROOT/'config/candidates.json',ROOT/'config/retest.json',ROOT/'config/technical.json']
    (DIR/'manifest.json').write_text(json.dumps({str(f.relative_to(ROOT)):sha(f) for f in files},indent=2)+'\n')

def verify_material():
    for p,d in json.loads((DIR/'manifest.json').read_text()).items():assert sha(ROOT/p)==d
    assert read_jsonl(FILE)==build()

def infer(size):
    pretest.call=long_call
    _,cfg=config(size)
    cfg['sampling'].update(PLAN['sampling_override'])
    cfg['stage']='count_reversal_v1'
    rows=read_jsonl(FILE)
    verify_material()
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
    info=dict(size=size,http_timeout_s=600,run_id=f'count-reversal-{size}-01',config=cfg,script_sha256=sha(Path(__file__)),
              prompts_sha256=sha(FILE),plan_sha256=sha(DOC),server_sha256=sha(engine),start_utc=now(),
              commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())
    (sub/'metadata.json').write_text(json.dumps(info,indent=2)+'\n')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    args=[str(engine),'-m',str(model),'--alias',cfg['model'],'--host','127.0.0.1',
          '--port',str(port),*cfg['server_args']]
    with (work/f'count-reversal-{size}-01.log').open('x') as log:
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
