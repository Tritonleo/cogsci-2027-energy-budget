"""Separate post-hoc diagnostic on the 96 legacy E2 checks. No new responses."""
from design import BASE,csvrows,data
from protocol import verify,wire
from pathlib import Path
from collections import Counter,defaultdict
from itertools import combinations
import csv,sys

def audit(out):
    verify()
    txt={x['ticket']:x['messages'][1]['content'] for x in wire.read(BASE/'e2-frozen.jsonl')}
    source=csvrows('reports/risk-05-e2/replay/Q-items.csv')
    table=[]
    stems=defaultdict(list)
    for q in source:
        if q['module']!='check' or q['role'] not in ['S','E','V']:continue
        ticket,kind=q['ticket'],q['role']
        s=txt[ticket]
        m=data({'prompt':s})
        vals=[m[k][0][i] for k in '甲乙' for i in (0,1,2)]
        assert all(vals[i]!=vals[i+3] for i in range(3))
        keys=[(min if i==2 else max)(m,key=lambda k:m[k][0][i]) for i in (0,1,2)]
        target=keys['SEV'.index(kind)]
        assert target==q['correct']
        separated=int(keys.count(target)==1)
        assert q['finish']=='stop' and q['sent']=='True'
        assert q['answer'] in ('甲','乙') and q['answer']==q['result']
        row=[ticket,kind,*[f'{float(a):.8f}'.rstrip('0').rstrip('.') for a in vals],*keys,target,separated,q['answer'],s]
        table.append(row)
        stems[s.rsplit('\n',1)[0]].append(row)
    assert len(table)==96
    with (out/'history.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['original','kind','p_A','mean_A','variance_A','p_B','mean_B','variance_B','higher_p','higher_mean','lower_variance','target','against_both','historical_3.7_check_answer','prompt'])
        w.writerows(table)
    print('Archive by kind, against both other cues, correct',dict(Counter((q[1],q[-3],q[-2]==q[-4]) for q in table)))
    print('Identical stem counts, by number of different questions',Counter(map(len,stems.values())))
    changes=Counter()
    for stem,records in stems.items():
        assert len({x[1] for x in records})==len(records)
        for a,b in combinations(records,2):changes[a[-4]!=b[-4],a[-2]!=b[-2]]+=1
    print('Within identical stems: target changes / answer changes',dict(changes))
if __name__=='__main__':audit(Path(sys.argv[1]))
