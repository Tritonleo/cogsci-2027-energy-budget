import unittest
from caraco import material, MODELS
from caraco_score import score, paired, summarize

class Scoring(unittest.TestCase):
    def test_extremes(self):
        r=paired([(1,0),(0,1),(None,1),(0,None)])
        self.assertEqual((r['paired_delta'],r['delta_min'],r['delta_max']),(0,-.5,0))
        self.assertIsNone(paired([(None,None)])['paired_delta'])
        self.assertEqual(paired([(1,0),(1,0),(None,None)])['reversal_all_fills'],1)

    def test_predictable_and_label(self):
        qs=material()
        for fixed in (False,True):
            records=[]
            for q in qs:
                if q['task']=='choice':
                    v=q['variable_label']
                    a='乙' if fixed else (v if q['margin']<0 else ('乙' if v=='甲' else '甲'))
                else:
                    a=q['gold']
                records.append(dict(finish='stop',raw=a))
            data=summarize(score(qs,{m:records for m in MODELS}))
            self.assertTrue(all(x['paired_delta']==int(not fixed) for x in data['contrasts']))
            for row in data['swaps']:
                self.assertEqual(row['changed'],int(fixed and row['swap']=='label')*16)
            self.assertTrue(all(x['same']==32 for x in data['frames']))
