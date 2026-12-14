"""Run the predefined threshold-choice energy pilot on the three frozen candidates.

Each prompt is sent as an independent request. Base (counts withheld) and given
(counts supplied) variants are collected in one shuffled pass, then split into
separate response files so the module's own scorer can be used unchanged.

Windows x64 note: the engine is the same llama.cpp build b13171 (commit
88405c1af) as the frozen Linux runs, but the Windows CPU binary. The engine
fingerprint, platform and weights hashes are recorded in metadata.json.
"""
import argparse
import concurrent.futures
import hashlib
import json
import platform
import random
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'src'))
from design import ROOT, SYSTEM          # noqa: E402
from check import sha                    # noqa: E402
from pilot import now, call              # noqa: E402
from pretest import config               # noqa: E402
import diagnostics as dx                 # noqa: E402

MODULE = 'energy'
STAGE = 'threshold_pilot_energy_v1'
SHUFFLE_SEED = 2026121501


def materials():
    """The shipped materials must equal what diagnostics.py regenerates."""
    items = dx.construct()
    base = [x for x in items if x['section'] == MODULE]
    given = [x for x in dx.assisted(items) if x['section'] == MODULE]
    for prefix, rows in (('base', base), ('given', given)):
        path = HERE / 'materials' / f'{prefix}_{MODULE}.jsonl'
        text = path.read_text(encoding='utf-8')
        loaded = [json.loads(line) for line in text.splitlines() if line.strip()]
        expected = [{'id': x['id'], 'prompt': x['prompt']} for x in rows]
        assert loaded == expected, f'{prefix}: materials differ from the generator'
        assert len({x['id'] for x in rows}) == len(rows)
    return base, given


def seed_for(x):
    key = f"{x['section']}|{x['state']}".encode()
    return int(hashlib.sha256(key).hexdigest()[:8], 16) % (2**31 - 1)


def build_rows(base, given):
    rows = [{'id': x['id'], 'variant': variant, 'state': x['state'],
             'prompt': x['prompt'], 'system': SYSTEM, 'seed': seed_for(x)}
            for variant, items in (('base', base), ('given', given)) for x in items]
    random.Random(SHUFFLE_SEED).shuffle(rows)
    assert len(rows) == 120 and len({r['id'] for r in rows}) == 120
    return rows


def request(url, cfg, row):
    body = {'model': cfg['model'],
            'messages': [{'role': 'system', 'content': row['system']},
                         {'role': 'user', 'content': row['prompt']}],
            'seed': row['seed'], **cfg['sampling']}
    record = {'id': row['id'], 'variant': row['variant'], 'seed': row['seed'], 'time_utc': now()}
    start = time.monotonic()
    try:
        record['raw'] = call(url + '/v1/chat/completions', body)
    except (ValueError, OSError) as error:
        record['error'] = str(error)
    record['elapsed_ms'] = round(1000 * (time.monotonic() - start), 2)
    return record


def collect(url, cfg, rows, folder, run):
    records = []
    start = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(cfg['parallel']) as pool:
        for i, record in enumerate(pool.map(lambda r: request(url, cfg, r), rows), 1):
            records.append(record)
            if i == 1 or i % 24 == 0:
                print(f"{cfg['model']} {i}/{len(rows)} {round(time.monotonic() - start, 1)}s "
                      f"{record.get('error', 'ok')}", flush=True)
    journal = folder / 'responses.jsonl'
    journal.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records),
                       encoding='utf-8')
    for variant in ('base', 'given'):
        subset = [r for r in records if r['variant'] == variant]
        (folder / f'responses_{variant}.jsonl').write_text(
            ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in subset), encoding='utf-8')
        assert len(subset) == sum(r['variant'] == variant for r in rows)
    errors = [r for r in records if 'error' in r]
    return records, time.monotonic() - start, errors


def main(size, run):
    if not __debug__ or not re.fullmatch('pilot-energy-[a-z0-9-]+', run):
        raise ValueError('Use assertions and a unique pilot-energy- run ID')
    plan, cfg = config(size)
    cfg['stage'] = STAGE
    cfg['sampling'].update({'stop': ['\n']})
    base, given = materials()
    rows = build_rows(base, given)
    work = ROOT.parent / 'work'
    for f in cfg['weights']['files']:
        path = work / f['name']
        with path.open('rb') as fh:
            assert path.stat().st_size == f['bytes'] and hashlib.file_digest(fh, 'sha256').hexdigest() == f['sha256']
    model = work / cfg['weights']['files'][0]['name']
    server = work / 'llama-win' / 'llama-server.exe'
    version = subprocess.check_output([str(server), '--version'], stderr=subprocess.STDOUT, text=True)
    assert cfg['engine_commit'] in version, version
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    command = [str(server), '-m', str(model), '--alias', cfg['model'], '--host', '127.0.0.1',
               '--port', str(port), *cfg['server_args']]
    folder = ROOT / 'results' / run
    folder.mkdir(exist_ok=False)
    materials_sha = {f'{p}_{MODULE}.jsonl': sha(HERE / 'materials' / f'{p}_{MODULE}.jsonl')
                     for p in ('base', 'given')}
    meta = {'run_id': run, 'size': size, 'stage': STAGE, 'start_utc': now(), 'config': cfg,
            'engine': {'kind': 'Windows CPU binary of llama.cpp b13171',
                       'path': 'llama-win/llama-server.exe', 'sha256': sha(server),
                       'zip_sha256': sha(work / 'llama-b13171-bin-win-cpu-x64.zip'),
                       'version': version.strip()},
            'system': platform.system(), 'arch': platform.machine(),
            'python': sys.version.split()[0], 'script_sha256': sha(Path(__file__)),
            'materials': materials_sha, 'shuffle_seed': SHUFFLE_SEED,
            'n': len(rows), 'n_base': len(base), 'n_given': len(given),
            'excluded_from_v13': True,
            'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT,
                                                     text=True).strip(),
            'sampling_note': 'frozen technical sampling plus newline stop, matching the retest rules'}
    (folder / 'metadata.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False) + '\n',
                                          encoding='utf-8')
    with (work / (run + '.log')).open('x') as log:
        proc = subprocess.Popen(command, stdout=log, stderr=log)
        try:
            for _ in range(600):
                if proc.poll() is not None:
                    raise RuntimeError('Server failed on startup, check log')
                try:
                    if call(url + '/health').get('status') == 'ok':
                        break
                except OSError:
                    pass
                time.sleep(0.5)
            else:
                raise RuntimeError('Startup timed out')
            records, elapsed, errors = collect(url, cfg, rows, folder, run)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    for r in records:
        raw = r.get('raw')
        if raw:
            assert raw['model'] == cfg['model']
            assert raw['usage']['prompt_tokens_details']['cached_tokens'] == 0
    complete = {'end_utc': now(), 'wall_collection_s': round(elapsed, 3),
                'responses_sha256': {v: sha(folder / f'responses_{v}.jsonl') for v in ('base', 'given')},
                'n': len(rows), 'errors': len(errors)}
    (folder / 'complete.json').write_text(json.dumps(complete, indent=2) + '\n', encoding='utf-8')
    if errors:
        raise RuntimeError(f'{len(errors)} technical errors preserved in {folder}')


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Python assertions required')
    parser = argparse.ArgumentParser()
    parser.add_argument('size', choices=['1.5B', '3B', '7B'])
    parser.add_argument('run')
    main(**vars(parser.parse_args()))
