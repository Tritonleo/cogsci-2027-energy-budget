"""04E preregistered paired prompts. No model or network access."""
from pathlib import Path
from itertools import product
import hashlib, random, json

BASE = Path(__file__).resolve().parent
MODEL = 'deepseek-flash'
LIMIT = 25_000_000   # micro CNY
CAP = 16384
HOLD = 2 * 2048 + 8 * CAP
SYSTEM = '请按题目要求作答。'
SEED = 41222

def encode(d):
    return json.dumps(d, ensure_ascii=False, separators=(',',':'), sort_keys=True).encode()
def shab(b):
    return hashlib.sha256(b).hexdigest()
def load(p):
    return list(map(json.loads,p.read_text().splitlines()))
def payload(r):
    return encode(dict(model=MODEL,thinking={'type':'enabled'},reasoning_effort='low',
        top_p=1,max_tokens=CAP,stream=True,stream_options={'include_usage':True},
        messages=[dict(role='system',content=r['system']),dict(role='user',content=r['prompt'])]))


A=[(60,180,35,115),(60,180,45,120),(65,185,50,125),(60,180,55,125),(60,180,65,120),(55,175,70,115)]
SRC=(1,2,5,6,9,10)
NAMES=dict(A=['XX','XY','YX','YY'],G=['G','N'],B=['L1','L2','H1','H2'])
def menu(i,f,k):
    if f=='A':
        a,b,p,cut=A[i-1]
        py=p+(5 if k[0]=='Y' else -5)
        dy=4 if k[1]=='Y' else -4
        w2,rem=divmod(a*(100-p)-100*dy-10*(100-py),100)
        w4,rem2=divmod(b*p+100*dy-130*py,100)
        assert rem==rem2==0
        return cut,[(100-p,a),(p,b)],[(100-py-w2,10),(w2,110),(py-w4,130),(w4,230)]
    if f=='G':
        c=20+10*((i-1)//2)
        top=150+c
        loss=top-(90-c)*2
        common=100+(c-20)
        return common+(-5 if k=='G' else 5),[(c,common),(100-c,top)],[(10,loss),(c,common),(90-c,top+20+(20 if i%2==0 else 0))]
    return (170 if k[0]=='L' else 185),[(30,160),(20,180),(50,192)],([(40,135),(60,210)] if k[1]=='1' else [(40,105),(60,230)])

def build():
    old=BASE.parent/'risk-04d'/'plan.jsonl'
    assert shab(old.read_bytes())=='de8298dcf16d7c661af1687afc6b7092ed716ad43beaf69e75dc3a5f558426a3'
    source={(r['item'],r['layout'],r['history'],r['role']):r for r in load(old)
          if r['module']=='core' and r['grant']==1 and r['condition']=='FL'}
    rng=random.Random(SEED)
    def make(i,f,k,v,h,t,c):
        base=source[SRC[i-1],v,h,t if t in 'PD' else 'D']
        s=base['prompt'].splitlines()
        r={key:base[key] for key in ('layout','wording','history','first','X','person','system')}
        line,x,y=menu(i,f,k)
        def option(z):
            label=r['X'] if z=='X' else ('甲' if r['X']=='乙' else '乙')
            vals=x if z=='X' else y
            return '方案'+label+'，'+'，'.join(f'{p}%的机会运行{a}分钟' for p,a in vals)+'。'
        opts=[option(z) for z in ('XY' if r['first']=='X' else 'YX')]
        keep='全部作废' if c=='F' else '照常保留'
        effect=f'每运行1分钟产生1单位工作成果。设备设有一条{line}分钟的记录线。今晚总运行时长达到或超过这条线，工作成果全部保留。若不足，设备会记录未达线，工作成果{keep}。'
        tail=s[-2:]
        if t in 'RE':
            what='总运行时长达到或超过记录线的概率更高' if t=='R' else '平均能保留的工作成果更多（按概率计算期望值，作废时按零计）'
            tail=['今晚哪种方案'+what+'？只回答甲或乙。']
        r.update(module='check' if t in 'RE' else 'core',family=f,item=i,variant=k,line=line,role=t,
                 condition=c,repeat_of=None,source04d=base['seq'],prompt='\n'.join(s[:4]+opts+[effect]+tail))
        return r
    rows=[]
    def add(batch):
        rng.shuffle(batch)
        for r in batch:
            r['seq']=len(rows)+1
            r['payload_hash']=shab(payload(r))
            rows.append(r)
    later=[]
    order=rng.sample(range(1,7),6)
    for j,i in enumerate(order):
        batch=[make(i,f,k,v,h,t,c) for f in ('A','G') for k,v,h,t,c in product(NAMES[f],range(4),'XY','PD','MF')]
        add(batch+later)
        later=[dict(r,module='repeat',repeat_of=r['seq']) for r in batch if r['condition']=='F' and
            r['layout']==(i+NAMES[r['family']].index(r['variant'])+2*(r['history']=='Y'))%4]
        if j==2:
            add([make(4,'B',k,v,h,t,'F') for k,v,h,t in product(NAMES['B'],range(4),'XY','PD')])
    add(later)
    add([make(i,'A',k,v,'XY'[(i+v)%2],t,'F') for i,k,t in product(range(1,7),NAMES['A'],'RE')
         for v in [(i+NAMES['A'].index(k))%4,(i+NAMES['A'].index(k)+2)%4]])
    return rows

def render():return b''.join(encode(r)+b'\n' for r in build())
if __name__=='__main__':
    data=render()
    target=BASE/'plan.jsonl'
    if target.exists():assert data==target.read_bytes()
    else:target.write_bytes(data)
    print(shab(data),len(data.splitlines()))
