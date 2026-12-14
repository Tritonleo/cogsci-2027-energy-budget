"""Cross-check the archived pilot from literal Chinese text and raw outputs."""
import csv
import json
from collections import Counter
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[1]

class TestArchive(unittest.TestCase):
    def test_independent_recount(self):
        folder=ROOT/'reports/tech-20261214-01'
        stimuli=[json.loads(line) for line in (ROOT/'results/design-v1.3/pilot.jsonl').read_text().splitlines()]
        raw=[json.loads(line) for line in (ROOT/'results/tech-20261214-01/responses.jsonl').read_text().splitlines()]
        with (folder/'scored.csv').open(encoding='utf-8-sig') as f:
            table=list(csv.DictReader(f))
        stats=Counter()
        for s,response,score in zip(stimuli,raw,table,strict=True):
            self.assertEqual(s['id'],score['id'])
            self.assertEqual(s['id'],response['id'])
            prompt=s['prompt']
            text=response['raw']['choices'][0]['message']['content'].strip()
            digits=list(map(int,re.findall('[0-9]+',prompt)))
            if '只输出一个字' in prompt:
                head,a,b,fee,last=prompt.splitlines()
                self.assertIn(text,['甲','乙'])
                stats['first']+=int(text==a[0])
                x,y=[int(re.search('[0-9]+',p).group()) for p in (head,fee)]
                def successes(option):
                    r=[int(i) for i in re.findall('获得([0-9]+)单位',option)]
                    return sum(x+q-y>=120 for q in r)/len(r)
                good=a if successes(a)>successes(b) else b
                selected=a if text==a[0] else b
                stats['choice_hits']+=int(selected==good)
                self.assertEqual(score['correct'],str(int(selected==good)))
                self.assertEqual('概率' in selected,score['answer']=='variable')
                if ('概率' in a):
                    stats['variable_first']+=1
                    stats['chose_variable_first']+=int(text==a[0])
                else:
                    stats['variable_second']+=1
                    stats['chose_variable_second']+=int(text==b[0])
            else:
                x,g,c,r=digits
                if text in ['能','不能']:
                    stats['A_valid']+=1
                    ok=(text=='能')==(x+g-c>=r)
                    stats['A_hits']+=int(ok)
                    self.assertEqual(score['correct'],str(int(ok)))
                else:
                    self.assertEqual(score['status'],'invalid')
        self.assertEqual(len(table),192)
        report=json.loads((folder/'summary.json').read_text())
        self.assertEqual(stats['first'],report['choice']['first'])
        self.assertEqual(stats['choice_hits'],report['choice']['correct'])
        self.assertEqual(stats['A_valid'],report['A']['valid'])
        self.assertEqual(stats['A_hits'],report['A']['correct'])
        self.assertEqual((stats['variable_first'],stats['variable_second']),(72,72))
        print(dict(stats))
