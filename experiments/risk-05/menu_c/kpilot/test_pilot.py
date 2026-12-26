"""Synthetic SSE fixtures only. Any attempted network call fails the test."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import run as r


def artificial(p, index, ans, i=800, o=1000, finish='stop', model=None):
    base = dict(id=str(index), model=model or r.MODEL[p])
    first = dict(index=0, delta=dict(reasoning_content='SYNTHETIC_INTERNAL_ONLY'))
    last = dict(index=0, delta=dict(content=ans), finish_reason=finish)
    usage = dict(prompt_tokens=i,completion_tokens=o,total_tokens=i+o)
    rows = [dict(**base,choices=[first]),dict(**base,choices=[last]),dict(**base,choices=[],usage=usage)]
    return b''.join(b'data: '+r.encode(z)+b'\n\n' for z in rows)+b'data: [DONE]\n\n'


class TestPilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (r.ROOT/'work').mkdir(mode=0o700,exist_ok=True)
        cls.plan = r.verify()
        cls.known = {r.body(p,q):k for p in r.MODEL for k,q in zip(r.design.ORDER,cls.plan[1]) if k[0]!='R'}

    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=r.ROOT/'work')
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)/'fake'
        block = patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('No network'))
        self.http = block.start()
        self.addCleanup(block.stop)
        self.addCleanup(self.http.assert_not_called)

    def sample(self,p,payload,dst,**changes):
        item = self.known[payload]
        value = r.design.KEY.get(item) or r.design.CHECK[item][-1]
        if changes.pop('invalid',False):
            value = 'SYNTHETIC_NON_ANSWER'
        data = artificial(p,changes.pop('receipt',dst.name),value,**changes)
        r.save(dst,gzip.compress(data))
        return r.parse(p,data)

    def simulate(self,fn):
        result = r.collect(self.folder,self.plan,fn,gap=0)
        summary = r.review(self.folder,self.plan)
        self.assertEqual(result['stop'],summary['stop'])
        self.assertNotIn('SYNTHETIC',json.dumps(summary))
        return summary

    def test_all_and_lock(self):
        def generate(p,b,d):
            return self.sample(p,b,d,o=6000 if p=='DS' else 1000)
        out = self.simulate(generate)
        self.assertEqual((out['upper_micro'],out['archived']),(4096000,64))
        for s in out['provider'].values():
            self.assertEqual(s['endpoint'],list('甲丙乙乙'))
            self.assertTrue(s['endpoint_interpretable'])
        with self.assertRaises(FileExistsError):
            r.collect(self.folder,self.plan,self.sample,gap=0)
        (self.folder/'01.sse.gz').write_bytes(b'altered')
        with self.assertRaises(Exception):
            r.review(self.folder,self.plan)

    def test_repeat_gate(self):
        def wrong(p,b,d):
            if d.name.startswith('64'):
                data = artificial(p,d.name,'乙')
                r.save(d,gzip.compress(data))
                return r.parse(p,data)
            return self.sample(p,b,d)
        out = self.simulate(wrong)
        self.assertEqual(out['provider']['DS']['repeats'],3)
        self.assertTrue(out['provider']['DS']['quality'])
        self.assertFalse(out['provider']['DS']['endpoint_interpretable'])
        self.assertTrue(out['provider']['K']['endpoint_interpretable'])

    def test_ceiling(self):
        out = self.simulate(lambda p,b,d:self.sample(p,b,d,i=r.MAX_IN,o=r.MAX_OUT))
        self.assertEqual(out['stop'],'budget')
        self.assertLess(out['reserved'],64)
        self.assertLessEqual(out['peak_micro'],r.LIMIT)
        self.assertGreater(out['upper_micro']+self.plan[0][out['reserved']]['hold'],r.LIMIT)

    def test_interrupt(self):
        def fail(*args):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            r.collect(self.folder,self.plan,fail,gap=0)
        out = r.review(self.folder,self.plan)
        self.assertEqual((out['stop'],out['upper_micro']),('interrupted',r.HOLD['DS']))

    def test_unknown(self):
        def fail(*args):
            raise TimeoutError
        out = self.simulate(fail)
        self.assertEqual((out['archived'],out['unsettled'],out['reserved'],out['upper_micro']),
                         (0,1,1,r.HOLD['DS']))

    def test_duplicate(self):
        out = self.simulate(lambda p,b,d:self.sample(p,b,d,receipt='same'))
        self.assertEqual((out['archived'],out['reserved'],out['stop']),(1,2,'unknown'))

    def test_missing(self):
        def fail(p,b,d):
            return self.sample(p,b,d,finish='length' if d.name.startswith('01') else 'stop',
                               invalid=d.name.startswith('02'))
        out = self.simulate(fail)
        for s in out['provider'].values():
            self.assertEqual(s['missing'],['PC02'])
            self.assertFalse(s['endpoint_interpretable'])

    def test_invalid_streams(self):
        ok = artificial('K',1,'甲')
        for raw in (ok.split(b'[DONE]')[0],artificial('K',1,'甲',model='other'),
                    artificial('K',1,'乙',i=r.MAX_IN+1),artificial('K',1,'乙',o=r.MAX_OUT+1),
                    ok.replace(b'"content":',b'"tool_calls":[1],"content":')):
            with self.assertRaises(ValueError):
                r.parse('K',raw)

    def test_config(self):
        for j in self.plan[0]:
            p = j['provider']
            b = json.loads(r.body(p,self.plan[1][j['slot']-1]))
            self.assertEqual(b['reasoning_effort'],'low')
            self.assertEqual(len(b['messages']),2)
            self.assertNotIn('tools',b)
            self.assertNotIn('id',b)
            self.assertEqual(b.get('max_tokens',b.get('max_completion_tokens')),16384)
        with patch.dict(r.os.environ,{name:'' for name in r.ENV.values()}):
            with self.assertRaises(SystemExit):
                r.preflight()


if __name__=='__main__':
    unittest.main()
