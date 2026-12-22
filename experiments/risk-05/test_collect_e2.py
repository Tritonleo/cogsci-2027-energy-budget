import unittest,tempfile,json,gzip
import collect_e2 as c
from pathlib import Path

class Tests(unittest.TestCase):
    def setUp(self):
        self.qs=c.read(c.BASE/'e2-frozen.jsonl')[:4]
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def test_frames(self):
        for k in c.MODEL:
            name='reasoning' if k=='Q' else 'reasoning_content'
            h=dict(id='abc',model=c.MODEL[k])
            if k=='Q':h['provider']='Alibaba'
            lines=[dict(h,choices=[dict(delta={name:'测试'})]),dict(h,choices=[dict(delta={'content':'甲'},finish_reason='stop')]),
                   dict(h,choices=[],usage=dict(prompt_tokens=300,completion_tokens=100,cost=0.000022,prompt_cache_hit_tokens=128))]
            wire=b''.join(b'data: '+c.encode(x)+b'\n\n' for x in lines)+b'data: [DONE]\n'
            r={'begin':c.START.isoformat(),'end':c.START.isoformat()}
            c.parse(k,r,wire)
            self.assertEqual((r['answer'],r['reasoning'],r['micro_cny']),('甲','测试',183 if k=='Q' else 575))
            with self.assertRaises(RuntimeError):c.parse(k,{},wire.replace(c.MODEL[k].encode(),b'other'))
            with self.assertRaises(ValueError):c.parse(k,{},wire.split(b'data: [DONE]')[0])
    def test_ceiling(self):
        for k in c.MODEL:
            self.assertLessEqual(c.settle(k,dict(begin=c.END.isoformat(),end=c.END.isoformat(),usage=dict(
                prompt_tokens=4096,completion_tokens=16384,cost=0.002285568))),c.HOLD[k])
        self.assertFalse(c.allowed('DS','2026-12-22T17:59:59+08:00'))
        self.assertTrue(c.allowed('DS','2026-12-22T18:00:00+08:00'))
        self.assertFalse(c.allowed('DS',c.END.isoformat()))
    def test_no_resend_and_budget(self):
        calls=[]
        def fake(k,p,key):
            calls.append(p['ticket'])
            return dict(configuration=k,run_id=c.RUN,ticket=p['ticket'],sha256=p['sha256'],micro_cny=c.HOLD[k],
                        body_sha256=c.sha(c.payload(k,p))),gzip.compress(b'fixture')
        run=lambda k,cap:c.collect(k,'',self.qs,self.root,2,cap,fake)
        self.assertEqual(run('Q',40000)['sent'],2)
        self.assertEqual(run('Q',80000)['sent'],4)
        self.assertEqual(len(set(calls)),4)
        with self.assertRaises(SystemExit):run('Q',80000)
        self.assertEqual(run('DS',219999)['sent'],0)
        self.assertEqual(run('DS',220000)['sent'],1)
        (self.root/'DS-answers.jsonl').rename(self.root/'interrupted')
        self.assertEqual(run('DS',220000)['sent'],1)
        self.assertEqual(len(calls),5)
    def test_route(self):
        for k in c.MODEL:
            q=json.loads(c.payload(k,self.qs[0]))
            self.assertNotIn('ticket',q)
            self.assertEqual(q['messages'],self.qs[0]['messages'])
            if k=='Q':
                self.assertFalse(q['provider']['allow_fallbacks'])
                self.assertEqual(q['provider']['only'],['alibaba'])
                self.assertTrue(q['provider']['require_parameters'])
            else:
                self.assertEqual(q['reasoning_effort'],'low')
                self.assertEqual(q['thinking']['type'],'enabled')
            self.assertEqual(q['max_tokens'],16384)
    def test_lock(self):
        with c.exclusive(self.root):
            with self.assertRaises(OSError):
                with c.exclusive(self.root):self.fail("Duplicate writer permitted")
        with c.exclusive(self.root):pass
    def test_window_and_joint_cap(self):
        self.assertEqual(c.LIMIT,85_000_000)
        self.assertTrue(c.allowed('DS','2026-12-22T20:00:00+08:00'))
        for k in c.MODEL:self.assertFalse(c.allowed(k,'2026-12-23T08:50:00+08:00'))
    def test_nonrecoverable_response(self):
        def fail(k,p,key):
            return dict(configuration=k,run_id=c.RUN,ticket=p['ticket'],sha256=p['sha256'],
                        error='TestError',body_sha256=c.sha(c.payload(k,p)),
                        micro_cny=c.HOLD[k]),gzip.compress(b'incomplete')
        r=c.collect('DS','',self.qs,self.root,4,c.LIMIT,fail)
        self.assertEqual((r['sent'],r['stop'],r['spent_micro']),(1,'review',c.HOLD['DS']))
        self.assertEqual(c.recover(self.root,self.qs)[2],c.HOLD['DS'])
if __name__=='__main__':unittest.main()
