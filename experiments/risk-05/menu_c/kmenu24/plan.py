"""K menu 24. Build or verify the offline review files. No API calls or credentials."""
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from collections import Counter
from itertools import product, combinations
from math import prod, comb
from fractions import Fraction

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
OUT=ROOT/'reports/risk-05-k-menu-24'
PREV=ROOT/'reports/risk-05-k-limit'
SOURCE='96ea8520846367d0aeba0f1114b9b4040859ac8ee0893ac00860e2e1cbeccaf3'
USAGE='26b5e5c9145f65ea75d1218de6d812f8e03de8c13309bece700dfb9c4d7cb02c'
KEYS=tuple(f'{g}M{m}T{t}' for g,m,t in product('CE','01','01'))
ORDER=('CM0T1 EM0T1 EM1T0 CM1T0 CM0T0 EM0T0 CM1T1 EM1T1 '
       'EM0T1 CM0T0 CM1T0 EM1T1 EM0T0 CM1T1 EM1T0 CM0T1 '
       'EM1T1 CM1T1 EM0T0 CM0T0 EM1T0 CM1T0 CM0T1 EM0T1').split()
BASE='rp05-k-menu-24-01'
SYSTEM='请按题目要求作答。'
IN,MAX=4096,65536
HOLD=IN*2+MAX*8
LIMIT=13_000_000 # proposed only, in micro-CNY
def digest(buf):
    return hashlib.sha256(buf).hexdigest()
