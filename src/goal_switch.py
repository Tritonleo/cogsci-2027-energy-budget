"""Exploratory paired goal changes with reversible card-to-reward rules."""
from pathlib import Path
import hashlib,itertools,json,random,socket,subprocess,sys,time
import pretest
from design import ROOT,SYSTEM
from pretest import config,collect
from transfer import long_call
from check import sha
from pilot import now,call
from summarize import read_jsonl
from retest_design import PLAN

DOC=ROOT/'docs/goal_switch_plan.md'
DIR=ROOT/'results/goal-switch'
FILE=DIR/'prompts.jsonl'
OUT=ROOT/'reports/goal-switch'
# High and low for qualifying and blue cards, respectively.
NUMBERS=[(17,12,18,14),(15,11,16,10),(16,13,19,14),(18,11,17,12),
         (16,10,15,12),(19,15,18,11),(18,13,16,12),(17,14,19,13)]
CARDS=('达标卡','蓝色卡')
REWARDS=('果汁','牛奶')

def build():
    rng=random.Random(2026121421)
    rows=[]
    for i,(win,flip,reverse) in enumerate(itertools.product(range(2),repeat=3)):
        seed=rng.randrange(1,2**31)
        labels='乙甲' if flip else '甲乙'
        hi,lo,blue_hi,blue_lo=NUMBERS[i]
        assert 0<=lo<hi<=20 and 0<=blue_lo<blue_hi<=20
        for agree,rule in [(False,0),(False,1),(True,win^flip^reverse)]:
            awards=REWARDS[::-1] if rule else REWARDS
            lines=['两地各有20张卡，等概率抽一张。达标卡和蓝色卡可以重合。',
                   f'达标卡可换{awards[0]}，蓝色卡可换{awards[1]}。']
            for j in range(2):
                a=hi if win==j else lo
                b=blue_hi if (win==j)==agree else blue_lo
                fields=[f'达标卡{a}张',f'蓝色卡{b}张']
                lines.append(labels[j]+'地：'+'，'.join(fields[::-1] if reverse else fields)+'。')
            for kind in (['control'] if agree else ['direct','reward']):
                for g in (0,1):
                    target=('换到'+REWARDS[g]) if kind=='reward' else ('抽到'+CARDS[g])
                    question=f'想{target}，选哪个地点机会更大？只输出地点的一个字标签。'
                    relevant=g^rule if kind=='reward' else g
                    gold=labels[win if agree else win^relevant]
                    rows.append(dict(board=i+1,seed=seed,kind=kind,rule=rule,goal=g,
                       labels=labels,blue_first=reverse,qualifying_winner=labels[win],gold=gold,
                       prompt='\n'.join(lines+[question]),system=SYSTEM))
    rng.shuffle(rows)
    assert len(rows)==len({q['prompt'] for q in rows})==80
    return [q|dict(id=f'goal-{i:02d}') for i,q in enumerate(rows,1)]

def setup():
    DIR.mkdir(exist_ok=False)
    FILE.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in build()))
    files=[DOC,FILE,Path(__file__),ROOT/'src/transfer.py',ROOT/'src/pretest.py',ROOT/'src/pilot.py',
           ROOT/'config/candidates.json',ROOT/'config/retest.json',ROOT/'config/technical.json']
    (DIR/'manifest.json').write_text(json.dumps({str(f.relative_to(ROOT)):sha(f) for f in files},indent=2)+'\n')

def verify_material():
    for p,d in json.loads((DIR/'manifest.json').read_text()).items():assert sha(ROOT/p)==d
    assert read_jsonl(FILE)==build()

def infer(size):
    pretest.call=long_call
    _,cfg=config(size)
    cfg['sampling'].update(PLAN['sampling_override'])
    cfg['stage']='goal_switch_v1'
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
    info=dict(size=size,http_timeout_s=600,run_id=f'goal-switch-{size}-01',config=cfg,script_sha256=sha(Path(__file__)),
              prompts_sha256=sha(FILE),plan_sha256=sha(DOC),server_sha256=sha(engine),start_utc=now(),
              commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())
    (sub/'metadata.json').write_text(json.dumps(info,indent=2)+'\n')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    args=[str(engine),'-m',str(model),'--alias',cfg['model'],'--host','127.0.0.1',
          '--port',str(port),*cfg['server_args']]
    with (work/f'goal-switch-{size}-01.log').open('x') as log:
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
