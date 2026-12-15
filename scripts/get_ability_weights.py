"""Fetch a single model to the disposable workspace cache. Never fetch all sizes at once."""
import sys
import shutil
import json
from concurrent.futures import ThreadPoolExecutor
from get_candidates import ROOT, WORK, fetch

if __name__ == '__main__':
    model = json.loads((ROOT/'config/ability_weights.json').read_text())[sys.argv[1]]
    needed = sum(f['bytes'] for f in model['files'] if not (WORK/f['name']).exists())
    if shutil.disk_usage(WORK).free < needed + 512 * 1024**2:
        raise SystemExit('Not enough scratch space for this model')
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(fetch, [(model, f) for f in model['files']]))
