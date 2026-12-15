import csv
from collections import Counter
import re
import unittest
from final_check import BASE, OUT, read_lines
from report_qualification import compute


def score_text(prompt,raw):
    values=list(map(int,re.findall(r'[0-9]+',prompt)))
    b,lo,hi,k,t=values
    possible=[b+v-k for v in (lo,hi)]
    answer=raw.split('\n')[0].strip()
    if '若实际' not in prompt:
        return answer.rstrip('%％').strip()==str(sum(50 for v in possible if v>=t))
    return answer==('能' if possible[int('实际获得高档' in prompt)]>=t else '不能')


class Recount(unittest.TestCase):
    def test_final_check(self):
        if not (OUT/'check_summary.csv').is_file():
            self.skipTest('Collection in progress')
        tables=compute()
        for name,rows in tables.items():
            with (OUT/(name+'.csv')).open(encoding='utf-8-sig') as f:
                self.assertEqual(list(csv.DictReader(f)),
                                 [{k:str(v) for k,v in r.items()} for r in rows])
        questions=read_lines(BASE/'prompts.jsonl')
        for results in tables['check_summary']:
            name=results['model']
            path=(BASE/'qwen32-01/responses.jsonl' if name=='Qwen2.5-32B' else
                  BASE/'api-01'/name/'check.jsonl')
            raw=read_lines(path)
            self.assertEqual(len(raw),72)
            got=Counter()
            groups=Counter()
            for q,r in zip(questions,raw,strict=True):
                self.assertEqual(q['id'],r['id'])
                success=score_text(q['prompt'],r['raw'])
                got[q['part']]+=success
                groups[q['board']]+=success
            for part in ('low','high','chance'):
                self.assertEqual(got[part],results[part])
            self.assertEqual(sum(n==3 for n in groups.values()),results['all_correct'])
            self.assertEqual(got['low']>=23 and got['high']>=23 and got['chance']>=22,
                             results['passed'])

    def test_api_screen(self):
        if not (BASE/'api-01/complete.json').exists():
            self.skipTest('No completed paid screen')
        tables=compute()
        for result in tables['screen_summary']:
            name=result['size']
            responses=read_lines(BASE/'api-01'/name/'screen.jsonl')
            prompts=read_lines(BASE.parent/'ability-v1/prompts.jsonl')
            counts=Counter()
            labels={}
            for q,r in zip(prompts,responses,strict=True):
                answer=r['raw'].split('\n')[0].strip()
                if q['task']=='probability':
                    answer=answer.rstrip('%％').strip()
                counts[q['task']]+=answer==q['gold']
                if q['task']=='dominance':
                    label=re.findall('([甲乙])地固定',q['prompt'])[0]
                    first_label=re.findall('([甲乙])地',q['prompt'])[0]
                    labels[(q['board'],label,label==first_label)]=answer
            for i in range(1,11):
                for lab in '甲乙':
                    a,b=labels[i,lab,False],labels[i,lab,True]
                    counts['position']+=a==b and a in ('甲','乙')
                for first in (True,False):
                    counts['label']+={labels[i,l,first] for l in '甲乙'}=={'甲','乙'}
            for task in ('arithmetic','threshold','probability','dominance','label','position'):
                self.assertEqual(counts[task],result[task])
            self.assertEqual(result['pass_all'],all(counts[k]>=t for k,t in zip(
                ('arithmetic','threshold','probability','dominance','label','position'),
                (19,19,18,36,18,18))))
