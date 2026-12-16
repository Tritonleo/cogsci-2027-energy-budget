"""In-memory / temporary directory tests. No network requests or persistent responses."""
import json, tempfile, unittest, io, contextlib
from collections import Counter
from unittest.mock import patch
from pathlib import Path
import pilot, score


def fake(key,body):
    on=body['thinking']['type']=='enabled'
    token=pilot.digest(pilot.encode(body).encode())
    return 200,dict(id=token,model=pilot.MODEL,
        choices=[dict(finish_reason='stop',message=dict(content='甲',reasoning_content='PRIVATE_TRACE'))],
        usage=dict(prompt_tokens=100,completion_tokens=10,completion_tokens_details={'reasoning_tokens':8 if on else 0}))


class Pilot(unittest.TestCase):
    def test_plan(self):
        self.assertEqual(pilot.manifest(),json.loads(pilot.PLAN.read_text()))
        jobs=pilot.schedule()
        for offset in range(3):
            self.assertEqual(Counter(x.split('-')[1] for x,b in jobs[offset::3]),dict(off=20,low=20,high=20))
        for idx,b in jobs:
            c=idx.split('-')[1]
            self.assertEqual(b.get('reasoning_effort'),None if c=='off' else c)
            self.assertNotIn('temperature',b)
        self.assertEqual(pilot.HOLD*len(jobs),3502080)

    def test_dry(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(pilot,'send',side_effect=fake) as send,contextlib.redirect_stdout(io.StringIO()):
            path=Path(temp)
            pilot.collect('NOT_A_KEY',path)
            self.assertEqual(send.call_count,180)
            records,stats=score.score(path)
            self.assertEqual(len(records),180)
            self.assertEqual(sum(x['peak_micro_cny'] for x in stats.values()),180*(200+80))
            self.assertTrue(all(t not in (path/'journal.jsonl').read_text() for t in ['PRIVATE_TRACE','NOT_A_KEY']))
            with self.assertRaises(SystemExit):
                pilot.collect('NOT_A_KEY',path)
            self.assertEqual(send.call_count,180)

    def test_crash_or_budget(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(pilot,'send') as send:
            path=Path(temp)
            with patch.object(pilot,'CAP',pilot.HOLD*2),self.assertRaises(SystemExit):
                pilot.collect('NOT_A_KEY',path)
            (path/'journal.jsonl').write_text('{"event":"hold","id":"01-high"}\n')
            with self.assertRaises(SystemExit):
                pilot.collect('NOT_A_KEY',path)
            send.assert_not_called()

    def test_formats(self):
        allq=pilot.rows(pilot.ITEMS)
        for s,raw,finish,expect in [('matched4','甲','stop','valid'),('matched4','甲处','stop','format'),
                                  ('predict','101','stop','format'),('wd','A','length','truncated'),
                                  ('wd',' A ','stop','valid'),('wd','','stop','empty')]:
            q=next(q for q in allq if q['group']==s)
            r=dict(raw=raw,id='01-off',finish=finish,input=5,output=2,reasoning=0,elapsed_ms=3)
            self.assertEqual(score.evaluate(q,r)['status'],expect)


if __name__=='__main__':
    unittest.main()
