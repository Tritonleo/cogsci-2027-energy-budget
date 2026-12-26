"""Transport-free check including archived stream formats."""
import tempfile,contextlib,io,gzip
from pathlib import Path
import limit as x
from run import read,save
def fake(body,dst):
    i=int(dst.name[:2])
    return stub(i,dst)
def stub(i,dst):
    event=(x.pilot.WORK/'49.sse.gz').read_bytes()
    raw=gzip.decompress(event)
    import re
    raw=re.sub(rb'"id"\s*:\s*"[^"]+"',b'"id":"mock'+str(i).encode()+b'"',raw)
    save(dst,gzip.compress(raw))
    return x.pilot.parse('DS',raw)
def fail(b,d):
    if d.name.startswith('02'):raise TimeoutError()
    return fake(b,d)
def test():
    plan=x.verify()
    for i in [1,37,49,60]:
        r=x.recover(x.pilot.WORK/('%02d.sse.gz'%i),plan[0][0])
        if i in (1,60):assert r['finish']=='length' and r['thinking']==16384 and not r['answer'].strip()
    with tempfile.TemporaryDirectory(dir=x.ROOT/'work') as t,contextlib.redirect_stdout(io.StringIO()):
        d=Path(t)
        z=x.collect(d/'success',plan,fake,0)
        assert z['archived']==36 and z['stop']=='complete' and z['peak']+x.OLD<=x.CAP
        try:x.collect(d/'success',plan,fake,0)
        except FileExistsError:pass
        else:raise AssertionError()
        z=x.collect(d/'failure',plan,fail,0)
        assert z['archived']==z['issued']-1 and z['issued']<=12 and z['stop']=='unknown'
        assert z['upper']==plan[0][1]['hold']+sum(a['micro_cny'] for a in read(d/'failure'/'ledger.jsonl') if a['event']=='settle')
    print('PASS: archived streams, same prompts, 36 mocked successes, fail-stop, unknown reserve and duplicate start guard')
if __name__=='__main__':test()
