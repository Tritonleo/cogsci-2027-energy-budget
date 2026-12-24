"""Independent checks and post-hoc literal shortcut, using no API or private files."""
from pathlib import Path
import csv,json,re,sys
from collections import Counter
from decimal import Decimal as D,ROUND_CEILING
def check(out):
    r=out/'replay'
    a=[json.loads(s) for s in (out/'final.jsonl').read_text().splitlines()]
    def read(name):
        with (r/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
    xs=read('kimi.csv'); ps=read('paired.csv');e=read('E2-reference.csv')
    amount=known=0
    assert len(a)==len(xs)==len(ps)==len(set(x['ticket'] for x in a))==48
    assert len(set(x['question'] for x in xs))==48
    baseline=[]
    for y,x,p in zip(a,xs,ps):
        assert y['ticket']==x['ticket']=='K-'+p['item'] and y['final']==x['final']
        assert y['finish']=='stop'
        actual=y['final'].strip()
        opts={re.sub('[。*]','',line.strip()) for line in actual.splitlines()}&{'抽签','设备限制','本人'}
        assert opts=={p['K']} and p['K']==x['separate']==actual==x['whole']
        intro=x['question'].splitlines()[1]
        guess='设备限制' if '设备限制' in intro else '抽签' if '随机' in intro or '抽签' in intro else '本人'
        baseline.append(dict(item=p['item'],source_sentence=intro,rule=guess,correct=p['key'],K=p['K']))
        assert x['correct']==p['key']
        assert y['upper_micro']==int((max(D(y['reported_usd'])*1000000,D(2*y['input_tokens']+10*y['output_tokens']))*D('7.5')).to_integral_value(rounding=ROUND_CEILING))
        amount+=y['upper_micro']
        known+=D(y['reported_usd'])
    for i in range(1,17):
        tri=[x['question'].splitlines() for x in xs if int(x['group'])==i]
        assert len(tri)==3 and len(set(t[1] for t in tri))==3 and len({tuple(t[:1]+t[2:]) for t in tri})==1
    assert len(e)==32 and not {z['text'] for z in e}.intersection(x['question'] for x in xs)
    assert all(z['DS']==z['key']==z['Q'] for z in e)
    bill=json.loads((r/'billing.json').read_text())
    assert amount/1e6==bill['upper_cny'] and known==D(bill['reported_usd'])
    s=json.loads((r/'summary.json').read_text())
    for k in 'KFNLHX':
        for source,letter in [('self','S'),('forced','D'),('random','R')]:
            rows=[x for x in ps if x['item'].endswith(letter)]
            assert len(rows)==16 and sum(x[k]==x['key'] for x in rows)==s['by_profile'][k][source]['correct']
    with (r/'cue.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(baseline[0]),lineterminator='\n');w.writeheader();w.writerows(baseline)
    print('Post-hoc source-only control correct:',sum(x['rule']==x['correct'] for x in baseline),'/48')
    print('Independent verification of 48 Kimi, 240 Qwen, 32 historical pairs and costs passed.')
if __name__=='__main__':check(Path(sys.argv[1]))
