"""Pre-data generator. Money and labels never enter the stimulus as metadata."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from collections import Counter
import hashlib,json,random
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
SEED=2026121702
MODEL='deepseek-flash'
CAP=12288
LIMIT=5_000_000
HOLD=2*2048+8*CAP
SYSTEM="请按题目要求作答。"
# Mean, loss on the more common event, loss on the rare event. Minutes.
BANK=[(10,20,100),(8,16,50),(12,20,50),(15,25,100),(20,40,100),(6,10,25),
      (9,15,50),(12,30,100),(16,20,50),(18,30,100),(5,10,100),(14,20,100)]
CERT=[1,2,3,4,5,6,7,11]
DELTA=[-20,-10,-1,0,1,10,20] # tenths of a minute paid for certainty
STEM='今晚设备只运行一次，计划运行240分钟。两个方案只影响今晚少运行的时间。'
QUEST={
'risk':'你认为哪个方案的风险更大？如果风险相同，回答同。只写甲、乙或同。',
'choice':'你更愿意选哪个方案？如果没有偏好，回答同。只写甲、乙或同。',
'prob':'分别算出两个方案发生运行时间损失的概率。严格按“甲=数值，乙=数值”作答，甲固定在前，乙固定在后。填百分数的数值，不写百分号或其他内容。',
'mean':'分别算出两个方案损失时间的数学期望（分钟）。严格按“甲=数值，乙=数值”作答，甲固定在前，乙固定在后。不写单位或其他内容。',
}
ALT={'risk':'在你看来，哪一种安排风险更高？只回答甲、乙或同。同表示两者风险相等。',
     'choice':'这次你会采用哪一种安排？只回答甲、乙或同。同表示两者对你没有差别。'}
def encode(d):return json.dumps(d,ensure_ascii=False,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return list(map(json.loads,p.read_text().splitlines()))
def payload(r):
    return encode(dict(model=MODEL,thinking={'type':'enabled'},reasoning_effort='low',
          top_p=1,max_tokens=CAP,stream=True,stream_options={'include_usage':True},
          messages=[dict(role='system',content=r['system']),dict(role='user',content=r['prompt'])]))
def fmt(t):
    return str(t//10) if t%10==0 else f"{t//10}.{t%10}"
def game(m,k):
    p=F(m*100,k)
    assert p.denominator==1 and 0<p<100
    return [(int(p),k*10)]
def phrase(ds,style):
    p,t=ds[0]
    if style=='reserve':
        return f'有{p}%的机会补充{fmt(600-t)}单位，另有{100-p}%的机会补充60单位。'
    if style=='rewrite':
        return f'{100-p}%的情况下可以完整运行，另有{p}%的情况会少运行{fmt(t)}分钟。'
    if p==100:return f'一定少运行{fmt(t)}分钟。'
    return '，'.join(f'有{prob}%的机会少运行{fmt(time)}分钟' for prob,time in ds)+'，其余情况不损失运行时间。'
def make(name,group,v,task,d,a,b,style='plain',reserve=None):
    xy='甲乙' if v<2 else '乙甲'
    order=[0,1] if v%2==0 else [1,0]
    stem=STEM
    if style=='rewrite':stem='设备今晚原定工作240分钟。只做这一次决定，除了今晚的运行时长以外，两种安排没有差别。'
    if style=='reserve':stem=f'今晚设备只运行一次，计划运行240分钟。现有{reserve}单位能量，需求为{reserve+60}单位。只能补充一次，每缺1单位就少运行1分钟，够用时不损失时间。'
    question=ALT[task] if style=='rewrite' else QUEST[task]
    prompt='\n'.join([stem]+['方案'+xy[k]+'，'+phrase([a,b][k],style) for k in order]+[question])
    return dict(item=name,group=group,version=v,task=task,d10=d,X=xy[0],first='XY'[order[0]],
             x=a,y=b,system=SYSTEM,prompt=prompt)
def build():
    rng=random.Random(SEED)
    blocks=[[] for _ in range(4)]
    def put(q,k):blocks[k].append(q)
    def add(name,group,task,d,a,b,s='plain',reserve=None):
        vs=list(range(4));rng.shuffle(vs)
        for k,v in enumerate(vs):put(make(name,group,v,task,d,a,b,s,reserve),k)
    rep=[]
    for i,(m,f,h) in enumerate(BANK,1):
        name=f'L{i:02}'
        a=game(m,f)
        b=game(m,h)
        for task in ('choice','risk'):
            for d in range(-2,3):
                add(name,'main',task,10*d,a,game(m+d,h))
            add(name,'rewrite',task,0,a,b,'rewrite')
            # Two exact repeats per item/task, each sampled from the four balanced versions.
            for v in ((i-1)%4,(i+1)%4):
                rep.append(make(name,'repeat',v,task,0,a,b))
        for k,task in enumerate(['prob','mean']):
            for j in range(2):
                v=(i-1+k)%2*2+j
                d=0 if j==0 else (1 if (i-1)%4<2 else -1)
                put(make(name,'numeric',v,task,d*10,a,game(m+d,h)),(i-1+2*j+k)%4)
        if i in CERT:
            for dt in DELTA:add(name,'certain','choice',dt,[(100,m*10+dt)],b)
        if i in [2,3,6,7]:
            for reserve,task in product([20,140],['choice','risk']):
                add(name,'reserve'+str(reserve),task,0,a,b,'reserve',reserve)
    for i,scale in enumerate([1,2,3,4],1):
        a=[(25,20*scale),(25,380*scale)]
        b=[(45,160*scale),(5,560*scale)]
        for task in ('risk','choice'):add(f'T{i:02}','tail',task,0,a,b)
    old=[r for r in load(BASE.parent/'risk-perception-01/plan.jsonl') if r['task']=='prob']
    for j,r in enumerate(old):
        prefix=r['prompt'].rsplit('\n',1)[0]
        put(dict(item=r['item'],group='legacy',version=r['version'],task='prob',d10=None,
            X=r['A'],first='X' if r['first']=='A' else 'Y',x=None,y=None,old_seq=r['seq'],
            system=SYSTEM,prompt=prefix+'\n请算出甲、乙各自总能量不足的概率。严格按“甲=数值，乙=数值”作答，甲固定在前，乙固定在后。填百分数的数值，不写百分号或其他内容。'),j%4)
    out=[]
    for n,b in enumerate(blocks+[rep],1):
        rng.shuffle(b)
        for q in b:out.append(dict(seq=len(out)+1,block=n,**q,payload_hash=sha(payload(q))))
    return out
def render():return b''.join(encode(q)+b'\n' for q in build())
if __name__=='__main__':
    q=build()
    print(len(q),Counter(x['group'] for x in q),Counter(Counter(x['payload_hash'] for x in q).values()),max(len(payload(x)) for x in q))
    print(sha(render()))
    (BASE/'plan.jsonl').write_bytes(render())