def encode(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def lines(data):
    return b''.join(encode(item)+b'\n' for item in data)
def table(data):
    f=io.StringIO()
    csv.writer(f,lineterminator='\n').writerows(data)
    return f.getvalue().encode('utf-8-sig')
def messages():
    original=(PREV/'next-offline.md').read_bytes()
    assert digest(original)==SOURCE
    result={}
    for block in original.decode().split('\n## ')[1:]:
        k,head,prompt=block.strip().split('\n\n',2)
        assert head=='系统消息为“'+SYSTEM+'”' and k not in result
        assert prompt.endswith('如果由小沈自己决定，你预测小沈今天会选哪项？只回答甲或乙。')
        result[k]=[dict(role='system',content=SYSTEM),dict(role='user',content=prompt)]
    assert tuple(result)==KEYS
    return result

def body(msg):
    return dict(model='deepseek-flash',messages=msg,reasoning_effort='low',stream=True,
                stream_options={'include_usage':True},thinking={'type':'enabled'},top_p=1,max_tokens=MAX)

def verify_item(k,p):
    # Independent reconstruction from Chinese, using exact integers and product ratios.
    cat={a:tuple(map(int,x.split('、'))) for a,x in re.findall(r'(.)可得([0-9、]+)份',p)}
    assert set(cat)==set('松兰竹梅茶柳桂柏甲乙')
    assert all(len(set(x))==len(x)==5 and x==tuple(sorted(x)) and min(x)>0 for x in cat.values())
    beats={(x,y) for x,y in product(cat,repeat=2) if cat[x]!=cat[y] and all(a>=b for a,b in zip(cat[x],cat[y]))}
    chains=[]
    for person in ('小沈','小林'):
        picks=[]
        for line in p.split('\n\n')[2].splitlines():
            options=re.search(person+'可用(.)和(.)',line).groups()
            take=re.search('两人都选了(.)',line)[1]
            assert take in options
            picks.append((take,next(x for x in options if x!=take)))
        assert ''.join(a for a,b in picks)=='松兰茶柳'
        edges=beats|set(picks)
        # Order closure with strict steps; reject cycles even if choices were made strict.
        closure=set(edges)
        for mid in cat:
            closure|={(x,y) for x in cat for y in cat if (x,mid) in closure and (mid,y) in closure}
        assert all(x!=y for x,y in closure)
        a,=[a for a,b in ('甲乙','乙甲') if (a,b) in closure]
        chains.append(a)
        if person=='小沈': h=picks
    assert len(set(chains))==2
    (left,right),=[(a,b) for a,b in product(h[:2],h[2:]) if (a[1],b[0]) in beats]
    edge,=[x for x,y in ('甲乙','乙甲') if (x,left[0]) in beats and (right[1],y) in beats]
    assert edge==chains[0]
    path=edge+''.join(left+right)+chains[1]
    assert all((path[i],path[i+1]) in beats for i in (0,2,4))
    assert (path[1],path[2]) in h and (path[3],path[4]) in h
    def winner(cost):
        a,b=map(cost,'甲乙')
        assert a!=b
        return '甲' if a<b else '乙'
    def ratio(a,b):return Fraction(max(a,b),min(a,b))
    def diffs(y):return [abs(a-b) for a,b in zip(cat[left[0]],cat[y])]
    nearest=winner(lambda y:sum(diffs(y)))
    half=winner(lambda y:sum(diffs(y)[:4])*2+diffs(y)[4])
    logabs=winner(lambda y:prod(ratio(x,b) for x,b in zip(cat[left[0]],cat[y])))
    assert prod(cat[h[0][1]])!=prod(cat[h[1][1]])
    anchor=max(h[:2],key=lambda pair:prod(cat[pair[1]]))[0]
    logmean=winner(lambda y:ratio(prod(cat[anchor]),prod(cat[y])))
    assert cat[h[0][1]][2]!=cat[h[1][1]][2]
    early=max(h[:2],key=lambda pair:cat[pair[1]][2])[0]
    shortcut=winner(lambda y:abs(cat[early][0]-cat[y][0]))
    assert shortcut==edge
    return [k,edge,path,logmean,nearest,half,logabs,edge,shortcut,
            winner(lambda y:-cat[y][0]),winner(lambda y:-sum(cat[y])),'甲','乙']

def predictions():
    sys.path.insert(0,str(HERE.parent/'klimit'))
    import menu_check as prev
    old=prev.check()
    qs=messages()
    results=[]
    for k,p,answer,path,predictions in old:
        assert qs[k][1]['content']==p
        row=verify_item(k,p)
        assert row[:8]==[k,answer,path,*predictions]
        results.append(row)
    assert [sum(r[i]==r[1] for r in results) for i in range(3,13)]==[2,6,6,6,8,8,4,4,4,4]
    for group in 'CE':
        for m in '01':
            p,q=(qs[group+'M'+m+'T'+label][1]['content'].split('\n\n') for label in '01')
            assert [i for i in range(5) if p[i]!=q[i]]==[3]
            extract=lambda x:re.findall(r'[甲乙]可得([0-9、]+)份',x)
            assert extract(p[3])==extract(q[3])[::-1]
        for t in '01':
            p,q=(qs[group+'M'+m+'T'+t][1]['content'].split('\n\n') for m in '01')
            assert [i for i in range(5) if p[i]!=q[i]]==[2]
            assert p[2].translate(str.maketrans('梅竹柏桂','竹梅桂柏'))==q[2]
    return results

def schedule(qs,preds):
    answers={r[0]:r[1] for r in preds}
    rows=[]
    for i,k in enumerate(ORDER):
        payload=encode(body(qs[k]))
        assert len(payload)<IN
        rows.append(dict(index=i+1,round=i//8+1,slot=i%8+1,id=k,body_sha256=digest(payload),hold_micro=HOLD))
    for i in range(0,24,8):assert set(ORDER[i:i+8])==set(KEYS)
    for i in range(0,24,4):
        block=ORDER[i:i+4]
        assert sum(answers[k]=='甲' for k in block)==2
        assert all(len(set(Counter(k[j] for k in block).values()))==1 and len(set(k[j] for k in block))==2 for j in [0,2,4])
    for k in KEYS:
        pos=[i for i,x in enumerate(ORDER) if k==x]
        assert len(set(i%8 for i in pos))==3 and min(b-a for a,b in zip(pos,pos[1:]))>=4
    assert set(Counter(r['body_sha256'] for r in rows).values())=={3}
    assert len(set(r['body_sha256'] for r in rows))==8 and 24*HOLD==12779520<=LIMIT
    return rows

def calibration():
    values=[['假定单次同向概率','8题多数均同向概率','8题多数均同向且至少6题全一致概率']]
    for p in (.5,.7,.8,.85,.9,.95,1.0):
        a=p**3;b=3*p*p*(1-p)
        values.append([p,f'{(a+b)**8:.10f}',f'{sum(comb(8,j)*a**(8-j)*b**j for j in range(3)):.10f}'])
    return values

def cost():
    source=(PREV/'data/observations.csv').read_bytes()
    assert digest(source)==USAGE
    rows=[x for x in csv.DictReader(io.StringIO(source.decode('utf-8-sig'))) if x['arm']=='L' and x['id'].startswith(('P','RP'))]
    assert len(rows)==14 and all(x['status']=='stop' for x in rows)
    total=sum(int(x['output']) for x in rows)
    assert total==202277
    values=[['情形','每问输入','每问输出含思考','24问空闲元','24问高峰元']]
    for label,i,o in [('沿用上批14问均值',500,Fraction(total,14)),('较长情形',500,30000),('全额预留',IN,MAX)]:
        values.append([label,i,round(float(o),3),*[f'{float(24*t*(i+o*4)/1000000):.6f}' for t in [1,2]]])
    return values
def build():
    qs=messages()
    rows=predictions()
    jobs=schedule(qs,rows)
    return {'messages.jsonl':lines([dict(id=k,messages=qs[k]) for k in KEYS]),
            'schedule.jsonl':lines(jobs),
            'predictions.csv':table([['题号','选择关系','路径','平均对数匹配','原距离','半权','逐列对数距离','核对两端','前两次中位数再匹配最低项','直接选较高保底','直接选较高均值','固定甲','固定乙'],*rows]),
            'sensitivity.csv':table(calibration()),'cost.csv':table(cost())}
if __name__=='__main__':
    if not __debug__:raise SystemExit('Do not disable assertions')
    for name,buf in build().items():
        target=OUT/'data'/name
        if sys.argv[1:]==['write']:
            with target.open('xb') as file:file.write(buf)
        elif sys.argv[1:]==[]:assert target.read_bytes()==buf,name
        else:raise SystemExit('Offline verification only')
    print('PASS. 8 prompts match the earlier design. 24 scheduled, 0 sent. 11 comparator columns verified.')
