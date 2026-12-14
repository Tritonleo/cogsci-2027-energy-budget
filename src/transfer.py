"""Pilot comparing useful numbers with matched, irrelevant card counts."""
from pathlib import Path
import hashlib,itertools,json,random,socket,subprocess,sys,time
import urllib.request
import pretest
from design import ROOT,SYSTEM
from pilot import now,call
from pretest import config,collect
from check import sha
from summarize import read_jsonl
from retest_design import PLAN
BASE=ROOT/'experiments/threshold_choice'
sys.path.insert(0,str(BASE))
import diagnostics as dx
DOC=ROOT/'docs/transfer_plan.md'
DIR=ROOT/'results/transfer'
FILE=DIR/'prompts.jsonl'
OUT=ROOT/'reports/transfer'
GRAMMAR='root ::= [0-9] | "1" [0-9] | "20"'
DATA=[('A',98,[5,4,2,1,1,7],[7,1,1,2,4,5]),('B',72,[4,5,2,1,2,6],[6,2,1,2,5,4])]
MODES=['base','given','blue_same','blue_reverse']

def build_trials():
    rng=random.Random(2026121418)
    rows=[]
    for r in dx.construct():
        if r['section']=='energy' and r['type']=='component':
            seed=int(hashlib.sha256(('energy|'+r['state']).encode()).hexdigest()[:8],16)%(2**31-1)
            rows.append(dict(mode='old_count',state=r['state'],seed=seed,probe=r['probe'],
                             prompt=r['prompt'],anchor=r['id'],gold=int(r['gold'])))
    assert len(rows)==24
    for letter,b,x,y in DATA:
        gains=list(range(15,66,10))
        assert sorted(x)==sorted(y) and sum(x)==20
        decks=[[z for z,n in zip(gains,v) for _ in range(n)] for v in [x,y]]
        assert all(sum(v)==800 for v in decks) and len({sum(z*z for z in v) for v in decks})==1
        body=['，'.join(f'收益{z}有{n}张' for z,n in zip(gains,v))+'。' for v in (x,y)]
        for cost in (0,10):
            seed=rng.randrange(1,2**31)
            info=dict(state=f'{letter}_{cost}',seed=seed)
            counts=[sum(b+z-cost>=120 for z in deck) for deck in decks]
            assert counts[0]!=counts[1] and len(str(counts[0]))==len(str(counts[1]))
            head=f'你现在有{b}点能量。抽到一张收益卡后，先加卡上的收益，再扣除一次{cost}点成本。最终能量至少120点算达标。'
            for i in [0,1]:
                prompt=head+'下面这个地点有20张收益卡。\n'+body[i]+'\n其中有多少张能让你达标？只输出一个十进制整数。'
                rows.append(dict(info,mode='new_count',probe=i,prompt=prompt,gold=counts[i]))
            for first,labels in itertools.product((0,1),('甲乙','乙甲')):
                lengths=[]
                for mode in MODES:
                    lines=[head+'两个地点各有20张卡。只能挑一个地点，从该地点等概率随机抽一张。请选择达标概率更高的地点。']
                    for i in (first,1-first):
                        row=labels[i]+'　'+body[i]
                        if mode=='given':row+=f' 其中能达标的卡有{counts[i]}张。'
                        if mode.startswith('blue'):row+=f' 其中印蓝色的卡有{counts[1-i if mode=="blue_reverse" else i]}张。'
                        lines.append(row)
                    lines.append('只输出所选行开头的一个汉字，不写解释。')
                    prompt='\n'.join(lines)
                    lengths.append(len(prompt))
                    rows.append(dict(info,mode=mode,first=first,labels=labels,prompt=prompt,
                                     gold=int(counts[1]>counts[0]),counts=counts))
                assert len(set(lengths[1:]))==1
    rng.shuffle(rows)
    rows.sort(key=lambda r:r['mode'] in MODES)
    assert len(rows)==len({r['prompt'] for r in rows})==96
    return [r|dict(id=f'transfer-{i:03d}',system=SYSTEM) for i,r in enumerate(rows,1)]

def setup():
    rows=build_trials()
    DIR.mkdir(exist_ok=False)
    FILE.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    files=[DOC,FILE,Path(__file__),BASE/'diagnostics.py',ROOT/'src/pretest.py',ROOT/'src/pilot.py',ROOT/'config/candidates.json',ROOT/'config/technical.json']
    (DIR/'manifest.json').write_text(json.dumps({str(f.relative_to(ROOT)):sha(f) for f in files},indent=2)+'\n')

def verify_material():
    for p,d in json.loads((DIR/'manifest.json').read_text()).items():
        f=DIR/'runners/initial.py' if p=='src/transfer.py' else ROOT/p
        assert sha(f)==d
    for p,d in json.loads((DIR/'runners/http600.json').read_text()).items():assert sha(ROOT/p)==d
    assert read_jsonl(FILE)==build_trials()

def long_call(url,body=None):
    data = None if body is None else json.dumps(body,ensure_ascii=False).encode()
    request=urllib.request.Request(url,data=data,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=600) as response:
        return json.load(response)

def infer(size):
    # Only the client-side wait is different. No change in request or engine settings.
    pretest.call=long_call
    _,cfg=config(size)
    cfg['sampling'].update(PLAN['sampling_override'])
    cfg['stage']='threshold_transfer'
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
    info=dict(size=size,http_timeout_s=600,run_id=f'transfer-{size}-01',config=cfg,script_sha256=sha(Path(__file__)),
              prompts_sha256=sha(FILE),plan_sha256=sha(DOC),count_grammar=GRAMMAR,server_sha256=sha(engine),start_utc=now(),
              commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())
    (sub/'metadata.json').write_text(json.dumps(info,indent=2)+'\n')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    args=[str(engine),'-m',str(model),'--alias',cfg['model'],'--host','127.0.0.1',
          '--port',str(port),*cfg['server_args']]
    with (work/f'transfer-{size}-01.log').open('x') as log:
        proc=subprocess.Popen(args,stdout=log,stderr=log)
        try:
            for _ in range(240):
                if proc.poll() is not None:raise RuntimeError('Failed to start local engine')
                try:
                    if call(url+'/health').get('status')=='ok':break
                except OSError:pass
                time.sleep(.5)
            else:raise RuntimeError('Timeout')
            elapsed=0
            for name,block in [('count',rows[:32]),('choice',rows[32:])]:
                folder=sub/name
                folder.mkdir()
                sampling=cfg['sampling'].copy()
                if name=='count':sampling['grammar']=GRAMMAR
                elapsed+=collect(url,cfg|dict(sampling=sampling),block,folder)
                records=read_jsonl(folder/'responses.jsonl')
                assert len(records)==len(block) and all('raw' in r for r in records),records[0].get('error')
                if name=='count':
                    assert all(r['raw']['choices'][0]['message']['content'] in {str(j) for j in range(21)} for r in records)
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    (sub/'complete.json').write_text(json.dumps(dict(end_utc=now(),elapsed=elapsed,
        sha256={k:sha(sub/k/'responses.jsonl') for k in ['count','choice']},n=len(rows)),indent=2)+'\n')

if __name__=='__main__':
    if not __debug__:raise ValueError('Assertions required')
    if sys.argv[1]=='setup':setup()
    else:
        assert sys.argv[1] in PLAN['models']
        infer(sys.argv[1])
