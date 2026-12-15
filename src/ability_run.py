"""Run one fixed screen locally. No gold answer or preceding response is sent."""
import argparse
import hashlib
import json
import platform
import subprocess
import time
from pathlib import Path
from ability_screen import ROOT, BASE, SIZES, dump, load, prompts, verify
from check import sha
from pilot import now

WORK = ROOT.parent/'work'


def checked_model(size):
    model = load(ROOT/'config/ability_weights.json')[size]
    for f in model['files']:
        p = WORK/f['name']
        with p.open('rb') as inp:
            if p.stat().st_size != f['bytes'] or hashlib.file_digest(inp, 'sha256').hexdigest() != f['sha256']:
                raise ValueError('Weight verification failed for '+p.name)
        print('Verified',p.name,flush=True)
    return model


def decode(raw, rows):
    records = []
    for line, q in zip(raw.splitlines(), rows, strict=True):
        key, seed, finish, hextext, tokens, ids = line.split('\t')
        assert key == q['id'] and int(seed)==q['seed']
        tok = list(map(int,tokens.split()))
        sampled = list(map(int,ids.split()))
        assert 1<=len(sampled)<=16 and finish in ('eog','length','newline')
        assert tok[:3]==[151644,8948,198] and tok[-5:]==[151645,198,151644,77091,198]
        assert tok.count(151644)==3 and tok.count(151645)==2
        answer = bytes.fromhex(hextext).decode('utf-8', errors='replace')
        records.append(dict(id=key, seed=int(seed), prompt_tokens=tok,
                            generated=sampled, finish=finish, hex=hextext, raw=answer))
    return records


def main(size, run):
    verify()
    if not run.isdecimal() or len(run)!=2:
        raise ValueError('Specify a two-digit run suffix')
    directory=BASE/f'{size}-{run}'
    if directory.exists():
        raise FileExistsError(directory)
    cfg=load(ROOT/'config/technical.json')
    model=checked_model(size)
    exe=WORK/'ability-batch'
    lib=WORK/'llama'
    assert sha(WORK/'engine.tar.gz')==cfg['linux_archive_sha256']
    version=subprocess.check_output([lib/'llama-server','--version'],stderr=subprocess.STDOUT,text=True)
    assert cfg['engine_commit'] in version
    rows=prompts()
    assert all(not set('\n\r\t').intersection(r['prompt']) for r in rows)
    inputs=''.join(f"{r['id']} {r['seed']} {r['prompt']}\n" for r in rows)
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    meta=dict(run=directory.name, start_utc=now(), size=size, weights=model, engine=version.strip(),
              manifest=sha(BASE/'manifest.json'), binary=sha(exe),
              libs={p.name:sha(p) for p in sorted(lib.glob('*.so')) if p.is_file()},
              compiler=subprocess.check_output(['g++','-dumpfullversion'],text=True).strip(),
              platform=platform.machine(), source_commit=commit, sampling=dict(
                  top_k=40,top_p=0.9,temperature=0.7,max_tokens=16,stop=['\n']),
              input_sha256=hashlib.sha256(inputs.encode()).hexdigest())
    directory.mkdir()
    (directory/'metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    started=time.monotonic()
    log=WORK/f'ability-{directory.name}.log'
    with log.open('x') as stream:
        process=subprocess.run([exe,lib,WORK/model['files'][0]['name']],input=inputs,
                               stderr=stream,stdout=subprocess.PIPE,text=True)
    if process.returncode:
        (directory/'failure.json').write_text(dump(dict(code=process.returncode,
            elapsed=time.monotonic()-started, end_utc=now(), partial=process.stdout))+'\n')
        raise RuntimeError('Runtime failed. Preserve this attempt.')
    raw=directory/'responses.jsonl'
    try:
        records=decode(process.stdout,rows)
    except Exception:
        (directory/'unparsed.tsv').write_text(process.stdout)
        raise
    raw.write_text(''.join(dump(row)+'\n' for row in records))
    result=dict(end_utc=now(),elapsed=round(time.monotonic()-started,3),
                responses=sha(raw),metadata=sha(directory/'metadata.json'),n=len(records))
    (directory/'complete.json').write_text(json.dumps(result,indent=2)+'\n')
    print(size,result,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('size',choices=SIZES)
    parser.add_argument('run')
    args=parser.parse_args()
    main(args.size,args.run)
