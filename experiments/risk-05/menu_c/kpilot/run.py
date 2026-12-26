"""Study 05 K-v5. Only 'collect' can connect. No reissue or automatic resumption."""
import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE.parent))
import kdistance as design

DATA = ROOT / 'reports/risk-05-k-distance/data'
RUN = 'rp05-k-v5-pilot-01'
WORK = ROOT / 'work' / RUN
MODEL = {'DS': 'deepseek-flash', 'K': 'kimi-k3.1-pro'}
BASE = {'DS': 'https://api.deepseek.com', 'K': 'https://api.moonshot.cn/v1'}
ENV = {'DS': 'DEEPSEEK_API_KEY', 'K': 'MOONSHOT_API_KEY'}
RATES = {'DS': (2, 8), 'K': (13, 68)}  # micro-CNY, peak, no cache credit
MAX_OUT = 16384
MAX_IN = 4096
LIMIT = 10_000_000
HOLD = {p: a*MAX_IN+b*MAX_OUT for p, (a,b) in RATES.items()}
DIGEST = 'bcda61b16e49d00ae71021b9c0c92a2557090e61a6c4acd04c439aceba3de8cb'


def require(ok):
    if not ok:
        raise ValueError('Protocol mismatch')


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()


def read(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def save(path, data, mode='xb'):
    with path.open(mode) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def log(path, obj):
    save(path, encode(obj)+b'\n', 'ab')


def body(provider, q):
    obj = dict(model=MODEL[provider], messages=[
        dict(role='system', content=q['system']), dict(role='user', content=q['prompt'])],
        reasoning_effort='low', stream=True, stream_options={'include_usage': True})
    if provider == 'DS':
        obj.update(thinking={'type':'enabled'}, top_p=1, max_tokens=MAX_OUT)
    else:
        obj.update(tool_choice='none', max_completion_tokens=MAX_OUT)
    raw = encode(obj)
    require(len(raw) < MAX_IN)
    return raw


def schedule():
    require(__debug__ and sha((DATA/'messages.jsonl').read_bytes()) == DIGEST)
    qs = read(DATA/'messages.jsonl')
    require([q['id'] for q in qs] == design.ORDER)
    expected, _ = design.build()
    jobs = []
    for pos, q in enumerate(qs, 1):
        k = q['id']
        require(set(q) == {'system','prompt','id'} and all(q[f] == expected[k][f] for f in q))
        for p in (('DS','K') if pos % 2 else ('K','DS')):
            jobs.append(dict(index=len(jobs)+1, slot=pos, provider=p, id=k,
                             prompt_sha=expected[k]['sha256'], body_sha=sha(body(p,q)), hold=HOLD[p]))
    require(len(jobs) == 64 and len({j['body_sha'] for j in jobs}) == 56)
    return jobs, qs


def verify():
    require(__debug__)
    for line in (HERE/'freeze.sha256').read_text().splitlines():
        expected, path = line.split('  ',1)
        require(sha((ROOT/path).read_bytes()) == expected)
    jobs, qs = schedule()
    require(jobs == read(HERE/'schedule.jsonl'))
    return jobs, qs


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def connect(p, key, payload=None):
    url = BASE[p] + ('/models' if payload is None else '/chat/completions')
    req = urllib.request.Request(url, data=payload, headers={
        'Authorization': 'Bearer '+key, 'Content-Type': 'application/json',
        'Accept': 'application/json' if payload is None else 'text/event-stream'})
    return urllib.request.build_opener(NoRedirect).open(req, timeout=40 if payload is None else 420)


def preflight():
    keys = {p: os.getenv(name,'').strip() for p,name in ENV.items()}
    if not all(keys.values()):
        raise SystemExit('Missing cloud secret binding(s): '+', '.join(ENV[p] for p in keys if not keys[p]))
    for p in MODEL:
        with connect(p, keys[p]) as f:
            require(f.status == 200 and MODEL[p] in {r['id'] for r in json.load(f)['data']})
    return keys


def parse(p, raw):
    ids, models, usage, finishes, text = set(), set(), [], [], []
    done = False
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith(b':'):
            continue
        require(not done and line.startswith(b'data:'))
        value = line[5:].strip()
        if value == b'[DONE]':
            done = True
            continue
        z = json.loads(value)
        require(not z.get('error'))
        if z.get('model'):
            models.add(z['model'])
        if z.get('id'):
            ids.add(sha(z['id'].encode()))
        if z.get('usage'):
            usage.append(z['usage'])
        for c in z.get('choices', []):
            require(c['index'] == 0 and not c.get('error'))
            d = c.get('delta') or {}
            require(not any(d.get(k) for k in ('tool_calls','function_call','annotations','citations')))
            text.append(d.get('content') or '')
            if c.get('finish_reason'):
                finishes.append(c['finish_reason'])
    require(done and models == {MODEL[p]} and len(ids) == len(finishes) == len(usage) == 1)
    require(finishes[0] in ('stop','length'))
    u = usage[0]
    i, o = u['prompt_tokens'], u['completion_tokens']
    require(type(i) == type(o) == int and 0 < i <= MAX_IN and 0 < o <= MAX_OUT)
    require(u['total_tokens'] == i+o and not any((u.get('server_tool_use') or {}).values()))
    a,b = RATES[p]
    return dict(finish=finishes[0], answer=''.join(text), input=i, output=o, receipt=ids.pop(),
                model=MODEL[p], micro_cny=a*i+b*o)


def fetch(p, payload, keys, dst):
    raw = bytearray()
    try:
        with connect(p, keys[p], payload) as f:
            require(f.status == 200)
            for line in f:
                raw.extend(line)
                if line.strip() in (b'data: [DONE]',b'data:[DONE]'):
                    break
        return parse(p, raw)
    finally:
        if any(key.encode() in raw for key in keys.values()) or re.search(rb'sk-[a-zA-Z0-9._-]{16,}',raw):
            raise ValueError('Redacted')
        if raw:
            save(dst, gzip.compress(raw, compresslevel=4, mtime=0))


def collect(folder, plan, request, gap=20.5):
    jobs, qs = plan
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    ledger = folder/'ledger.jsonl'
    receipts = set()
    last = {p:float('-inf') for p in MODEL}
    spent = peak = held = 0
    reason = 'complete'
    log(ledger, dict(event='start', run=RUN, utc=now(), limit=LIMIT, digest=DIGEST))
    for j in jobs:
        p = j['provider']
        if spent + j['hold'] > LIMIT:
            reason = 'budget'
            break
        payload = body(p, qs[j['slot']-1])
        require(sha(payload) == j['body_sha'])
        time.sleep(max(0, last[p]+gap-time.monotonic()))
        spent += j['hold']
        peak = max(peak,spent)
        held += 1
        log(ledger, dict(event='reserve', utc=now(), **j))
        last[p] = time.monotonic()
        dst = folder / f"{j['index']:02d}.sse.gz"
        try:
            r = request(p, payload, dst)
            require(r['receipt'] not in receipts and 0 < r['micro_cny'] <= j['hold'])
            receipts.add(r['receipt'])
            require(r == parse(p,gzip.decompress(dst.read_bytes())))
        except Exception as exc:
            log(ledger, dict(event='unknown', utc=now(), index=held, error=type(exc).__name__,
                             http=getattr(exc,'code',None)))
            reason = 'unknown'
            break
        log(ledger, dict(event='settle', utc=now(), index=held, raw_sha=sha(dst.read_bytes()), **r))
        spent += r['micro_cny']-j['hold']
        if gap and held % 8 == 0:
            print('Archived', held, 'of 64, reserved upper CNY', spent/1e6, flush=True)
    final = dict(event='end', utc=now(), reserved=held, archived=len(receipts) if reason!='unknown' else held-1,
                 upper_micro=spent, peak_micro=peak, stop=reason)
    log(ledger, final)
    return final


def review(folder, plan):
    """Offline replay. An interrupted last request always keeps its full reservation."""
    jobs, _ = plan
    events = read(folder/'ledger.jsonl')
    start = events[0]
    require(start['event']=='start' and start['run']==RUN and start['limit']==LIMIT and start['digest']==DIGEST)
    held = peak = spent = 0
    pending = failed = ended = False
    stop = 'interrupted'
    answers, receipts = {}, set()
    for r in events[1:]:
        require(not ended)
        if r['event'] == 'reserve':
            require(not pending and held<len(jobs))
            j = jobs[held]
            require(all(r[k] == v for k,v in j.items()))
            spent += j['hold']
            peak = max(peak,spent)
            require(spent<=LIMIT)
            held += 1
            pending = True
        elif r['event'] == 'settle':
            require(pending and not failed and r['index']==held)
            raw = (folder/f'{held:02d}.sse.gz').read_bytes()
            result = parse(j['provider'],gzip.decompress(raw))
            require(all(r[k]==v for k,v in result.items()) and sha(raw)==r['raw_sha'])
            require(result['receipt'] not in receipts)
            receipts.add(result['receipt'])
            answers[j['provider'],j['id']] = result
            spent += result['micro_cny']-j['hold']
            pending = False
        elif r['event'] == 'unknown':
            require(pending and not failed and r['index']==held)
            failed = True
        else:
            require(r['event']=='end' and r['reserved']==held and r['archived']==len(answers))
            require(r['upper_micro']==spent and r['peak_micro']==peak)
            ended = True
            stop = r['stop']
            if stop=='complete':
                require(not pending and held==64)
            elif stop=='budget':
                require(not pending and held<64 and spent+jobs[held]['hold']>LIMIT)
            else:
                require(stop=='unknown' and failed and pending)
    report = dict(run=RUN, stop=stop, reserved=held, archived=len(answers), unsettled=int(pending),
                  upper_micro=spent, peak_micro=peak, provider={})
    for p in MODEL:
        rows = [dict(id=k,finish=r.get('finish'),answer=r.get('answer'))
                for k in design.ORDER for r in [answers.get((p,k),{})]]
        stats = design.score(rows)
        # No private free text, identifiers or reasoning in the export.
        stats['completed_batch'] = stop=='complete'
        stats['endpoint_interpretable'] = stop=='complete' and stats['endpoint_pattern_confirmed']
        stats['length'] = [r['id'] for r in rows if r['finish']=='length']
        stats['by_task_rule'] = {}
        for task in 'PW':
            stats['by_task_rule'][task] = {}
            for block in design.BLOCKS:
                ids = [k for k in design.KEY if k[0]==task and design.block(k)==block]
                stats['by_task_rule'][task][block] = dict(
                    n=len(ids), missing=sum(stats['answers'][k]=='-' for k in ids),
                    matches={name:sum(stats['answers'][k]==rule[k] for k in ids)
                             for name,rule in [('关系',design.KEY),('距离',design.LOCAL_KEY),('对数',design.LOG_KEY)]})
        report['provider'][p] = stats
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['check','review','collect'], default='check', nargs='?')
    parser.add_argument('--approved-cny', type=int)
    args = parser.parse_args()
    os.umask(0o077)
    plan = verify()
    if args.action=='check':
        print('Offline. Verified 64 request bodies, 56 unique, no requests issued.')
        for p in ENV:
            print(p, 'binding present' if os.getenv(ENV[p]) else 'binding absent', 'reserve', HOLD[p]/1e6)
        print('Run directory exists:',WORK.exists())
        return
    if args.action=='collect':
        if args.approved_cny!=10:
            raise SystemExit('Explicit owner authorization for this one 10 CNY pilot required.')
        if WORK.exists() or WORK.parent.is_symlink() or WORK.is_symlink():
            raise SystemExit('Existing run or link. Review only. No resends.')
        keys = preflight()
        print(collect(WORK,plan,lambda p,b,d:fetch(p,b,keys,d)),flush=True)
    if not WORK.exists():
        raise SystemExit('No run directory. No experiment results.')
    report = review(WORK,plan)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        print('Stopped for review.',type(exc).__name__,getattr(exc,'code',''),file=sys.stderr)
        sys.exit(1)
