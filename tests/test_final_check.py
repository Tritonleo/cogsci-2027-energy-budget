from collections import Counter,defaultdict
import re
import unittest
from final_check import verify, questions, technical, check_answers


def oracle(q):
    b,lo,hi,k,t=map(int,re.findall(r'[0-9]+',q['prompt']))
    assert t==120
    need=t+k-b
    if '若实际' in q['prompt']:
        actual=lo if '若实际获得低档' in q['prompt'] else hi
        return '能' if actual>=need else '不能'
    return '100' if need<=lo else ('0' if need>hi else '50')


class FinalCheck(unittest.TestCase):
    def test_pairs(self):
        verify()
        q=questions()
        self.assertEqual(len({r['prompt'] for r in q}),72)
        self.assertEqual(len({r['id'] for r in q}),72)
        self.assertEqual(len({r['seed'] for r in q}),24)
        c=Counter(r['gold'] for r in q)
        self.assertEqual(c,{'能':24,'不能':24,'0':8,'50':8,'100':8})
        g=defaultdict(list)
        for r in q:
            self.assertEqual(r['gold'],oracle(r))
            g[r['board']].append(r)
        for grp in g.values():
            self.assertEqual({x['part'] for x in grp},{'low','high','chance'})
            self.assertEqual(len({x['prompt'].split('才算达标。')[0] for x in grp}),1)

    def test_decisions(self):
        q=questions()
        def cases(part,n,answer):
            rows=[]
            for r in q:
                val=oracle(r)
                if r['part']==part and n>0:
                    val=answer
                    n-=1
                rows.append(dict(id=r['id'],raw=val))
            return check_answers('test',rows)
        _,b,p,s=cases('',0,'')
        self.assertTrue(s['passed'])
        self.assertEqual(s['all_correct'],24)
        self.assertEqual(Counter(x['should_change'] for x in p),{True:8,False:4})
        self.assertEqual(len(b),24)
        for part,target in [('low',1),('high',1),('chance',2)]:
            self.assertTrue(cases(part,target,'')[3]['passed'])
            self.assertFalse(cases(part,target+1,'')[3]['passed'])
        self.assertEqual(cases('chance',24,'50')[3]['chance'],8)
        self.assertFalse(cases('chance',24,'50')[3]['passed'])

    def test_technical(self):
        rows=technical()
        self.assertEqual(len({r['id'] for r in rows}),96)
        c=Counter((r['sigma'],r['template'],r['condition'],r['variable_first'],r['variable_label'])
                  for r in rows if r['kind']=='choice')
        self.assertEqual(len(c),48)
        self.assertEqual(set(c.values()),{1})
