import json
import unittest
from unittest.mock import patch

from flash_low import one, MODEL, replies, estimate, initial_cost, LIMIT
from qualification_scoring import phases


class FlashLow(unittest.TestCase):
    def test_no_private_fields(self):
        row=phases()['check'][0]
        response={'id':'test','model':MODEL,'usage':{'prompt_tokens':62,'completion_tokens':89,
            'completion_tokens_details':{'reasoning_tokens':88}},
            'choices':[{'message':{'content':'能','reasoning_content':'excluded provider field'},
                        'finish_reason':'stop'}]}
        with patch('flash_low.send',return_value=(200,response)) as fake:
            sample=one('test credential','check',row)
        self.assertEqual(sample['reasoning'],88)
        self.assertEqual(sample['raw'],'能')
        self.assertNotIn('excluded provider field',json.dumps(sample))
        self.assertNotIn('test credential',json.dumps(sample))
        self.assertNotIn('gold',fake.call_args.args[1])
        self.assertEqual(len(fake.call_args.args[1]['messages']),2)
        self.assertEqual(fake.call_args.args[1]['reasoning_effort'],'low')

    def test_response(self):
        rs=[dict(id=str(i),raw=raw,finish=f) for i,(raw,f) in enumerate(
            [('能\n','stop'),('能\n理由','stop'),('能','length'),('','stop')])]
        self.assertEqual([r['raw'] for r in replies(rs)],['能','','',''])

    def test_budget(self):
        self.assertLess(sum(estimate(r) for r in phases()['check'])+initial_cost(),LIMIT)
