"""Local fixtures only. No calls to any API. No fixture saved in raw or reports."""
from pathlib import Path
import io, tempfile, unittest, contextlib, json
from unittest.mock import patch
from design import MODEL,CAP,HOLD,LIMIT,BASE,encode,load,shab
from verify import validate
from collect import run,eligible,parse,settle,connect
from analysis import paired,summarize,bind,diagnostics,report,status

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
        self.assertFalse(eligible('2026-12-21T09:59:59+00:00'))
        self.assertTrue(eligible('2026-12-21T10:00:00+00:00'))
        self.assertFalse(eligible('2026-12-22T08:50:00+08:00'))
        with patch('collect.now',return_value='2026-12-21T09:59:59+00:00'),patch('collect.urllib.request.build_opener') as op:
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
    def test_signs(self):
        def primary(f):
            return summarize(paired(self.make(f),'Y'))['pp']['main']
        assert primary(lambda r:r['history']=='X')==0
        assert primary(lambda r:r['grant'] and r['tail'] and r['role']=='D')==100
        assert primary(lambda r:r['grant'] and r['tail'] and r['role']=='P')==-100
        assert primary(lambda r:r['grant'] and r['tail'])==0
        assert primary(lambda r:r['grant'] and r['role']=='D')==0
        assert primary(lambda r:r['first']=='X')==0
        assert primary(lambda r:r['X']=='甲')==0
    def test_incomplete(self):
        rs=self.make(lambda r:False)
        r=next(r for r in rs if r['history']=='Y' and r['grant']==1 and r['role']=='D' and r['tail']==1)
        r.update(bind(r,dict(r['a'],finish='length')))
        result=summarize(paired(rs,'Y'))
        assert result['complete_blocks']==47 and result['pp']['main']==0
        lo,hi=result['worst_best_pp']
        assert lo==0 and abs(hi-100/48)<1e-8
        assert status(dict(r['a'],finish='stop',answer='答案甲'))=='format'
        assert status({})=='unsent'
    def test_export(self):
        rs=self.make(lambda r:r['history']=='X')
        d=diagnostics(rs)
        assert d['repeat']['X->X']==48 and d['repeat']['Y->Y']==48
        assert sum(d['P->D grant0'].values())==192
        with tempfile.TemporaryDirectory(dir=BASE) as d,contextlib.redirect_stdout(io.StringIO()):
            out=Path(d)
            result=report(rs,{'test':True},out)
            assert result['Y']['complete_blocks']==48
            assert (out/'questions.md').read_text().count('](questions/')==1056
            assert (out/'questions/001.md').read_text().count('## Q')==8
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

if __name__=='__main__':
    unittest.main()
