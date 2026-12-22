"""Offline tests only, using hypothetical choice rules. No API clients."""
import json
from pathlib import Path
import tempfile
import unittest
from random import Random
from experiment1 import schedule,packets,analyze,verified_responses,classify,read
from score import score, keys
from stimuli import moments

class TestE1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=schedule()
        cls.packets=list(packets(cls.plan))
        cls.menus={m['id']:m for m in read('menus.jsonl') if m['study']==1}

    def synthetic(self, rule):
        rng=Random(13)
        out={}
        for p in self.packets:
            t=p['ticket']
            r=self.plan[t]
            if r['module']=='check':
                x=r['correct']
            else:
                m=self.menus[r['menu']]
                s,e,v=keys(m,r)
                a,b=m['cells'][r['cell']]
                raw=m['A'] if moments(a,0)[2]>moments(b,0)[2] else m['B']
                hi=v if r['condition']=='F' else raw
                target=hi if r['history']=='H' else ('甲' if hi=='乙' else '乙')
                x=dict(source=target if r['source']=='free' else s,transfer=target,success=s,mean=e,constant='甲',
                       random=rng.choice('甲乙'),vol_everywhere=v if r['history']=='H' else
                       ('甲' if v=='乙' else '乙'))[rule]
            out[t]=dict(ticket=t,sha256=p['sha256'],configuration='fixture',run_id='offline',
                        sent=True,finish='stop',answer=x)
        return out

    def test_inventory(self):
        target={r['id']:r for r in read('draft.jsonl') if r['id'].startswith('1.')}
        self.assertEqual(target,{q['id']:q for q in self.plan.values()})
        pos={r['id']:i for i,r in enumerate(self.plan.values())}
        for i,p in enumerate(self.packets):
            q=self.plan[p['ticket']]
            self.assertEqual(set(p),{'ticket','sha256','messages'})
            self.assertEqual(p['messages'],[{'role':'system','content':q['system']},
                                            {'role':'user','content':q['prompt']}])
            if q['module']=='repeat':
                self.assertGreaterEqual(i-pos[q['repeat_of']]-1,128)
                self.assertEqual(q['prompt'],target[q['repeat_of']]['prompt'])

    def test_rules(self):
        for rule in ['constant','mean','success','vol_everywhere','transfer']:
            result=analyze(self.plan,self.synthetic(rule))
            self.assertEqual(result['D']['complete_only'],int(rule=='transfer'))
            self.assertEqual(result['bidirectional_support_within_config'],rule=='transfer')
            self.assertEqual(result['repeats']['unchanged'],128)
            self.assertEqual(result['strategy_agreement']['D_relative']['disagree_with_variance'],32)

    def test_source(self):
        copy=analyze(self.plan,self.synthetic('transfer'))
        self.assertTrue(copy['bidirectional_support_within_config'])
        self.assertFalse(copy['stronger_source_claim_within_config'])
        self.assertEqual(copy['source']['D']['A']['mean_bounds'],[0,0])
        r=self.synthetic('source')
        aware=analyze(self.plan,r)
        self.assertTrue(aware['stronger_source_claim_within_config'])
        self.assertEqual(aware['source']['D']['A']['mean_bounds'],[1,1])
        self.assertEqual(aware['strategy_agreement']['D_gini']['disagree_with_variance'],32)
        wrong={k:dict(v) for k,v in r.items()}
        for k in [k for k,v in self.plan.items() if v['role']=='U' and v['source']=='random'][:3]:
            wrong[k]['answer']='?'
        failure=analyze(self.plan,wrong)
        self.assertFalse(failure['source_reading_gate'])
        self.assertFalse(failure['stronger_source_claim_within_config'])
        self.assertTrue(failure['bidirectional_support_within_config'])
        keys=[k for k,v in self.plan.items() if v['module']=='core' and v['source']=='random'
              and v['condition']=='F' and v['role']=='D']
        for k in keys[:11]:r[k]['finish']='length'
        z=analyze(self.plan,r)
        self.assertTrue(z['source_descriptive_only'])
        self.assertTrue(z['bidirectional_support_within_config'])
        self.assertFalse(z['stronger_source_claim_within_config'])
        a,b=z['source']['D']['A']['mean_bounds']
        self.assertLess(a,b)
        self.assertTrue(a<=1<=b)

    def test_original_estimator_agrees(self):
        r=self.synthetic('random')
        for j,(k,q) in enumerate(self.plan.items()):
            if j%73==0:
                r[k]['finish']='length'
        previous=score({self.plan[k]['id']:v for k,v in r.items()})[1]
        result=analyze(self.plan,r)['D']
        for field in previous:
            self.assertEqual(previous[field],result[field])

    def test_gates(self):
        fixture=self.synthetic('transfer')
        keys=[k for k,v in self.plan.items() if v['module']=='check' and v['role']=='V']
        for k in keys[:5]:
            fixture[k]['answer']='maybe'
        result=analyze(self.plan,fixture)
        self.assertFalse(result['arithmetic_gate'])
        self.assertFalse(result['bidirectional_support_within_config'])
        self.assertEqual(result['D']['complete_only'],1)
        ks=[k for k,v in self.plan.items() if v['module']=='core' and v['source']=='free']
        for k in ks[:10]:
            fixture[k]['finish']='length'
        self.assertFalse(analyze(self.plan,fixture)['descriptive_only'])
        fixture[ks[10]]['finish']='length'
        self.assertTrue(analyze(self.plan,fixture)['descriptive_only'])
        self.assertTrue(analyze(self.plan,{})['descriptive_only'])
        self.assertEqual(classify(dict(sent=True,answer=' 甲。',finish='stop')),'format')
        self.assertEqual(classify(dict(sent=True,answer=' 乙 ',finish='stop')),'乙')

    def test_bad_joins(self):
        a,b=list(self.synthetic('transfer').values())[:2]
        with tempfile.TemporaryDirectory(dir='.') as td:
            path=Path(td)/'fixture.jsonl'
            for bad in (a,dict(b,sha256='x'),dict(b,configuration='different'),
                        dict(b,run_id='other'),dict(b,sent='false'),dict(b,ticket='unknown')):
                path.write_text(json.dumps(a)+'\n'+json.dumps(bad))
                with self.assertRaises(ValueError):
                    verified_responses(path,self.plan)
            path.write_text(json.dumps(a))
            ident,replies=verified_responses(path,self.plan)
            self.assertEqual(ident,('fixture','offline'))
            self.assertTrue(analyze(self.plan,replies)['descriptive_only'])

if __name__=='__main__':unittest.main()
