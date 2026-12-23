"""Offline synthetic recovery, missingness and negative control tests."""
import json,unittest
from collections import Counter
from random import Random
from unittest.mock import patch
from challenge import design,evaluate,simulate
from experiment2 import schedule,analyze,keys,read
from score import score

class TestE2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=schedule(2)
        cls.ms={m['id']:m for m in read('menus.jsonl') if m['study']==2}

    def fixture(self,rule):
        r=Random(99)
        rows={}
        for ticket,q in self.plan.items():
            if q['module']=='check':
                ans=q['correct']
            else:
                s,e,v=keys(self.ms[q['menu']],q)
                h=v if q['history']=='H' else ('乙' if v=='甲' else '甲')
                ans={'copy':h,'agent':s if q['role']=='D' and s==e else h,
                     'both':s if s==e else h,'random':r.choice('甲乙')}[rule]
                if q['source']=='random' and rule!='copy':ans=s
            rows[ticket]=dict(answer=ans,finish='stop',sent=True)
        return rows

    def test_patterns(self):
        for rule in ['copy','agent','both']:
            z=analyze(self.plan,self.fixture(rule),False)
            self.assertEqual(z['free']['T2']['complete_only'],int(rule=='agent'))
            self.assertEqual(z['role_pattern_within_config'],rule=='agent')
            self.assertEqual(z['source_delta']['P_pooled']['complete_only'],int(rule=='agent')+.5*int(rule=='both'))
            self.assertEqual(z['random']['T2']['complete'],32)
            self.assertEqual(z['source_P_direction'],rule!='copy')
            self.assertEqual(z['source_D_direction'],rule!='copy')
            self.assertEqual(z['repeats']['random']['same'],64)
            json.dumps(z,allow_nan=False)

    def test_gates(self):
        r=self.fixture('agent')
        k=[k for k,q in self.plan.items() if q['module']=='core' and q['source']=='free']
        for i in k[:40]:r[i]['finish']='length'
        self.assertFalse(analyze(self.plan,r,False)['descriptive_only'])
        r[k[40]]['finish']='length'
        self.assertTrue(analyze(self.plan,r,False)['descriptive_only'])
        self.assertTrue(analyze(self.plan,{},False)['descriptive_only'])
        r=self.fixture('agent')
        for i in [k for k,q in self.plan.items() if q['role']=='V'][:5]:r[i]['answer']='?'
        self.assertFalse(analyze(self.plan,r,False)['role_pattern_within_config'])

    def test_agreement(self):
        r=self.fixture('random')
        for k in list(r)[::73]:r[k]['finish']='length'
        self.assertEqual(analyze(self.plan,r,False)['free']['T2'],
                         score({self.plan[k]['id']:v for k,v in r.items()})[2])

    def test_folds(self):
        fold={}
        for q,m,k,*_ in design():
            self.assertEqual(fold.setdefault(m,k),k)
            self.assertNotIn('.rnd',q)
        self.assertEqual(Counter(fold.values()),{k:16 for k in range(8)})
        self.assertEqual(evaluate({})['complete'],0)
        a=simulate('fixed',510231)
        for q,m,k,*_ in design():
            if int(m.split('.')[1])<=33:a.pop(q,None)
        skipped=evaluate(a)
        self.assertEqual(skipped['complete'],95)
        self.assertEqual(skipped['skipped_ids'],[f'2.{i:02d}' for i in range(1,34)])

    def test_fit_failure_keeps_main(self):
        with patch('challenge.fit',side_effect=RuntimeError('test optimizer failure')):
            result=analyze(self.plan,self.fixture('agent'))
        self.assertEqual(result['free']['T2']['complete_only'],1)
        self.assertTrue(result['role_pattern_within_config'])
        self.assertFalse(result['evidence_beyond_baselines'])
        self.assertEqual(result['challenge']['fit_failures']['role'],'test optimizer failure')
        self.assertEqual(len(result['challenge']['unavailable']),5)
        json.dumps(result,allow_nan=False)

    def test_source_directions_separate(self):
        rows=self.fixture('agent')
        copy=self.fixture('copy')
        for k,q in self.plan.items():
            if q['role']=='D':rows[k]=copy[k]
        z=analyze(self.plan,rows,False)
        self.assertTrue(z['source_quality_ok'])
        self.assertTrue(z['source_P_direction'])
        self.assertFalse(z['source_D_direction'])

    def test_known_mechanisms(self):
        for i,t in enumerate(('none','fixed','shared','cues','role')):
            r=evaluate(simulate(t,510230+i))
            self.assertEqual(r['predictive_screen_only'],t=='role')
            self.assertEqual(len(r['against']['role vs fixed']['by_group']),128)
            json.dumps(r,allow_nan=False)
if __name__=='__main__':unittest.main()
