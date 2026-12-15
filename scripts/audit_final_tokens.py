"""Read-only comparison of saved token IDs against the actual prompts and replies."""
from pathlib import Path
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parent/'work'
BASE=ROOT/'results/final-check'


def report():
    if not __debug__:
        raise ValueError('Assertions required')
    records=[json.loads(s) for s in (BASE/'qwen32-01/responses.jsonl').read_text().splitlines()]
    prompts=[json.loads(s) for s in (BASE/'prompts.jsonl').read_text().splitlines()]
    model=json.loads((ROOT/'config/ability_weights.json').read_text())['32B']['files'][0]['name']
    binary=WORK/'final-check-audit'
    subprocess.run(['g++','-std=c++17','-O2','-I'+str(WORK/'ability-headers'),
                    ROOT/'src/ability/audit_tokens.cpp','-L'+str(WORK/'llama'),
                    '-Wl,-rpath,$ORIGIN/llama','-lllama','-lggml','-lggml-base','-o',binary],check=True)
    ids=''.join(' '.join(map(str,t))+'\n' for r in records for t in [r['prompt_tokens'],r['generated']])
    decoded=subprocess.check_output([binary,WORK/'llama',WORK/model],
                                    input=ids,text=True,stderr=subprocess.DEVNULL).splitlines()
    assert len(decoded)==144
    for q,r,x,y in zip(prompts,records,decoded[::2],decoded[1::2],strict=True):
        p=('<|im_start|>system\n'+q['system']+'<|im_end|>\n<|im_start|>user\n'+
           q['prompt']+'<|im_end|>\n<|im_start|>assistant\n')
        assert x=='0 '+p.encode().hex() and r['id']==q['id']
        assert y==str(int(r['finish']=='eog'))+' '+r['hex']
    print('Verified 72 prompts and 72 raw generations from the GGUF token vocabulary.')


if __name__=='__main__':
    report()
