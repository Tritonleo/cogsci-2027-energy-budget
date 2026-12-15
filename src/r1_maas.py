"""Exploratory qualification run for DeepSeek-R1 via the BJMOMA MaaS gateway.

R1 returns its reasoning inline inside <think>...</think> tags in the content
field (the gateway does not separate reasoning_content). Per project rules we
never store reasoning text: we strip the think block in memory, keep only the
final answer as `raw`, and record only counts (think_chars) for behaviour.

Reuses the frozen 72 paired-check items. Exploratory screening, not formal
data. Token from the environment only, never stored.
"""
import concurrent.futures
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

from ability_screen import ROOT, dump
from check import sha
from final_check import BASE
from pilot import now
from qualification_scoring import phases

ORIGIN='https://www.mobileopentokenaccess.com/maas/ai/aiFactoryServer/v1/apis/1'
MODEL='deepseek-r1-sup2026061701'
NAME='deepseek-r1-maas'
SETTINGS={'model':MODEL,'stream':False}
# Conservative peak price for DeepSeek-R1 (4 CNY/M in, 16 CNY/M out); the
# gateway does not expose its own metering.
RATES=(4,16)
LIMIT=3_000_000  # micro-CNY upper bound
DIR=BASE/'r1-maas-01'
THINK=re.compile(r'<think>.*?</think>', re.S)


def strip_think(content):
    """Strip the <think>...</think> block in memory; never persist it."""
    cleaned=THINK.sub('', content or '')
    return cleaned.strip()


def price(record):
    return record['input']*RATES[0]+record['output']*RATES[1]


def bound(q, max_out=2500):
    return (len(q['system'].encode())+len(q['prompt'].encode())+128)*RATES[0]+max_out*RATES[1]


def one(key, task, q, attempt=0):
    body=dict(SETTINGS,messages=[{'role':'system','content':q['system']},
                                 {'role':'user','content':q['prompt']}])
    rec=dict(phase=task,id=q['id'],requested=MODEL,time_utc=now())
    start=time.monotonic()
    req=urllib.request.Request(ORIGIN+'/v1/chat/completions',
                               headers={'Authorization':'Bearer '+key,
                                        'Content-Type':'application/json'},
                               data=dump(body).encode('utf-8'),method='POST')
    try:
        with urllib.request.urlopen(req,timeout=240) as r:
            raw=r.read()
            if r.headers.get('Content-Encoding')=='gzip':
                raw=gzip.decompress(raw)
        rec['status']=200
        data=json.loads(raw.decode('utf-8'))
    except urllib.error.HTTPError as exc:
        if exc.code in (429,500,502,503) and attempt<3:
            time.sleep(4.0*(attempt+1))
            return one(key,task,q,attempt+1)
        rec.update(status=exc.code,elapsed_ms=round(1000*(time.monotonic()-start)),
                   error=exc.read().decode('utf-8','ignore')[:200])
        return rec
    except (OSError,ValueError,TimeoutError,UnicodeDecodeError) as exc:
        if attempt<3:
            time.sleep(4.0*(attempt+1))
            return one(key,task,q,attempt+1)
        rec.update(status=0,elapsed_ms=round(1000*(time.monotonic()-start)),
                   error='%s: %s'%(type(exc).__name__,str(exc)[:200]))
        return rec
    rec['elapsed_ms']=round(1000*(time.monotonic()-start))
    try:
        choice=data['choices'][0]
        usage=data['usage']
        content=choice['message']['content'] or ''
        assert isinstance(content,str) and key not in content
        assert re.search(r'sk-[a-zA-Z0-9_-]{16,}',content) is None
        served=data['model']
        assert isinstance(served,str) and served
        # Strip reasoning in memory; only the final answer is stored.
        final=strip_think(content)
        think_chars=len(content)-len(final)
        rec.update(served=served,raw=final,finish=choice['finish_reason'],
                   think_chars=think_chars,
                   response_hash=hashlib.sha256(data['id'].encode()).hexdigest(),
                   input=int(usage['prompt_tokens']),output=int(usage['completion_tokens']),
                   cached=int(usage.get('prompt_cache_hit_tokens',0)))
        assert 0<=rec['cached']<=rec['input'] and rec['output']>=0
        assert key not in dump(rec)
        return rec
    except (KeyError,IndexError,TypeError,ValueError,AssertionError):
        return dict(phase=task,id=q['id'],requested=MODEL,status=200,unexpected=True)


def run_phase(key,task,qs,budget,resume=False):
    rows=[]
    file=DIR/(task+'.jsonl')
    mode='a' if file.exists() else 'x'
    with file.open(mode,encoding='utf-8') as f:
        if resume and file.exists() and file.stat().st_size>0:
            done={json.loads(s)['id'] for s in file.read_text().splitlines()}
            qs=[q for q in qs if q['id'] not in done]
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            while len(qs)>0:
                group=qs[:2]
                while group and sum(bound(q) for q in group)>budget[0]:
                    group=group[:-1]
                if not group:
                    raise RuntimeError('budget')
                added=list(pool.map(lambda q:one(key,task,q),group))
                for r in added:
                    f.write(dump(r)+'\n')
                f.flush()
                for q,r in zip(group,added,strict=True):
                    if r['status']!=200 or r.get('unexpected'):
                        raise RuntimeError('transport HTTP '+str(r['status']))
                    used=price(r)
                    budget[0]-=used
                    if budget[0]<0 or used>bound(q):
                        raise RuntimeError('budget guard')
                rows.extend(added)
                qs=qs[len(group):]
                if len(rows)%18==0 or not qs:
                    print(task,len(rows),'done','upper CNY',round((LIMIT-budget[0])/1e6,5),flush=True)
    return rows


def main():
    key=os.environ.pop('V3_MAAS_TOKEN','')
    if not key or any(c.isspace() for c in key):
        raise SystemExit('V3_MAAS_TOKEN required in the environment (never stored)')
    budget=[LIMIT]
    if not DIR.exists():
        DIR.mkdir()
        meta=dict(endpoint=ORIGIN,settings=SETTINGS,model=NAME,start_utc=now(),
                  price_per_million_cny=dict(input=RATES[0],output=RATES[1]),
                  budget_micro_cny=LIMIT,provider_seed=None,
                  source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                  manifest=sha(BASE/'manifest.json'),script=sha(__import__('pathlib').Path(__file__)))
        (DIR/'metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    outcome='incomplete'
    try:
        check=run_phase(key,'check',phases()['check'],budget,resume=True)
        # Score against the complete file, aligned by id (resume appends at
        # the end, so file order may differ from the frozen question order).
        all_rows=[json.loads(s) for s in (DIR/'check.jsonl').read_text().splitlines()]
        byid={r['id']:r for r in all_rows}
        assert len(byid)==len(phases()['check']), len(byid)
        from final_check import check_answers
        records=[byid[q['id']] for q in phases()['check']]
        summary=check_answers(NAME,[dict(id=r['id'],raw=r['raw']) for r in records])[-1]
        print('CHECK',json.dumps(summary,ensure_ascii=False),flush=True)
        outcome='check_done'
    except RuntimeError as exc:
        print(str(exc),flush=True)
        outcome='aborted'
    end=dict(outcome=outcome,end_utc=now(),estimated_upper_micro_cny=LIMIT-budget[0],
             sha256={p.name:sha(p) for p in sorted(DIR.iterdir()) if p.suffix in ('.jsonl','.json')})
    (DIR/'complete.json').write_text(json.dumps(end,indent=2)+'\n')
    print(outcome,'estimated upper CNY',(LIMIT-budget[0])/1e6,flush=True)


if __name__=='__main__':
    main()
