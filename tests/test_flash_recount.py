import csv
import re
import unittest
from collections import Counter
from flash_low import DIR, NAME, LIMIT
from final_check import BASE, OUT, read_lines, load, questions
from report_flash_low import tables, low_records
from qualification_scoring import phases
from test_final_check import oracle


class FlashRecount(unittest.TestCase):
    def test_files(self):
        for folder,results in zip([OUT/'flash-low',OUT],tables(),strict=True):
            for key,rows in results.items():
                with (folder/(key+'.csv')).open(encoding='utf-8-sig') as f:
                    self.assertEqual(list(csv.DictReader(f)),
                                     [{k:str(v) for k,v in r.items()} for r in rows])

    def test_check(self):
        table,agg=tables()
        s=table['check_summary'][0]
        counts=Counter()
        groups=Counter()
        for q,r in zip(questions(),low_records()['check'],strict=True):
            answer=r['raw'].strip()
            if q['part']=='chance':
                answer=answer.rstrip('％%').strip()
            success=answer==oracle(q) and r['finish']=='stop'
            counts[q['part']]+=success
            groups[q['board']]+=success
        self.assertEqual([counts[k] for k in ('low','high','chance')],[s['low'],s['high'],s['chance']])
        self.assertEqual(s['all_correct'],sum(v==3 for v in groups.values()))
        self.assertEqual([r['model'] for r in agg['all_eligibility'] if r['eligible']],[NAME])

    def test_screen_and_technical(self):
        table,_=tables()
        rs=low_records()
        labels={}
        hit=Counter()
        for q,r in zip(phases()['screen'],rs['screen'],strict=True):
            a=r['raw'].strip()
            if q['task']=='probability':
                a=a.rstrip('％%').strip()
            hit[q['task']]+=r['finish']=='stop' and a==q['gold']
            if q['task']=='dominance':
                lab=re.findall('([甲乙])地固定',q['prompt'])[0]
                first=re.findall('([甲乙])地',q['prompt'])[0]
                labels[q['board'],lab,first==lab]=a
        for i in range(1,11):
            for lab in '甲乙':
                a,b=labels[i,lab,False],labels[i,lab,True]
                hit['position']+=a==b and a in ['甲','乙']
            for first in [False,True]:
                hit['label']+={labels[i,k,first] for k in '甲乙'}=={'甲','乙'}
        for k in ['arithmetic','threshold','probability','dominance','label','position']:
            self.assertEqual(table['screen_summary'][0][k],hit[k])
        for q,r in zip(phases()['technical'],rs['technical'],strict=True):
            a=r['raw'].strip()
            if q['kind']=='A':
                b,g,k,t=map(int,re.findall(r'[0-9]+',q['prompt']))
                hit['A']+=a==('能' if b>=t+k-g else '不能')
            else:
                hit[q['condition']]+=a in ['甲','乙']
        tech=table['technical_summary'][0]
        self.assertEqual([hit[k] for k in ('A','N','C')],[tech['calibration'],tech['valid_N'],tech['valid_C']])

    def test_total_bill(self):
        total=0
        for folder in [BASE/'api-01',DIR]:
            for f in folder.rglob('*.jsonl'):
                for r in read_lines(f):
                    self.assertNotIn('reasoning_content',r)
                    a,b=(2,8) if r['requested']=='deepseek-flash' else (9,27)
                    total+=a*r['input']+b*r['output']
        self.assertEqual(total,load(DIR/'complete.json')['estimated_total_upper_micro_cny'])
        self.assertLess(total,LIMIT)
