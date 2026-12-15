"""Independent input/output round-trip from archived token IDs. No inference."""
from pathlib import Path
import subprocess
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT.parent/'work'
BASE = ROOT/'results/ability-v1'
EXE = WORK/'ability-vocab'

def audit(size):
    raw = [json.loads(s) for s in (BASE/f'{size}-01/responses.jsonl').read_text().splitlines()]
    prompts = [json.loads(s) for s in (BASE/'prompts.jsonl').read_text().splitlines()]
    cfg = json.loads((ROOT/'config/ability_weights.json').read_text())[size]
    text = ''.join(' '.join(map(str,t))+'\n' for r in raw for t in [r['prompt_tokens'],r['generated']])
    decoded = subprocess.check_output([EXE,WORK/'llama',WORK/cfg['files'][0]['name']],
                                     input=text,text=True,stderr=subprocess.DEVNULL).splitlines()
    assert len(raw)==len(prompts)==100 and len(decoded)==200
    for q,r,p,a in zip(prompts,raw,decoded[::2],decoded[1::2],strict=True):
        chat=('<|im_start|>system\n'+q['system']+'<|im_end|>\n<|im_start|>user\n'+
              q['prompt']+'<|im_end|>\n<|im_start|>assistant\n')
        assert q['id']==r['id'] and p=='0 '+chat.encode().hex(),q['id']
        assert a==str(int(r['finish']=='eog'))+' '+r['hex'],r['id']
    print(size, 'verified 100 inputs and 100 raw outputs')

if __name__=='__main__':
    if not __debug__ or len(sys.argv)<2:
        raise SystemExit('Run without -O and specify one or more sizes, e.g. 7B')
    subprocess.run(['g++','-std=c++17','-O2','-I'+str(WORK/'ability-headers'),
                    ROOT/'src/ability/audit_tokens.cpp','-L'+str(WORK/'llama'),
                    '-Wl,-rpath,$ORIGIN/llama','-lllama','-lggml','-lggml-base','-o',EXE],check=True)
    for model_size in sys.argv[1:]:
        audit(model_size)
