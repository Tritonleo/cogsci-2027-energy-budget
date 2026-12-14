import unittest
from summarize import interval,describe

class TestSummary(unittest.TestCase):
    def test_wilson(self):
        self.assertEqual(interval(0,0),None)
        self.assertAlmostEqual(interval(24,48)[0],0.363893,places=5)
        self.assertAlmostEqual(interval(48,48)[1],1)

    def test_balance(self):
        trials=[dict(kind='choice',answer=a,variable_first=f,status='valid',text=label,correct=0)
                for a,f,label in [('variable',True,'甲'),('fixed',False,'甲'),('fixed',True,'乙')]]
        trials.append(dict(kind='choice',status='invalid',answer=None,correct=None))
        s=describe(trials)
        self.assertEqual((s['first'],s['valid'],s['trials']),(2,3,4))
        self.assertEqual(s['label_counts'],{'甲':2,'乙':1})

    def test_calibration(self):
        rows=[dict(kind='A',answer=ans,status='valid',correct=c) for ans,c in
              [('不能',1),('能',1),('不能',0),('不能',0),('能',0)]]
        s=describe(rows)
        self.assertEqual((s['false_yes'],s['false_no'],s['accuracy']),(1,2,0.4))
