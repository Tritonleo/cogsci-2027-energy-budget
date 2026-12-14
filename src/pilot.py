"""Local technical pilot only. Refuse to overwrite a prior run."""
import argparse
import datetime
import json
import platform
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from design import ROOT
from check import sha,verify

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def call(url, body=None):
    data = None if body is None else json.dumps(body,ensure_ascii=False).encode()
    request=urllib.request.Request(url,data=data,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.load(response)

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--work',type=Path,default=ROOT.parent/'work')
    a.add_argument('--run',required=True)
    args=a.parse_args()
    if not re.fullmatch('tech-[a-z0-9-]+',args.run):
        raise ValueError('Expected tech- and lowercase letters, numbers or hyphens')
    base=ROOT/'results/design-v1.3'
    cf=ROOT/'config/technical.json'
    cfg=json.loads(cf.read_text())
    for p,expected in json.loads((base/'manifest.json').read_text())['sha256'].items():
        if sha(ROOT/p)!=expected:
            raise RuntimeError(f'Material version mismatch: {p}')
    rows=[json.loads(l) for l in (base/'pilot.jsonl').read_text().splitlines()]
    verify(rows,True)
    work=args.work.resolve()
    model=work/cfg['file']
    server=work/'llama/llama-server'
    if sha(model)!=cfg['sha256'] or sha(work/'engine.tar.gz')!=cfg['linux_archive_sha256']:
        raise RuntimeError('Unexpected model or engine')
    version=subprocess.check_output([server,'--version'],stderr=subprocess.STDOUT,text=True)
    if cfg['engine_commit'] not in version:
        raise RuntimeError('Unexpected engine build')
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    command=[str(server),'-m',str(model),'--alias',cfg['model'],'--host','127.0.0.1',
             '--port',str(port),*cfg['server_args']]
    folder=ROOT/'results'/args.run
    folder.mkdir(exist_ok=False)
    meta={'run_id':args.run,'start_utc':now(),'config':cfg,'version':version.strip(),
          'system':platform.system(),'arch':platform.machine(),'python':sys.version.split()[0],
          'server_sha256':sha(server),'script_sha256':sha(Path(__file__)),
          'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'prompts_sha256':sha(base/'pilot.jsonl'),'technical_only':True}
    (folder/'metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    with (work/(args.run+'.log')).open('x') as log:
        proc=subprocess.Popen(command,stdout=log,stderr=log)
        try:
            for _ in range(120):
                if proc.poll() is not None:
                    raise RuntimeError('Local server failed on startup, check log')
                try:
                    if call(url+'/health').get('status')=='ok':
                        break
                except OSError:
                    pass
                time.sleep(0.5)
            else:
                raise RuntimeError('Startup timed out')
            with (folder/'responses.jsonl').open('x',encoding='utf-8') as out:
                for idx,r in enumerate(rows,1):
                    body={'model':cfg['model'],'messages':[{'role':'system','content':r['system']},
                          {'role':'user','content':r['prompt']}],'seed':r['seed'],**cfg['sampling']}
                    record={'id':r['id'],'time_utc':now(),'seed':r['seed']}
                    start=time.monotonic()
                    try:
                        record['raw']=call(url+'/v1/chat/completions',body)
                    except (ValueError,OSError) as error:
                        record['error']=str(error)
                    record['elapsed_ms']=round(1000*(time.monotonic()-start),2)
                    out.write(json.dumps(record,ensure_ascii=False)+'\n')
                    out.flush()
                    if idx==1 or idx%24==0:
                        print(idx, record['elapsed_ms'],record.get('error','ok'),flush=True)
                    if 'error' in record and (idx==1 or proc.poll() is not None):
                        raise RuntimeError('Technical error, stop and preserve log')
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    (folder/'complete.json').write_text(json.dumps(dict(end_utc=now(),
        responses_sha256=sha(folder/'responses.jsonl'),n=len(rows)),indent=2)+'\n')

if __name__=='__main__':
    main()
