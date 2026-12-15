"""One separate low-effort Flash trial. Never store the reasoning text."""
import concurrent.futures
import getpass
import hashlib
import json
import re
import subprocess
import sys
import time

from ability_screen import ROOT, dump, load
from check import sha
from deepseek_qualify import FOLDER, ORIGIN, LIMIT, MODELS, send, price
from final_check import BASE, verify, check_answers
from pilot import now
from qualification_scoring import phases, qualification, tech_score
from report_qualification import load_trial

DIR=BASE/'flash-low-01'
MODEL=MODELS[0]
NAME='deepseek-flash-low'
SETTINGS={'model':MODEL,'thinking':{'type':'enabled'},'reasoning_effort':'low',
          'max_tokens':1024,'stream':False}
SOURCES=['src/flash_low.py','src/deepseek_qualify.py','src/qualification_scoring.py',
         'docs/flash_low_addendum.md','results/final-check/manifest.json',
         'results/final-check/api-01/complete.json']


def initial_cost():
    return sum(price(m,r) for m,runs in load_trial().items()
               for rows in runs.values() for r in rows)


def estimate(q):
    return (len(q['prompt'].encode())+len(q['system'].encode())+128)*2+8*SETTINGS['max_tokens']


def replies(rs):
    # Strict whole final message. Never use a partial answer.
    return [dict(id=r['id'],raw=r['raw'].strip() if r['finish']=='stop' and
            len(r['raw'].strip().splitlines())==1 else '') for r in rs]


def one(key,task,q):
    body=dict(SETTINGS,messages=[{'role':'system','content':q['system']},
                                 {'role':'user','content':q['prompt']}])
    r=dict(phase=task,id=q['id'],requested=MODEL,time_utc=now())
    start=time.monotonic()
    status,data=send(key,body)
    r.update(status=status,elapsed_ms=round(1000*(time.monotonic()-start)))
    if status!=200:
        return r
    try:
        choice=data['choices'][0]
        content=choice['message']['content'] or ''
        usage=data['usage']
        # Only use the count supplied for reasoning, never intermediate content.
        count=(usage.get('completion_tokens_details') or {}).get('reasoning_tokens')
        assert isinstance(content,str) and key not in content
        assert re.search(r'sk-[a-zA-Z0-9_-]{16,}',content) is None
        assert re.fullmatch(r'deepseek-[a-z0-9.-]{1,80}',data['model'],re.I)
        r.update(served=data['model'],raw=content,finish=choice['finish_reason'],
                 input=int(usage['prompt_tokens']),output=int(usage['completion_tokens']),
                 cached=int(usage.get('prompt_cache_hit_tokens',0)),
                 reasoning=None if count is None else int(count),
                 response_hash=hashlib.sha256(data['id'].encode()).hexdigest())
        assert 0<=r['cached']<=r['input'] and 0<=r['output']<=SETTINGS['max_tokens']
        assert key not in dump(r)
        return r
    except (KeyError,ValueError,IndexError,AssertionError,TypeError):
        return dict(id=q['id'],status=200,unexpected=True)


def run_phase(key,task,qs,budget):
    rows=[]
    with (DIR/(task+'.jsonl')).open('x') as f, concurrent.futures.ThreadPoolExecutor(5) as pool:
        while len(rows)<len(qs):
            idx=len(rows)
            group=qs[idx:idx+(5 if idx else 1)]
            while group and sum(estimate(q) for q in group)>budget[0]:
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
                used=price(MODEL,r)
                budget[0]-=used
                if budget[0]<0 or used>estimate(q):
                    raise RuntimeError('budget guard')
            rows.extend(added)
            if idx==0 or len(rows)%20==1 or len(rows)==len(qs):
                print(task,len(rows),'/',len(qs),'total upper CNY',round((LIMIT-budget[0])/1e6,5),flush=True)
    return replies(rows)


def pilot(key,budget):
    tasks=phases()
    a=run_phase(key,'check',tasks['check'],budget)
    s=check_answers(NAME,a)[-1]
    print(s,flush=True)
    if not s['passed']:
        return 'check_failed'
    b=run_phase(key,'screen',tasks['screen'],budget)
    ok,_,_,_,s=qualification(NAME,a,b)
    print(s,flush=True)
    if not ok:
        return 'screen_failed'
    t=run_phase(key,'technical',tasks['technical'],budget)
    s=tech_score(NAME,t)[1]
    print(s,flush=True)
    return 'qualified' if s['passed'] else 'technical_failed'


def main():
    verify()
    if DIR.exists() or not sys.stdin.isatty():
        raise SystemExit('Protected interactive terminal and new run required')
    prior=initial_cost()
    assert prior==load(FOLDER/'complete.json')['estimated_upper_micro_cny']
    budget=[LIMIT-prior]
    key=getpass.getpass('DeepSeek API key (hidden): ')
    if not key or any(c.isspace() for c in key):
        raise SystemExit('Invalid input')
    meta=dict(endpoint=ORIGIN,settings=SETTINGS,previous_micro_cny=prior,
              start_utc=now(),source_hashes={p:sha(ROOT/p) for p in SOURCES},
              source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())
    DIR.mkdir()
    (DIR/'metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    try:
        outcome=pilot(key,budget)
    except RuntimeError as exc:
        print(str(exc),flush=True)
        raise SystemExit(2)
    finally:
        del key
    end=dict(outcome=outcome,end_utc=now(),estimated_total_upper_micro_cny=LIMIT-budget[0],
             sha256={p.name:sha(p) for p in sorted(DIR.iterdir())})
    (DIR/'complete.json').write_text(json.dumps(end,indent=2)+'\n')
    print(outcome,'estimated total upper CNY',(LIMIT-budget[0])/1e6)


if __name__=='__main__':
    main()
