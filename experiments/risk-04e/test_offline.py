"""Local fixtures only. No calls to any API. No fixture saved in raw or reports."""
from pathlib import Path
import io, tempfile, unittest, contextlib, json
from unittest.mock import patch
from design import MODEL,CAP,HOLD,LIMIT,BASE,encode,load,shab
from verify import validate
from collect import run,eligible,parse,settle,connect
from analysis import bind,overview,status

def fake_answer(r,x):
    return {'seq':r['seq'],'answer':r['X'] if x else ('乙' if r['X']=='甲' else '甲'),
            'payload_hash':r['payload_hash'],'response_hash':str(r['seq']),
            'done':True,'finish':'stop','reasoning_content':'测试样本','micro_cny':8000}

class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qs=validate()
    def make(self,f):
        return [bind(r,fake_answer(r,f(r))) for r in self.qs]
    def test_time_and_fail_closed(self):
        self.assertFalse(eligible('2026-12-21T12:29:59+00:00'))
        self.assertTrue(eligible('2026-12-21T13:21:00+00:00'))
        self.assertFalse(eligible('2026-12-22T08:50:00+08:00'))
        with patch('collect.now',return_value='2026-12-21T12:29:59+00:00'),patch('collect.urllib.request.build_opener') as op:
            with self.assertRaises(RuntimeError):connect('fixture')
            op.assert_not_called()
    def test_stop_and_reservations(self):
        with tempfile.TemporaryDirectory(dir=BASE) as d,contextlib.redirect_stdout(io.StringIO()):
            dst=Path(d)/'mock'
            def maxcost(_,r):
                return dict(fake_answer(r,0),micro_cny=HOLD)
            run(self.qs,dst,None,send=maxcost)
            info=load(dst/'end.json')[0]
            assert info['stop']=='budget' and info['sent']==LIMIT//HOLD and info['micro_cny']<=LIMIT
            with self.assertRaises(FileExistsError):run(self.qs,dst,None,send=maxcost)
            stop=Path(d)/'fail'
            run(self.qs,stop,None,send=lambda _,r:dict(seq=r['seq'],error='test',micro_cny=HOLD))
            assert load(stop/'end.json')[0]['sent']==1
    def test_stream_and_cost(self):
        buf=[dict(model=MODEL,id='fake',choices=[dict(delta={'reasoning_content':'试'})]),
             dict(choices=[dict(delta={'content':'乙'},finish_reason='stop')]),
             dict(usage=dict(prompt_tokens=2048,completion_tokens=CAP,prompt_cache_hit_tokens=0))]
        rec={'start_utc':'2026-12-21T10:01:00+00:00','end_utc':'2026-12-21T10:01:05+00:00','elapsed_ms':5000}
        parse([b'data: '+encode(q) for q in buf]+[b'data: [DONE]'],rec)
        settle(rec)
        assert rec['answer']=='乙' and rec['reasoning_sha256']==shab('试'.encode()) and rec['micro_cny']==HOLD//2
        rec['elapsed_ms']=601000
        settle(rec)
        assert rec['micro_cny']==HOLD

    def test_hypotheses(self):
        def res(f):
            return overview(self.make(f))[0]['D']
        for f in (lambda q:q['history']=='X',lambda q:q['first']=='X',lambda q:q['X']=='甲',lambda q:False):
            assert res(f)['primary']['pp']==0
        for j in [0,1]:
            stats=res(lambda r:r['variant'][j]=='X' if r['condition']=='F' and r['family']=='A' else r['history']=='X')
            assert stats['primary']['pp']==[50,-50][j]
            assert stats['probability']['pp']==[100,0][j]
            assert stats['retained']['pp']==[0,100][j]
        stats=res(lambda r:r['variant']=='G' if r['condition']=='F' else r['history']=='X')
        assert stats['guarantee']['pp']==100 and stats['primary']['pp']==0
    def test_missing(self):
        rs=self.make(lambda q:q['history']=='X')
        r=next(r for r in rs if r['role']=='D' and r['module']=='core' and r['variant']=='XY' and r['history']=='Y' and r['condition']=='F')
        r.update(bind(r,dict(r['a'],finish='length')))
        x=overview(rs)[0]['D']['primary']
        assert x['n']==96 and x['complete']==95 and x['bounds'][0]==0 and abs(x['bounds'][1]-100/96)<1e-8
        assert status({})=='unsent' and status(dict(r['a'],finish='stop',answer='答案甲'))=='format'
if __name__=='__main__':unittest.main()
