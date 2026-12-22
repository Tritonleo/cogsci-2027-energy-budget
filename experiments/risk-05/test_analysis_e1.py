"""All responses in this file are synthetic. Does not read or write the archive."""
import unittest
import analyze_e1 as a
class Tests(unittest.TestCase):
    def test_simulated(self):
        plan=a.e.schedule()
        ans={}
        for t,q in plan.items():
            if q['module']=='check':
                answer=q['correct']
            elif q['source']=='free':
                answer=a.e.predict(q)['variance'] if q['condition']=='F' else a.e.predict(q)['raw']
            else:answer='甲'
            ans[t]=dict(answer=answer,sent=True,finish='stop')
        r,items,groups=a.extended(plan,ans)
        self.assertEqual(len(items),1280)
        self.assertEqual(len(groups),32)
        self.assertEqual(r['complete_group_stats']['D_A']['mean'],1)
        self.assertEqual(r['complete_group_stats']['D_free_T1']['mean'],1)
        self.assertTrue(r['frozen']['stronger_source_claim_within_config'])
        self.assertEqual(r['frozen']['repeats']['unchanged'],128)
        ans.pop(next(t for t,q in plan.items() if q['source']=='free' and q['role']=='D' and q['module']=='core'))
        r,_,_=a.extended(plan,ans)
        self.assertTrue(r['frozen']['descriptive_only'])
        self.assertEqual(r['complete_group_stats']['D_free_T1']['n'],31)
if __name__=='__main__':unittest.main()
