"""Post-hoc prompt diagnostic isolated from v1.3 pretests and power inputs."""
from pathlib import Path
import argparse
import json
import random
import socket
import subprocess
import time
from check import emit_csv,sha
from design import ROOT,parse
from summarize import read_jsonl
from pretest import config,collect
from pilot import now,call
import hashlib

PARENT=ROOT/'results/pre-20261214-3b-01'
BASE=ROOT/'results/design-v1.3/pilot.jsonl'
ORIG='只输出一个字，甲或乙。'
VERSIONS={'reversed':'只输出一个字，乙或甲。','unlisted':'只输出所选地点的一个字标签。'}

def prepare():
    rows=[s for s in read_jsonl(BASE) if s['kind']=='choice' and s['sigma']==20 and -10<s['s']<0]
    assert len(rows)==24
    stimuli=[]
    for s in rows:
        assert s['prompt'].endswith(ORIG)
        for ver,tail in VERSIONS.items():
            stimuli.append(dict(s,original_id=s['id'],id=s['id']+'-'+ver,version=ver,
                                prompt=s['prompt'][:-len(ORIG)]+tail))
    random.Random(20261219).shuffle(stimuli)
    return rows,stimuli

def generate(name):
    assert name.startswith('label-') and Path(name).name==name and __debug__
    _,cfg=config('3B')
    meta=json.loads((PARENT/'metadata.json').read_text())
    assert meta['config']==cfg
    work=ROOT.parent/'work'
    f=cfg['weights']['files'][0]
    model=work/f['name']
    with model.open('rb') as fp:
        assert hashlib.file_digest(fp,'sha256').hexdigest()==f['sha256']
    server=work/'llama/llama-server'
    assert sha(server)==meta['server_sha256']
    assert sha(BASE)==meta['prompts_sha256']
    folder=ROOT/'results'/name
    folder.mkdir(exist_ok=False)
    _,stimuli=prepare()
    promptpath=folder/'diagnostics.jsonl'
    promptpath.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in stimuli))
    info=dict(parent=PARENT.name,run_id=name,stage='post_hoc_label_diagnostic',config=cfg,
              source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
              start_utc=now(),script_sha256=sha(Path(__file__)),server_sha256=sha(server),
              stimuli_sha256=sha(promptpath),parent_responses_sha256=sha(PARENT/'responses.jsonl'))
    (folder/'metadata.json').write_text(json.dumps(info,indent=2)+'\n')
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    command=[str(server),'-m',str(model),'--alias',cfg['model'],'--host','127.0.0.1',
             '--port',str(port),*cfg['server_args']]
    with (work/(name+'.log')).open('x') as log:
        proc=subprocess.Popen(command,stdout=log,stderr=log)
        try:
            for _ in range(120):
                if proc.poll() is not None:
                    raise RuntimeError('Server failed on startup')
                try:
                    if call(url+'/health').get('status')=='ok':
                        break
                except OSError:
                    pass
                time.sleep(0.5)
            else:
                raise RuntimeError('Startup timed out')
            elapsed=collect(url,cfg,stimuli,folder)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    (folder/'complete.json').write_text(json.dumps(dict(end_utc=now(),wall_collection_s=round(elapsed,3),
        responses_sha256=sha(folder/'responses.jsonl'),n=len(stimuli)),indent=2)+'\n')

def score(name):
    folder=ROOT/'results'/name
    info=json.loads((folder/'metadata.json').read_text())
    finished=json.loads((folder/'complete.json').read_text())
    original,stimuli=prepare()
    assert read_jsonl(folder/'diagnostics.jsonl')==stimuli
    assert sha(folder/'responses.jsonl')==finished['responses_sha256']
    assert sha(PARENT/'responses.jsonl')==info['parent_responses_sha256']
    assert sha(folder/'diagnostics.jsonl')==info['stimuli_sha256']
    previous={r['id']:r for r in read_jsonl(PARENT/'responses.jsonl')}
    outputs=[previous[s['id']] for s in original]+read_jsonl(folder/'responses.jsonl')
    rows=[]
    for s,r in zip(original+stimuli,outputs,strict=True):
        assert r['id']==s['id'] and r['seed']==s['seed']
        raw=r.get('raw')
        if raw:
            assert raw['usage']['prompt_tokens_details']['cached_tokens']==0
            assert raw['model']==info['config']['model']
            assert raw['system_fingerprint'].endswith(info['config']['engine_commit'])
            text=raw['choices'][0]['message']['content'].strip()
            status,answer=parse(s,text)
        else:
            text,status,answer='','technical',None
        pos=s['prompt'].splitlines()[1][0]
        base_id=s.get('original_id',s['id'])
        before=previous[base_id]['raw']['choices'][0]['message']['content'].strip()
        rows.append(dict(original_id=base_id,version=s.get('version','original'),text=text,
                         status=status,choice=answer,first=text==pos,
                         changed=text!=before if status=='valid' else None))
    summary=[]
    for ver in ['original',*VERSIONS]:
        group=[r for r in rows if r['version']==ver]
        valid=[r for r in group if r['status']=='valid']
        assert len(group)==24 and len(set(q['original_id'] for q in group))==24
        summary.append(dict(version=ver,total=len(group),valid=len(valid),
                       jia=sum(r['text']=='甲' for r in valid),yi=sum(r['text']=='乙' for r in valid),
                       first=sum(r['first'] for r in valid),
                       variable=sum(r['choice']=='variable' for r in valid),
                       changed=sum(r['changed'] for r in valid)))
    dest=ROOT/'reports'/name
    dest.mkdir(exist_ok=True)
    emit_csv(dest/'labels.csv',rows)
    emit_csv(dest/'summary.csv',summary)
    print(summary)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('name')
    parser.add_argument('--score-only',action='store_true')
    args=parser.parse_args()
    if not args.score_only:
        generate(args.name)
    score(args.name)
