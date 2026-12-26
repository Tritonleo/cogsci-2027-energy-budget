"""Offline simulated transport, no credential or live request."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from collect import verify, collect, p, read

def test():
    batch=verify()
    for fail in [None,3]:
        with TemporaryDirectory() as temp, redirect_stdout(StringIO()):
            target=Path(temp)/'one'
            def send(b,dst):
                i=int(dst.name[:2])
                assert batch[1][i-1]==b
                if i==fail:raise TimeoutError()
                return {'receipt':i,'micro_cny':111}
            def parse(dst,j):
                return {'receipt':j['index'],'micro_cny':111}
            r=collect(target,batch,send,0,parse)
            events=read(target/'ledger.jsonl')
            jobs=[x['index'] for x in events if x['event']=='reserve']
            assert jobs==list(range(1,r['issued']+1))
            if fail:
                assert r['issued']<=4 and r['upper']==r['settled']*111+p.HOLD
            else:
                assert r['settled']==24 and r['upper']==24*111
            try:collect(target,batch,send,0,parse)
            except FileExistsError:pass
            else:raise AssertionError()
    print('PASS. Simulated complete, failure accounting and duplicate prevention.')
if __name__=='__main__':test()
