"""Run one local 32B qualification batch with the preceding verified engine."""
import hashlib
import json
import subprocess
import time

from ability_run import checked_model, decode, WORK
from ability_screen import BASE as PREVIOUS
from final_check import ROOT, BASE, verify, questions, sha, load, dump, check_answers
from pilot import now

LOCAL=BASE/'qwen32-01'


def main():
    verify()
    if LOCAL.exists():
        raise FileExistsError(LOCAL)
    old=load(PREVIOUS/'32B-01/metadata.json')
    assert old['weights']==checked_model('32B')
    exe=WORK/'ability-batch'
    lib=WORK/'llama'
    assert sha(exe)==old['binary']
    assert all(sha(lib/n)==v for n,v in old['libs'].items())
    rows=questions()
    inputs=''.join(f"{r['id']} {r['seed']} {r['prompt']}\n" for r in rows)
    assert len(inputs.splitlines())==72
    start=time.monotonic()
    meta={k:old[k] for k in ['weights','engine','binary','libs','sampling','platform']}
    meta.update(start_utc=now(),manifest=sha(BASE/'manifest.json'),run=LOCAL.name,
                input_sha256=hashlib.sha256(inputs.encode()).hexdigest(),
                source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())
    LOCAL.mkdir()
    (LOCAL/'metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    with (WORK/'final-check-32b-01.log').open('x') as log:
        proc=subprocess.run([exe,lib,WORK/old['weights']['files'][0]['name']],input=inputs,
                            stdout=subprocess.PIPE,stderr=log,text=True)
    if proc.returncode:
        (LOCAL/'failure.json').write_text(dump(dict(code=proc.returncode,partial=proc.stdout))+'\n')
        raise RuntimeError('Inference stopped')
    try:
        records=decode(proc.stdout,rows)
    except Exception:
        (LOCAL/'unparsed.tsv').write_text(proc.stdout)
        raise
    raw=LOCAL/'responses.jsonl'
    raw.write_text(''.join(dump(r)+'\n' for r in records))
    summary=dict(end_utc=now(),elapsed=round(time.monotonic()-start,3),n=len(records),
                 responses=sha(raw),metadata=sha(LOCAL/'metadata.json'))
    (LOCAL/'complete.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(check_answers('qwen32',records)[3])


if __name__=='__main__':
    main()
