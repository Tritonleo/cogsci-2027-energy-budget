"""Second pass. Use displayed words and raw choices, independently of the generator and score functions."""
import csv,json,re,hashlib,statistics
from pathlib import Path
from fractions import Fraction
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'reports/risk-perception-03r'
def read(p):return list(map(json.loads,p.read_text().splitlines()))
def tab(s):
    with (OUT/s).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def parse(q):
    stem,*lines,last=q['prompt'].splitlines()
    assert '多数' not in q['prompt']
    info={}
    for s in lines:
        label=s[2]
        risk=next(t for t in s.split('，') if '少运行' in t)
        prob,v=re.findall(r'[0-9]+(?:\.[0-9]+)?',risk)
        slots=int(Fraction(prob)*10)
        assert 1<=slots<=999
        vals=[int(v)]*slots+[0]*(1000-slots)
        m=sum(vals)
        info[label]=(m,sum(t*t for t in vals)*1000-m*m)
        probabilities=[Fraction(x) for x in re.findall(r'([0-9.]+)%',s)]
        if len(probabilities)>1:assert sum(probabilities)==100
    assert set(info)==set('甲乙')
    x,y=sorted(info,key=lambda i:info[i][1])
    assert info[x][1]<info[y][1]
    cost=Fraction(60*(info[x][0]-info[y][0]),1000)
    assert cost in [-60,-6,0,6,60]
    if stem.startswith('设备今晚'):
        sty='R' if '对你' in last else 'D'
    elif '机会不损失' in lines[0]:sty='S'
    else:
        sty=''.join('1' if u else '0' for u in ['采用' in last,'可以完整运行' in lines[0],'两者没有差别' in last])
    return x,int(cost),sty
def main():
    plan={q['seq']:q for q in read(HERE/'plan.jsonl')}
    raw={r['seq']:r for r in read(HERE/'raw/answers.jsonl')}
    old=read(HERE.parent/'risk-perception-02/plan.jsonl')
    baseline={q['payload_hash'] for q in old if q['task']=='choice' and q['group'] in ['main','rewrite'] and q['d10']==0}
    assert {plan[i]['payload_hash'] for i in range(1,97)}==baseline and len(baseline)==96
    if len(raw)>96:assert max(raw[i]['end_utc'] for i in range(1,97))<=min(a['start_utc'] for n,a in raw.items() if n>96)
    items={int(r['seq']):r for r in tab('items.csv')}
    assert set(items)==set(raw)
    group=defaultdict(Counter)
    pairs={}
    repeat=Counter()
    for n in sorted(raw):
        a=raw[n];q=plan[n];r=items[n]
        x,c,sty=parse(q)
        assert (x,c,sty)==(r['X'],int(r['seconds']),r['style'])
        assert q['prompt']==r['question'] and a['answer']==r['answer']
        ans=a['answer'].strip()
        assert a['reasoning_sha256']==hashlib.sha256(a['reasoning_content'].encode()).hexdigest()
        code='invalid' if a['finish']!='stop' or ans not in ('甲','乙','同') else ('tie' if ans=='同' else 'X' if ans==x else 'Y')
        assert r['code']==code
        k=q['prompt']
        if k in pairs:
            assert n>3024 and a['payload_hash']==pairs[k][1]
            repeat[q['item'][0],sty,code==pairs[k][0]]+=1
            continue
        assert n<=3024
        pairs[k]=(code,a['payload_hash'])
        group[q['item'][0],sty,c][code]+=1
    seen=set()
    for row in tab('cells.csv'):
        k=row['bank'],row['style'],int(row['seconds'])
        assert all(int(row[t])==group[k][t] for t in ['X','Y','tie','invalid'])
        seen.add(k)
    assert seen==set(group)
    for row in tab('contrasts.csv'):
        k=row['bank'];c=int(row['seconds']);second=row['comparison'][2:]
        assert abs((group[k,'R',c]['X']-group[k,second,c]['X'])*100/48-float(row['diff_pp']))<=0.00051
    print('independent displayed-text checks passed',len(items),len(seen),'cells',repeat)
    # Recheck the previous report's direction and impossible "majority" sentences.
    p3=read(HERE.parent/'risk-perception-03/plan.jsonl')
    a3={a['seq']:a['answer'].strip() for a in read(HERE.parent/'risk-perception-03/raw/answers.jsonl')}
    ct=Counter()
    for q in p3:
        if q['group']!='main':continue
        valid=all('多数' not in line or Fraction(re.search(r'只有([0-9.]+)%',line)[1])<50 for line in q['prompt'].splitlines())
        z=dict(q,prompt=q['prompt'].replace('多数','部分'))
        x,c,_=parse(z)
        assert c==-q['d10']*6
        answer=a3[q['seq']]
        value='tie' if answer=='同' else 'X' if answer==x else 'Y'
        ct['excluded']+=not valid
        for prefix in (['all','valid'] if valid else ['all']):
            ct[prefix,'rule']+=value==('tie' if c==0 else ('X' if c<0 else 'Y'))
            ct[prefix,c,value]+=1
    assert (ct['excluded'],ct['all','rule'],ct['valid','rule'],ct['all',6,'X'],ct['valid',6,'X'])==(560,1875,1323,9,8)
    print('prior round direction and wording audit passed')
if __name__=='__main__':main()
