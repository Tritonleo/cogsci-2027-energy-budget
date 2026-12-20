"""Read and authenticate the archived observations; no model access."""
import csv,json,re,hashlib,random
from collections import Counter,defaultdict
from pathlib import Path
BASE=Path(__file__).resolve().parent
RUN=BASE.parent/'risk-perception-03r'
PRIOR=BASE.parents[1]/'reports/risk-perception-03r'
OUT=PRIOR.parent/'risk-traces-03r'
def table(file):
    with file.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(name,rows):
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def read(file):
    return {r['seq']:r for r in map(json.loads,file.read_text().splitlines())}
def get():
    raw=read(RUN/'raw/answers.jsonl')
    qs=read(RUN/'plan.jsonl')
    data={};reg=defaultdict(list)
    for r in table(PRIOR/'items.csv'):
        n=int(r['seq']);q=qs[n];a=raw[n]
        t=a['reasoning_content']
        assert t.strip() and a['reasoning_sha256']==hashlib.sha256(t.encode()).hexdigest()
        assert q['payload_hash']==a['payload_hash']==r['payload_hash']
        assert q['prompt']==r['question'] and q['X']==r['X'] and a['answer']==r['answer'] and a['finish']=='stop'
        assert r['code']==('tie' if a['answer'].strip()=='同' else ('X' if a['answer'].strip()==r['X'] else 'Y'))
        data[n]=dict(r,t=t,n=n,repeat=r['group'].endswith('repeat'),x=int(r['code']=='X'))
        reg[q['payload_hash']].append(n)
    assert len(data)==len(qs)==len(raw)==3168
    pairs=[sorted(v) for v in reg.values() if len(v)==2]
    assert len(reg)==3024 and len(pairs)==144
    for n,m in pairs:
        assert not data[n]['repeat'] and data[m]['repeat'] and qs[n]['prompt']==qs[m]['prompt']
    return data,pairs
def switched(data,pairs):
    cases=[(n,m) for n,m in pairs if data[n]['style']=='R' and data[n]['code']!=data[m]['code']]
    assert len(cases)==19
    return cases
def studyids(data,pairs):
    ids=sorted(n for pair in switched(data,pairs) for n in pair)
    random.Random(20261220).shuffle(ids)
    return {j+1:n for j,n in enumerate(ids)}
def masked(t):
    return re.sub('[甲乙同]','□',re.sub(r'\s+','',t))[-160:]
if __name__=='__main__':
    data,p=get()
    for j,n in studyids(data,p).items():print(j,masked(data[n]['t']))
