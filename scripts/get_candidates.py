"""Download only the four files in the pinned manifest and verify before use."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess, hashlib, json

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parent/'work'
WORK.mkdir(exist_ok=True)
def fetch(item):
    model,f=item
    dest=WORK/f['name']
    partial=dest.with_suffix('.part')
    if not dest.exists():
        url=f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}/{f['name']}"
        subprocess.run(['curl','-fsSL','--max-time','1500','--retry','2','--output',str(partial),url],check=True)
    p=dest if dest.exists() else partial
    with p.open('rb') as fh:
        if p.stat().st_size!=f['bytes'] or hashlib.file_digest(fh,'sha256').hexdigest()!=f['sha256']:
            raise RuntimeError(f"Failed hash/length verification for {p.name}.")
    if p==partial:
        partial.rename(dest)
    print('verified',dest.name,flush=True)
if __name__=='__main__':
    items=json.loads((ROOT/'config/candidates.json').read_text())['models']
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fetch,[(m,f) for m in items for f in m['files']]))
