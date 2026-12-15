import csv
import unittest
from ability_diagnostics import diagnostics, exact_equation, first_judgment
from ability_screen import SIZES, OUT


class TestDiagnostics(unittest.TestCase):
    def test_equation_match(self):
        q=dict(reserve=92,gain=35,cost=10,gold='117')
        for s in ['92 + 35 - 10 = 117\n\n','92+35−10＝117']:
            self.assertTrue(exact_equation(q,s))
        for s in ['92+35-10=', '92+35-10=116', '93+34-10=117','117','117是结果','92+35-10=117?']:
            self.assertFalse(exact_equation(q,s))

    def test_leading(self):
        for s,a in [('能量充足',''),('能。','能'),('不能。结算后','不能'),
                    ('能，理由','能'),('不能','不能'),('无法判断','')]:
            self.assertEqual(first_judgment(s),a)

    def test_summary(self):
        if not (OUT/'format.csv').exists():
            self.skipTest('Awaiting full report')
        tables=[diagnostics(s) for s in SIZES]
        for table,detail,categories,judge in tables:
            for r in judge:
                self.assertEqual(r['yes']+r['no']+r['other'],r['n'])
            self.assertEqual(sum(r['n'] for r in table),100)
            for row in table:
                self.assertEqual(row['correct']+row['valid_wrong']+row['invalid'],row['n'])
            for row in detail:
                self.assertEqual(sum(row[k] for k in ('both_correct','same_wrong','changed','incomplete')),20)
            self.assertEqual(sum(r['n'] for r in categories),80)
        for i,name in enumerate(('format','stability','by_answer','leading_judgment')):
            with (OUT/(name+'.csv')).open(encoding='utf-8-sig') as f:
                self.assertEqual(list(csv.DictReader(f)),[{k:str(v) for k,v in r.items()}
                                 for tab in tables for r in tab[i]])
