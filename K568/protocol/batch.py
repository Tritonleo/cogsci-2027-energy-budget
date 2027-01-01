from pathlib import Path
import hashlib, csv, json, re
from collections import Counter
P=Path(__file__).resolve().parent
ROOT=P.parent
I=P/'input'
def check(test,msg='mismatch'):
    if not test:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def jrows(f):return [json.loads(line) for line in f.read_bytes().splitlines()]
def rows(f):
    with f.open(encoding='utf-8-sig')as fd:return list(csv.DictReader(fd))
def verify():
    for line in (P/'freeze.sha256').read_text().splitlines():
        h,k=line.split('  ',1);check(sha((P/k).read_bytes())==h,k)
    return batch()
def batch():
    check(sha((I/'braid_568.csv').read_bytes())=='2a5ada618a031c454540d362f0f1e956564c1ec6e74914d4b72097ba33826ccc')
    plan=rows(I/'braid_568.csv')
    check(len(plan)==568 and plan[:168]==rows(I/'T1_24_three.csv'))
    qq=jrows(I/'test1.jsonl')+jrows(I/'braid_prompts.jsonl')
    qs={q['id']:q for q in qq}
    check(len(qs)==len(qq)==len({sha(enc(q['messages']))for q in qq})==304)
    check(Counter(q['kind'] for q in qq)=={'prediction':200,'baseline':64,'fact':40})
    check(Counter(q['group'][0] for q in qq)=={'G':96,'K':208})
    seen=set();out=[]
    for i,row in enumerate(plan,1):
        q=qs[row['id']];rep=int(row['rep'])
        check(row['kind']==q['kind'] and int(row['index'])==i)
        check(q['group'][0]==('G' if i<=168 else 'K'))
        check(rep==(0 if q['kind']=='fact'else (1 if i<=84 or 169<=i<=376 else 2)))
        check((q['id'],rep) not in seen);seen.add((q['id'],rep))
        m=q['messages'];check(len(m)==2 and [x['role']for x in m]==['system','user'])
        check(sha(enc(m))==row['sha256_messages']==q['sha256_messages'])
        if q['kind']=='fact':check(q['key']in('甲','乙'))
        else:
            t=re.findall('([甲乙])可得([0-9、]+)份',m[1]['content'])
            check(len(t)==2)
            vals=[sum(map(int,v.split('、')))for k,v in t]
            check(vals[0]!=vals[1]);j=int(vals[1]>vals[0])
            q['Xlabel']=t[j][0];check(q['Xlabel']=='甲乙甲乙'['ABCD'.index(q['form'])] and j==int(q['form']in 'CD'))
        body=enc(dict(model='deepseek-flash',messages=m,reasoning_effort='low',stream=True,stream_options={'include_usage':True},thinking={'type':'enabled'},top_p=1,max_tokens=65536))
        check(len(body)<4096)
        out.append((dict(index=i,id=q['id'],rep=rep,body_sha=sha(body)),body,q))
    check(len({j['body_sha']for j,b,q in out})==304)
    return out
if __name__=='__main__':
    b=batch();print('Checked',len(b), 'max bytes',max(len(x) for _,x,_ in b))
