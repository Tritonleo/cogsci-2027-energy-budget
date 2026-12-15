"""Small opt-in API pilot. Only connects to the official endpoint, no redirects or saved key."""
import concurrent.futures
import getpass
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

from ability_screen import ROOT, dump, load
from check import sha
from final_check import BASE, verify
from pilot import now
from qualification_scoring import LOCAL, local, phases, qualification, tech_score

ORIGIN='https://api.deepseek.com'
MODELS=('deepseek-flash','deepseek-v4-pro')
RATES={MODELS[0]:(2,8),MODELS[1]:(9,27)}
SETTINGS={'temperature':0.7,'top_p':0.9,'max_tokens':16,'stream':False,
          'thinking':{'type':'disabled'},'stop':['\n']}
LIMIT=1000000  # micro-yuan, peak price with every input token a cache miss
FOLDER=BASE/'api-01'


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def payload(model,q):
    assert model in MODELS
    return dict(model=model,messages=[{'role':'system','content':q['system']},
                                      {'role':'user','content':q['prompt']}],**SETTINGS)


def send(key,body=None):
    url=ORIGIN+('/models' if body is None else '/chat/completions')
    req=urllib.request.Request(url,data=None if body is None else dump(body).encode('utf-8'),
           headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    try:
        with urllib.request.build_opener(NoRedirect).open(req,timeout=65) as r:
            return 200,json.load(r)
    except urllib.error.HTTPError as exc:
        return exc.code,None
    except (OSError,ValueError,TimeoutError):
        return 0,None


def price(model,record):
    a,b=RATES[model]
    return record['input']*a+record['output']*b


def bound(model,q):
    # Inclusive byte reserve for text, plus fixed two-message template allowance.
    return (len(q['system'].encode())+len(q['prompt'].encode())+128)*RATES[model][0]+16*RATES[model][1]


def run_one(key,model,phase,q):
    start=time.monotonic()
    rec=dict(phase=phase,id=q['id'],requested=model,time_utc=now())
    status,data=send(key,payload(model,q))
    rec.update(status=status,elapsed_ms=round((time.monotonic()-start)*1000))
    if status!=200:
        return rec
    try:
        choice=data['choices'][0]
        usage=data['usage']
        text=choice['message']['content']
        if not isinstance(text,str) or key in text or re.search(r'sk-[a-zA-Z0-9_-]{16,}',text):
            raise ValueError('unusable completion')
        if not re.fullmatch(r'deepseek-[a-z0-9.-]{1,80}',data['model'],re.I):
            raise ValueError('unexpected model')
        rec.update(served=data['model'],raw=text,finish=choice['finish_reason'],
                   response_hash=hashlib.sha256(data['id'].encode()).hexdigest(),
                   input=int(usage['prompt_tokens']),output=int(usage['completion_tokens']),
                   cached=int(usage.get('prompt_cache_hit_tokens',0)),
                   reasoning=int((usage.get('completion_tokens_details') or {}).get('reasoning_tokens',0)))
        if choice['message'].get('reasoning_content') or rec['reasoning'] or rec['output']>16:
            rec['unexpected']=True
        assert 0<=rec['cached']<=rec['input'] and rec['output']>=0
        assert key not in dump(rec)
    except (KeyError,IndexError,TypeError,ValueError,AssertionError):
        return {'phase':phase,'id':q['id'],'requested':model,'status':200,'unexpected':True}
    return rec


def run_phase(key,model,phase,rows,budget):
    target=FOLDER/model
    target.mkdir(exist_ok=True)
    file=target/(phase+'.jsonl')
    obtained=[]
    with file.open('x') as out, concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        while len(obtained)<len(rows):
            i=len(obtained)
            group=rows[i:i+(1 if not i else 4)]
            if sum(bound(model,q) for q in group)>budget[0]:
                raise RuntimeError('Pilot budget reached')
            records=list(pool.map(lambda q:run_one(key,model,phase,q),group))
            for r in records:
                out.write(dump(r)+'\n')
            out.flush()
            for r,q in zip(records,group,strict=True):
                if r['status']!=200 or r.get('unexpected'):
                    raise RuntimeError('Technical stop, HTTP '+str(r['status']))
                budget[0]-=price(model,r)
                if price(model,r)>bound(model,q) or budget[0]<0:
                    raise RuntimeError('Price guard')
            obtained.extend(records)
            if (len(obtained)-1)%24==0 or len(obtained)==len(rows):
                print(model,phase,len(obtained),'of',len(rows),flush=True)
    return obtained


def perform(key,available):
    tests=phases()
    budget=[LIMIT]
    for model in MODELS:
        if model not in available:
            print('Unavailable model',model,flush=True)
            continue
        check=run_phase(key,model,'check',tests['check'],budget)
        skills=run_phase(key,model,'screen',tests['screen'],budget)
        passed,result,_,_,screen=qualification(model,check,skills)
        print(result,screen,flush=True)
        if passed:
            tech=run_phase(key,model,'technical',tests['technical'],budget)
            _,last=tech_score(model,tech)
            print(last,flush=True)
            if last['passed']:
                break
    return LIMIT-budget[0]


def main():
    verify()
    if FOLDER.exists() or not sys.stdin.isatty():
        raise SystemExit('New run and a protected interactive terminal required')
    # Listing deployments is a no-generation preflight. No paid request before the gate.
    if (LOCAL/'complete.json').exists() and local()[-1]['passed']:
        raise SystemExit('Local check passed, no automatic model replacement')
    key=getpass.getpass('DeepSeek API key (hidden): ')
    if not key or any(ch.isspace() for ch in key):
        raise SystemExit('Invalid input')
    status,models=send(key)
    print('Model listing HTTP',status,flush=True)
    if status!=200:
        raise SystemExit('Authentication or transport unavailable')
    available=[s for s in MODELS if s in [m.get('id') for m in models.get('data',[])]]
    print('Available candidates',available,flush=True)
    if not available:
        raise SystemExit('No planned deployment available')
    if '--wait' in sys.argv:
        start=time.monotonic()
        while not (LOCAL/'complete.json').exists():
            if time.monotonic()-start>=1500 or (LOCAL/'failure.json').exists():
                raise SystemExit('No local result available, no charges')
            time.sleep(4)
    if not (LOCAL/'complete.json').exists() or local()[-1]['passed']:
        raise SystemExit('Local qualification does not permit a paid trial')
    FOLDER.mkdir()
    commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True,cwd=ROOT).strip()
    meta=dict(start_utc=now(),source_commit=commit,endpoint=ORIGIN,available=available,
              settings=SETTINGS,price_per_million_cny=RATES,budget_micro_cny=LIMIT,
              manifest=sha(BASE/'manifest.json'),script=sha(Path(__file__)),
              scorer=sha(ROOT/'src/qualification_scoring.py'),provider_seed=None)
    (FOLDER/'metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    try:
        cost=perform(key,available)
    except RuntimeError as error:
        print(str(error),flush=True)
        raise SystemExit(2)
    finally:
        del key
    paths=[FOLDER/'metadata.json',*sorted(FOLDER.glob('*/*.jsonl'))]
    done=dict(end_utc=now(),estimated_upper_micro_cny=cost,
              sha256={str(p.relative_to(FOLDER)):sha(p) for p in paths})
    (FOLDER/'complete.json').write_text(json.dumps(done,indent=2)+'\n')
    print('Estimated peak cost at most',cost/1000000,'CNY',flush=True)


if __name__=='__main__':
    main()
