"""Local-only raw audit, no response identifiers or text in exported status."""
from archive import *
def seal():
    evs=jrows(R/'ledger.jsonl')
    un=[]
    for u in evs:
        if u['event']!='unsettled':continue
        n=u['index'];q=next(r for r in evs if r['event']=='reserve'and r['index']==n)
        f=R/f'{n:04}.sse.gz'
        raw=gzip.decompress(f.read_bytes())if f.is_file() else b''
        ds=[l.strip()[5:].strip()for l in raw.splitlines()if l.strip().startswith(b'data:')]
        parts=[json.loads(d) for d in ds if d!=b'[DONE]']
        cc=[c for t in parts for c in t.get('choices',[])]
        un.append(dict(index=n,id=q['id'],start_BJT=q['time'],stop_BJT=u['time'],http=u.get('http',''),saved_partial_stream=int(f.is_file()),done=int(b'[DONE]'in ds),finish_count=sum(bool(c.get('finish_reason'))for c in cc),usage_count=sum(bool(z.get('usage'))for z in parts),final_chars=sum(len(c.get('delta',{}).get('content')or '')for c in cc),reasoning_present=int(any(c.get('delta',{}).get('reasoning_content')for c in cc)),reserve_cny=HOLD/1e6))
    save(HOME/'results','unresolved',sorted(un,key=lambda r:r['index']))
    files=sorted(R.glob('*.sse.gz'))+[R/'ledger.jsonl']
    with (R/'manifest.sha256').open('x')as out:
        for f in files:out.write(sha(f.read_bytes())+'  '+f.name+'\n')
    for f in files+[R/'manifest.sha256']:f.chmod(0o400)
    R.chmod(0o500)
    (HOME/'results/private_seal.txt').write_text('Local restricted archive, SHA256 of manifest only\n'+sha((R/'manifest.sha256').read_bytes())+'\n'+str(len(files)-1)+' stored streams plus one exclusive batch ledger\n')
if __name__=='__main__':seal()
