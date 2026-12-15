"""Formal v1.4 collection, run formal-01. Frozen schedule; no reasoning text or key stored."""
import concurrent.futures
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from ability_screen import ROOT, dump, load
from check import sha, verify
from deepseek_qualify import ORIGIN, send, price, MODELS
from design import trials, parse
from pilot import now

DIR = ROOT / 'results/formal-v1.4/formal-01'
MODEL = 'deepseek-flash'
NAME = 'deepseek-flash-low'
SETTINGS = {'model': MODEL, 'thinking': {'type': 'enabled'}, 'reasoning_effort': 'low',
            'max_tokens': 1024, 'stream': False}
SEED = 2026121504
LIMIT = 3000000  # micro-yuan, this run only; peak prices, worst-case reserve
MAX_TRIES = 3    # one attempt plus at most two technical retries
SOURCES = ['src/formal_run.py', 'src/design.py', 'src/oracle.py', 'src/check.py',
           'src/deepseek_qualify.py', 'config/design.json',
           'docs/formal_v1.4_plan.md', 'docs/protocol_v1.4_candidate.md',
           'results/design-v1.3/manifest.json']


def estimate(q):
    # Worst-case micro-yuan before sending: bytes-as-tokens reserve + full output.
    return (len(q['prompt'].encode()) + len(q['system'].encode()) + 128) * 2 + 8 * SETTINGS['max_tokens']


def one(key, q, attempt):
    body = dict(SETTINGS, messages=[{'role': 'system', 'content': q['system']},
                                    {'role': 'user', 'content': q['prompt']}])
    r = dict(id=q['id'], attempt=attempt, requested=MODEL, time_utc=now())
    start = time.monotonic()
    status, data = send(key, body)
    r.update(status=status, elapsed_ms=round(1000 * (time.monotonic() - start)))
    if status != 200:
        return r
    try:
        choice = data['choices'][0]
        content = choice['message']['content'] or ''
        usage = data['usage']
        count = (usage.get('completion_tokens_details') or {}).get('reasoning_tokens')
        assert isinstance(content, str) and key not in content
        assert re.search(r'sk-[a-zA-Z0-9_-]{16,}', content) is None
        assert re.fullmatch(r'deepseek-[a-z0-9.-]{1,80}', data['model'], re.I)
        r.update(served=data['model'], raw=content, finish=choice['finish_reason'],
                 input=int(usage['prompt_tokens']), output=int(usage['completion_tokens']),
                 cached=int(usage.get('prompt_cache_hit_tokens', 0)),
                 reasoning=None if count is None else int(count),
                 response_hash=hashlib.sha256(data['id'].encode()).hexdigest())
        assert 0 <= r['cached'] <= r['input'] and 0 <= r['output'] <= SETTINGS['max_tokens']
        assert key not in dump(r)
        return r
    except (KeyError, ValueError, IndexError, AssertionError, TypeError):
        return dict(id=q['id'], attempt=attempt, status=200, unexpected=True, time_utc=now())


def final_answer(r):
    # Strict whole final message, same rule as the qualification trial.
    if r.get('finish') == 'stop' and len((r.get('raw') or '').strip().splitlines()) == 1:
        return r['raw'].strip()
    return ''


def collect(key, qs, budget, served):
    rows = []
    with (DIR / 'attempts.jsonl').open('a') as fa, (DIR / 'responses.jsonl').open('a') as fr:
        with concurrent.futures.ThreadPoolExecutor(5) as pool:
            idx = 0
            while idx < len(qs):
                group = qs[idx:idx + (5 if idx else 1)]
                while group and sum(estimate(q) for q in group) > budget[0]:
                    group = group[:-1]
                if not group:
                    raise RuntimeError('budget exhausted before sending; progress kept')
                tries = {q['id']: 0 for q in group}
                pending = list(group)
                done = {}
                while pending:
                    results = list(pool.map(lambda q: one(key, q, tries[q['id']] + 1), pending))
                    still = []
                    for q, r in zip(pending, results, strict=True):
                        tries[q['id']] += 1
                        fa.write(dump(r) + '\n')
                        fa.flush()
                        technical = r['status'] != 200 or r.get('unexpected')
                        if not technical:
                            if served[0] is None:
                                served[0] = r['served']
                            if r['served'] != served[0]:
                                raise RuntimeError('served model changed: ' + r['served'])
                            used = price(MODEL, r)
                            budget[0] -= used
                            if budget[0] < 0 or used > estimate(q):
                                raise RuntimeError('budget guard')
                            done[q['id']] = r
                        elif tries[q['id']] < MAX_TRIES:
                            still.append(q)
                        else:
                            done[q['id']] = r  # transport failure kept as missing
                    pending = still
                for q in group:
                    r = done[q['id']]
                    text = final_answer(r) if r['status'] == 200 and not r.get('unexpected') else None
                    verdict, choice = parse(q, text)
                    rows.append(dict(id=q['id'], answer=text, verdict=verdict, choice=choice,
                                     status=r['status'], tries=tries[q['id']]))
                    fr.write(dump(rows[-1]) + '\n')
                fr.flush()
                idx += len(group)
                if idx == len(group) or idx % 50 < 5 or idx == len(qs):
                    print(len(rows), '/', len(qs), 'upper CNY',
                          round((LIMIT - budget[0]) / 1e6, 5), flush=True)
    return rows


def main():
    qs = trials(False, seed=SEED)
    verify(qs, False)
    manifest = load(ROOT / 'results/design-v1.3/manifest.json')
    for rel in ('config/design.json', 'src/design.py', 'src/oracle.py', 'src/check.py'):
        assert sha(ROOT / rel) == manifest['sha256'][rel], rel
    if DIR.exists():
        raise SystemExit('Run directory exists; use a new run id, never overwrite')
    key = os.environ.get('DEEPSEEK_API_KEY') or (getpass.getpass('DeepSeek API key (hidden): ')
                                                if sys.stdin.isatty() else '')
    if not key or any(c.isspace() for c in key):
        raise SystemExit('Missing or invalid key')
    status, data = send(key)
    if status != 200 or MODEL not in [m['id'] for m in data['data']]:
        raise SystemExit('Model alias check failed: HTTP ' + str(status))
    meta = dict(endpoint=ORIGIN, settings=SETTINGS, seed=SEED, n=len(qs),
                limit_micro_cny=LIMIT, max_tries=MAX_TRIES, start_utc=now(),
                models_listed=[m['id'] for m in data['data']],
                source_hashes={p: sha(ROOT / p) for p in SOURCES},
                source_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'],
                                                      cwd=ROOT, text=True).strip())
    DIR.mkdir(parents=True)
    (DIR / 'metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (DIR / 'schedule.jsonl').write_text(''.join(dump(q) + '\n' for q in qs))
    budget = [LIMIT]
    served = [None]
    outcome = 'complete'
    try:
        collect(key, qs, budget, served)
    except RuntimeError as exc:
        outcome = str(exc)
        print(outcome, flush=True)
    finally:
        spent = LIMIT - budget[0]
        summary = dict(end_utc=now(), outcome=outcome, served=served[0],
                       spent_upper_micro_cny=spent, remaining_micro_cny=budget[0])
        (DIR / 'run_summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        del key
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    if outcome != 'complete':
        raise SystemExit(2)


if __name__ == '__main__':
    main()