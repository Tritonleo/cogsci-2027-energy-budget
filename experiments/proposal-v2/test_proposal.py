"""Local checks for draft prompts and numeric keys. Never invoke a paid service."""
import json
import re
import unittest
from decimal import Decimal
from collections import defaultdict
from pathlib import Path

import prompts
import verify

HERE=Path(__file__).resolve().parent


class DraftChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=[json.loads(x) for x in (HERE/'candidate.jsonl').read_text().splitlines()]
        cls.main=prompts.make('main')
        cls.pilot=prompts.make('pilot')

    def test_numeric(self):
        verify.check(self.rows)
        self.assertEqual([len(self.main),len(self.pilot)],[1864,60])
        self.assertFalse({r['prompt'] for r in self.main} & {r['prompt'] for r in self.pilot})

    def test_order(self):
        for rows in (self.main,self.pilot):
            groups=defaultdict(dict)
            for r in rows:
                if r['group']!='calibration':
                    groups[r['group'],r['item'],r['mode']][r['reverse']]=r['prompt']
            for d in groups.values():
                pre,first,second,end=d[False].splitlines()
                self.assertEqual(d[True].splitlines(),[pre,second,first,end])
            for (g,k,m),d in groups.items():
                if m=='open':
                    self.assertFalse('概率最大' in d[False])
                    self.assertEqual(groups[g,k,'target'][False].replace(prompts.GOALS['target'],''),d[False])
                if m=='gain':
                    revised=groups[g,k,'loss'][False]
                    a,b=map(Decimal,re.search(r'Keep ([\d.]+) of the (\d+)',d[False]).groups())
                    self.assertIn(f'Lose only {b-a} of the {b}',revised)
                    self.assertEqual(re.sub(r'Keep [\d.]+ of','of',d[False]),re.sub(r'Lose only [\d.]+ of','of',revised))

    def test_rendered_lottery(self):
        source={r['id']:r for r in self.rows}
        for q in self.main+self.pilot:
            if q['mode'] not in ('target','ev'):
                continue
            r=source[q['item'][:9]]
            pre,a,b,_=q['prompt'].splitlines()
            initial,goal=map(int,re.findall(r'\d+',pre))
            values={}
            for s in (a,b):
                gains=[(int(p),int(g)) for p,g in re.findall(r'(\d+)%机会获得(\d+)',s)]
                if not gains:
                    gains=[(100,int(re.search(r'固定获得(\d+)',s)[1]))]
                self.assertEqual(sum(p for p,g in gains),100)
                values[s[0]]=sum(p*(g if q['mode']=='ev' else (initial+g>=goal)) for p,g in gains)
            self.assertNotEqual(values['甲'],values['乙'])
            if r['family']=='simple':
                answer=r['answers'][r['balances'].index(initial)]
                want_x=answer=='sure'
                x=r['label_sure']
            else:
                answer=r['answers']['threshold' if q['mode']=='target' else 'ev'] if r['family']=='conflict' else r['answers'][r['targets'].index(goal)]
                want_x=answer=='X'
                x=r['label_x']
            self.assertEqual(max(values,key=values.get)==x,want_x)


if __name__=='__main__':
    unittest.main()
