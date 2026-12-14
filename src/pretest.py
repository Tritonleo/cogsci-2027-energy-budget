"""Run one frozen candidate pretest. Only sends local inference requests."""
import argparse
import concurrent.futures
import hashlib
import json
import platform
import re
import socket
import subprocess
import sys
import time
from pathlib import Path
from design import ROOT
from check import sha,verify
from pilot import now,call

def config(size):
    plan=json.loads((ROOT/'config/pretest.json').read_text())
    cfg=json.loads((ROOT/plan['baseline_inference']).read_text())
    entry=json.loads((ROOT/plan['weights']).read_text())['models'][plan['models'].index(size)]
    assert entry['repo']==f'Qwen/Qwen2.5-{size}-Instruct-GGUF'
    for field in ('file','sha256','model_repo','revision'):
        del cfg[field]
    cfg.update(stage=plan['stage'],model=f'Qwen2.5-{size}-Instruct-Q4_K_M',
               weights=entry,parallel=plan['parallel'])
    cfg['server_args'][1]=str(plan['parallel'])
    return plan,cfg

def request(url,cfg,r):
    body={'model':cfg['model'],'messages':[{'role':'system','content':r['system']},
          {'role':'user','content':r['prompt']}],'seed':r['seed'],**cfg['sampling']}
    record={'id':r['id'],'time_utc':now(),'seed':r['seed']}
    start=time.monotonic()
    try:
        record['raw']=call(url+'/v1/chat/completions',body)
    except (ValueError,OSError) as error:
        record['error']=str(error)
    record['elapsed_ms']=round(1000*(time.monotonic()-start),2)
    return record

def collect(url,cfg,rows,folder):
    start=time.monotonic()
    with (folder/'responses.jsonl').open('x',encoding='utf-8') as out:
        with concurrent.futures.ThreadPoolExecutor(cfg['parallel']) as pool:
            for i,record in enumerate(pool.map(lambda r:request(url,cfg,r),rows),1):
                out.write(json.dumps(record,ensure_ascii=False)+'\n')
                out.flush()
                if i==1 or i%24==0:
                    print(cfg['model'],i,round(time.monotonic()-start,2),'s',record.get('error','ok'),flush=True)
    return time.monotonic()-start

def main(size,run):
    if not __debug__ or not re.fullmatch('pre-[a-z0-9-]+',run):
        raise ValueError('Use assertions and a unique pre- run ID')
    plan,cfg=config(size)
    work=ROOT.parent/'work'
    source=ROOT/plan['source']
    for p,expected in json.loads((source.parent/'manifest.json').read_text())['sha256'].items():
        assert sha(ROOT/p)==expected,p
    rows=[json.loads(l) for l in source.read_text().splitlines()]
    verify(rows,True)
    for f in cfg['weights']['files']:
        path=work/f['name']
        with path.open('rb') as fh:
            assert path.stat().st_size==f['bytes'] and hashlib.file_digest(fh,'sha256').hexdigest()==f['sha256']
    model=work/cfg['weights']['files'][0]['name']
    server=work/'llama/llama-server'
    version=subprocess.check_output([server,'--version'],stderr=subprocess.STDOUT,text=True)
    assert cfg['engine_commit'] in version and sha(work/'engine.tar.gz')==cfg['linux_archive_sha256']
    assert sha(server)==json.loads((ROOT/'results/tech-20261214-01/metadata.json').read_text())['server_sha256']
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    command=[str(server),'-m',str(model),'--alias',cfg['model'],'--host','127.0.0.1',
             '--port',str(port),*cfg['server_args']]
    folder=ROOT/'results'/run
    folder.mkdir(exist_ok=False)
    meta={'run_id':run,'start_utc':now(),'config':cfg,'version':version.strip(),
          'system':platform.system(),'arch':platform.machine(),'python':sys.version.split()[0],
          'server_sha256':sha(server),'script_sha256':sha(Path(__file__)),
          'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'plan_sha256':sha(ROOT/'config/pretest.json'),
          'prompts_sha256':sha(source),'technical_only':True}
    (folder/'metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    with (work/(run+'.log')).open('x') as log:
        proc=subprocess.Popen(command,stdout=log,stderr=log)
        try:
            for _ in range(240):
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
            elapsed=collect(url,cfg,rows,folder)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    (folder/'complete.json').write_text(json.dumps(dict(end_utc=now(),wall_collection_s=round(elapsed,3),
        responses_sha256=sha(folder/'responses.jsonl'),n=len(rows)),indent=2)+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('size',choices=['1.5B','3B','7B'])
    parser.add_argument('run')
    main(**vars(parser.parse_args()))
