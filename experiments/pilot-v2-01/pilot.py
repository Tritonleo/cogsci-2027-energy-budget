"""Exact three-arm technical pilot. No model SDK, redirects, retries or reasoning traces."""
import argparse, concurrent.futures as cf, datetime as dt, fcntl, hashlib, itertools
import json, os, random, re, subprocess, time
from pathlib import Path
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.error import HTTPError

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RUN='pilot-v2-01'
BASE=ROOT/'results'/RUN
PLAN=HERE/'manifest.json'
ITEMS=HERE.parent/'proposal-v2'/'pilot_preview.jsonl'
API='https://api.deepseek.com'
MODEL='deepseek-flash'
CONFIGS=['off','low','high']
SEED=20261216
CAP=4_000_000
HOLD=1536*2+2048*8
N=180


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def encode(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'))


def digest(b):
    return hashlib.sha256(b).hexdigest()


def sha(path):
    return digest(path.read_bytes())


def rows(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def write_new(path,obj):
    with path.open('x') as f:
        f.write(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')


def settings(c):
    assert c in CONFIGS
    base=dict(model=MODEL,thinking={'type':'disabled' if c=='off' else 'enabled'},
              stream=False,max_tokens=2048,top_p=1)
    if c!='off':
        base['reasoning_effort']=c
    return base


def schedule():
    q=rows(ITEMS)
    assert len(q)==60 and len({s['prompt'] for s in q})==60
    orders=list(itertools.permutations(CONFIGS))*10
    random.Random(SEED).shuffle(orders)
    jobs=[]
    for num,(s,order) in enumerate(zip(q,orders,strict=True),1):
        for c in order:
            body=dict(**settings(c),messages=[dict(role=k,content=s[key]) for k,key in
                                              [('system','system'),('user','prompt')]])
            assert len(encode(body).encode())+128<=1536
            jobs.append((f'{num:02d}-{c}',body))
    return jobs


def manifest():
    jobs=schedule()
    assert len(jobs)==N and N*HOLD<=CAP
    files=[ITEMS,HERE/'pilot.py',HERE/'score.py',ROOT/'docs/protocol_v2_proposal.md',
           ROOT/'docs/pilot_v2_01.md',HERE.parent/'proposal-v2'/'candidate.jsonl']
    return dict(run=RUN,seed=SEED,source={str(f.relative_to(ROOT)):sha(f) for f in files},
                api=API,configs={c:settings(c) for c in CONFIGS},request_count=N,
                cap_micro_cny=CAP,peak_rates=[2,8],per_request_micro_cny=HOLD,
                upper_micro_cny=N*HOLD,order=[k for k,_ in jobs],
                payload_digest=digest(encode(jobs).encode()))


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def send(key,body=None):
    request=Request(API+('/models' if body is None else '/chat/completions'),
                    data=None if body is None else encode(body).encode(),
                    headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    try:
        with build_opener(NoRedirect).open(request,timeout=150) as r:
            return r.status,json.load(r)
    except HTTPError as e:
        return e.code,None
    except (OSError,ValueError,TimeoutError):
        return 0,None


def getkey():
    key=os.environ.pop('DEEPSEEK_API_KEY','')
    if not key or any(c.isspace() for c in key):
        raise SystemExit('Missing protected DEEPSEEK_API_KEY binding. No requests sent.')
    return key


def verify_access(key):
    status,meta=send(key)
    if status!=200 or MODEL not in {m.get('id') for m in meta.get('data',[])}:
        raise SystemExit(f'GET /models rejected or alias not listed (HTTP {status}). No generation.')
    print('Verified official API access and alias.',flush=True)


def request_one(key,job):
    idx,body=job
    rec=dict(id=idx,start_utc=now(),payload_sha256=digest(encode(body).encode()))
    then=time.monotonic()
    code,data=send(key,body)
    rec.update(status=code,elapsed_ms=round(1000*(time.monotonic()-then)))
    if code!=200:
        return rec
    try:
        response=data['choices'][0]
        raw=response['message']['content'] or ''
        usage=data['usage']
        if not isinstance(raw,str) or key in raw or re.search(r'sk-[A-Za-z0-9_-]{12,}',raw):
            raise ValueError
        if not re.fullmatch(r'deepseek-[a-z0-9.-]{1,80}',data['model']):
            raise ValueError
        if not re.fullmatch('[a-z_]{1,32}',response['finish_reason']):
            raise ValueError
        tok=(usage.get('completion_tokens_details') or {}).get('reasoning_tokens')
        inp=int(usage['prompt_tokens'])
        out=int(usage['completion_tokens'])
        hit=int(usage.get('prompt_cache_hit_tokens',0))
        if not (0<=hit<=inp<=1536 and 0<=out<=2048 and (tok is None or 0<=int(tok)<=out)):
            raise ValueError
        rec.update(served=data['model'],finish=response['finish_reason'],raw=raw,
                   input=inp,output=out,cached=hit,reasoning=None if tok is None else int(tok),
                   response_hash=digest(data['id'].encode()),peak_micro_cny=2*inp+8*out)
    except (KeyError,IndexError,ValueError,TypeError,AttributeError):
        rec.update(unverified=True)
    return rec


def collect(key,folder=BASE):
    # A reservation is permanent, including failures. Never reissue an uncertain request.
    directory=folder
    directory.mkdir(exist_ok=True,parents=True)
    with (directory/'journal.jsonl').open('a+') as log:
        fcntl.flock(log,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (folder/'complete.json').exists():
            raise SystemExit('Already complete')
        records=rows(directory/'journal.jsonl')
        held=[x['id'] for x in records if x['event']=='hold']
        done=[x for x in records if x['event']=='reply']
        jobs=schedule()
        if held!=[k for k,_ in jobs[:len(held)]] or held!=[r['id'] for r in done]:
            raise SystemExit('Pending requests or invalid order. Manual reconciliation needed.')
        if any(r.get('served')!=MODEL for r in done):
            raise SystemExit('Incompatible response on file. Check run before any further work.')
        meta=folder/'metadata.json'
        if not meta.exists():
            write_new(meta,dict(run=RUN,start_utc=now(),manifest=sha(PLAN),
                      commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                      provider='DeepSeek official API',snapshot_advertised='V4.1-Flash-1214',
                      quantization='not disclosed'))
        if json.loads(meta.read_text())['manifest']!=sha(PLAN):
            raise SystemExit('Manifest changed')
        while len(held)<N:
            count=3 if not held else min(9,N-len(held))
            batch=jobs[len(held):len(held)+count]
            if (len(held)+count)*HOLD>CAP:
                raise SystemExit('Budget exhausted before sending')
            for k,_ in batch:
                log.write(encode(dict(event='hold',id=k,utc=now(),micro_cny=HOLD))+'\n')
                held.append(k)
            log.flush()
            os.fsync(log.fileno())
            with cf.ThreadPoolExecutor(max_workers=6) as pool:
                group=list(pool.map(lambda j:request_one(key,j),batch))
            for rec in group:
                log.write(encode(dict(event='reply',**rec))+'\n')
            log.flush()
            os.fsync(log.fileno())
            done.extend(group)
            print(f'{len(done)}/{N} archived; peak reservation {len(held)*HOLD/1e6:.6f}',flush=True)
            if any(r.get('served')!=MODEL or (r['id'].endswith('-off') and r.get('reasoning'))
                   for r in group):
                raise SystemExit('Transport, version or configuration mismatch. Stopped.')
        if len({r['response_hash'] for r in done})!=N:
            raise SystemExit('Duplicate response hashes')
        write_new(folder/'complete.json',dict(end_utc=now(),requests=len(done),
                  journal=sha(folder/'journal.jsonl'),metadata=sha(meta),manifest=sha(PLAN),
                  peak_micro_cny=sum(r['peak_micro_cny'] for r in done)))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Do not disable validation')
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['freeze','check','access','collect'])
    action=parser.parse_args().action
    if action=='freeze':
        write_new(PLAN,manifest())
    if action in ('check','collect'):
        if json.loads(PLAN.read_text())!=manifest():
            raise SystemExit('Manifest mismatch')
        print('Frozen request list verified',N,N*HOLD)
    if action in ('access','collect'):
        secret=getkey()
        verify_access(secret)
        if action=='collect':
            collect(secret)
