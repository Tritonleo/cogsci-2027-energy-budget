"""Run one frozen short retest on the Windows CPU build of the same engine.

This is a platform-adapted executor of src/retest.py, which stays untouched and
keeps its manifest hash. Everything except the engine binary is identical to
the frozen run: the same 144 prompts, seeds, sampling and stop rule. The Linux
binary hash check in retest.py is replaced by an engine-commit check plus a
recorded Windows binary hash, because the frozen Linux artifact cannot run
here. metadata.json keeps script_sha256 pointing at src/retest.py so
score_retest.py can verify the frozen protocol, and records the deviation
under `runner` and `platform_note` for the report.
"""
import argparse
import hashlib
import json
import platform
import re
import socket
import subprocess
import sys
import time
from pathlib import Path
from design import ROOT
from check import sha
from pilot import now, call
from pretest import config, collect
from retest_design import PLAN, CFG, SOURCE, build
from retest_verify import verify


def main(size, run):
    if not __debug__ or not re.fullmatch('retest-[a-z0-9-]+', run):
        raise ValueError('Use assertions and a unique retest- run ID')
    _, cfg = config(size)
    cfg['stage'] = PLAN['stage']
    cfg['sampling'].update(PLAN['sampling_override'])
    work = ROOT.parent / 'work'
    for p, expected in json.loads((SOURCE.parent / 'manifest.json').read_text(encoding='utf-8')).items():
        assert sha(ROOT / p) == expected, p
    rows = [json.loads(l) for l in SOURCE.read_text(encoding='utf-8').splitlines()]
    assert rows == build() and verify(rows)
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
    meta = {'run_id': run, 'start_utc': now(), 'config': cfg, 'version': version.strip(),
            'system': platform.system(), 'arch': platform.machine(), 'python': sys.version.split()[0],
            'server_sha256': sha(server), 'script_sha256': sha(ROOT / 'src/retest.py'),
            'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'plan_sha256': sha(CFG), 'prompts_sha256': sha(SOURCE), 'technical_only': True,
            'runner': {'path': 'src/retest_win.py', 'sha256': sha(Path(__file__))},
            'platform_note': ('Windows x64 CPU build of the same llama.cpp b13171 (commit 88405c1af); '
                              'the frozen Linux binary hash cannot apply here. Prompts, seeds, sampling '
                              'and stop rule are unchanged. Results are not pooled with the Linux runs '
                              'without noting this difference.'),
            'engine_zip_sha256': sha(work / 'llama-b13171-bin-win-cpu-x64.zip')}
    (folder / 'metadata.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    with (work / (run + '.log')).open('x') as log:
        proc = subprocess.Popen(command, stdout=log, stderr=log)
        try:
            for _ in range(600):
                if proc.poll() is not None:
                    raise RuntimeError('Server failed on startup')
                try:
                    if call(url + '/health').get('status') == 'ok':
                        break
                except OSError:
                    pass
                time.sleep(0.5)
            else:
                raise RuntimeError('Startup timed out')
            elapsed = collect(url, cfg, rows, folder)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    (folder / 'complete.json').write_text(json.dumps(dict(end_utc=now(), wall_collection_s=round(elapsed, 3),
        responses_sha256=sha(folder / 'responses.jsonl'), n=len(rows)), indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('size', choices=['1.5B', '3B', '7B'])
    parser.add_argument('run')
    main(**vars(parser.parse_args()))
