import unittest
from unittest.mock import patch
from deepseek_qualify import MODELS, SETTINGS, bound, payload, price, run_one, NoRedirect
from qualification_scoring import tech_score, qualification, phases
from final_check import verify


class QualificationAPI(unittest.TestCase):
    def test_no_gold(self):
        verify()
        cases=phases()
        self.assertEqual(list(map(len,cases.values())),[72,100,96])
        for rows in cases.values():
            for q in rows:
                for m in MODELS:
                    body=payload(m,q)
                    self.assertEqual(set(body),set(SETTINGS)|{'model','messages'})
                    self.assertEqual([x['content'] for x in body['messages']],[q['system'],q['prompt']])
                    self.assertEqual(body['thinking']['type'],'disabled')
                    self.assertGreaterEqual(bound(m,q),price(m,dict(input=100,output=16)))
        self.assertIsNone(NoRedirect().redirect_request(None,None))

    def test_pass_requires_both(self):
        cases=phases()
        checks,skills=([dict(id=q['id'],raw=q['gold']) for q in cases[k]] for k in ['check','screen'])
        self.assertTrue(qualification('test',checks,skills)[0])
        constant=[dict(id=q['id'],raw='50' if q['part']=='chance' else q['gold']) for q in cases['check']]
        self.assertFalse(qualification('test',constant,skills)[0])
        self.assertFalse(qualification('test',checks,[dict(id=r['id'],raw='甲') for r in skills])[0])
        with self.assertRaises(ValueError):
            qualification('test',checks,skills[:-1])

    def test_technical_gate_does_not_select_risk(self):
        cases=phases()['technical']
        for label in ('甲','乙'):
            rs=[dict(id=q['id'],raw=label if q['kind']=='choice' else
                     ('能' if q['gain']>=120+q['cost']-q['B'] else '不能')) for q in cases]
            self.assertTrue(tech_score('test',rs)[1]['passed'])
            for i,r in enumerate([r for r,q in zip(rs,cases) if q['kind']=='A'][:3]):
                r['raw']='invalid'
                m=tech_score('test',rs)[1]
                self.assertEqual(m['passed'],i<2)
                self.assertEqual(m['lower_95']>=0.85,i<2)

    def test_fields_and_http_errors(self):
        q=phases()['check'][0]
        sample={'choices':[{'message':{'content':'能'},'finish_reason':'stop'}],
                'usage':{'prompt_tokens':90,'completion_tokens':3,'prompt_cache_hit_tokens':12},
                'model':MODELS[0],'id':'synthetic'}
        with patch('deepseek_qualify.send',return_value=(200,sample)):
            row=run_one('test credential',MODELS[0],'check',q)
            self.assertEqual(row['raw'],'能')
            self.assertEqual(price(MODELS[0],row),204)
            self.assertNotIn('test credential',str(row))
        with patch('deepseek_qualify.send',return_value=(402,None)):
            row=run_one('test credential',MODELS[0],'check',q)
            self.assertEqual(row['status'],402)
            self.assertNotIn('raw',row)
