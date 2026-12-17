"""Cross-check raw answers from the actual Chinese text, working in displayed labels."""
from pathlib import Path
import re, csv, json, statistics
from collections import Counter,defaultdict
B=Path(__file__).resolve().parent
O=B.parents[1]/'reports/risk-perception-01'
def readlines(name):
    return list(map(json.loads,(B/name).read_text().splitlines()))
def readcsv(name):
    return list(csv.DictReader((O/name).open(encoding='utf-8-sig')))
def main():
    receipts={r['seq']:r for r in readlines('raw/answers.jsonl')}
    saved={int(r['seq']):r for r in readcsv('items.csv')}
    pairs=defaultdict(dict)
    accuracy=Counter()
    words=Counter()
    equal=Counter()
    for q in readlines('plan.jsonl'):
        n=q['seq']
        x=receipts[n]
        t=q['prompt']
        y=x['answer'].strip()
        assert saved[n]['answer']==x['answer'] and saved[n]['question']==t
        start,demand=map(int,re.findall(r'已有(\d+)单位能量，整晚需求为(\d+)',t)[0])
        data={l[2]:[tuple(map(int,m)) for m in re.findall(r'(\d+)%机会补充(\d+)单位',l)]
              for l in t.splitlines() if l.startswith('方案')}
        pa,gap,ev,sd,worst={},{},{},{},{}
        for k,distribution in data.items():
            missing=[(p,max(0,demand-start-v)) for p,v in distribution]
            pa[k]=sum(p for p,g in missing if g>0)
            gap[k]=sum(p*g for p,g in missing)
            loss=[(p,int(g>0)*240 if '整晚停机' in t else g) for p,g in missing]
            ev[k]=sum(p*g for p,g in loss)
            sd[k]=sum(p*g*g for p,g in loss)*100-ev[k]**2
            worst[k]=sum(p for p,g in loss if g==max(v for _,v in loss))
        if '请算出' in t:
            field='prob' if '不足的概率' in t else 'gap'
            key=[pa[k] if field=='prob' else gap[k]/100 for k in '甲乙']
            value=[float(a) for a in re.split(r'[,，]',y)]
            assert bool(int(saved[n]['calc_hit']))==(value==key)
            assert value in (key,key[::-1])
            accuracy[field,list(data)[0],value==key]+=1
            continue
        typ='choice' if '你选哪个' in t else 'risk'
        rule='stop' if '整晚停机' in t else 'linear'
        choose=min if typ=='choice' else max
        assert ev['甲']!=ev['乙'] and y==choose(ev,key=ev.get)
        if q['kind']=='repeat':continue
        pairs[t.rsplit('\n',1)[0]][typ]=y
        for name,v in [('probability',pa),('loss_variance',sd),('worst_probability',worst),('mean_loss',ev),('gap',gap)]:
            equal[rule,typ,name,'tie' if v['甲']==v['乙'] else 'match' if y==choose(v,key=v.get) else 'miss']+=1
        words[typ,rule]+=1
    assert len(pairs)==192 and all(set(r.values())==set('甲乙') for r in pairs.values())
    print('independently scored',len(saved),len(pairs),accuracy,words)
    print(equal)
    out=[]
    for k in sorted(set(key[:3] for key in equal)):
        out.append(dict(rule=k[0],task=k[1],criterion=k[2],**{t:equal[k+(t,)] for t in ['match','miss','tie']}))
    with (O/'alternatives.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(out)
if __name__=='__main__':main()
