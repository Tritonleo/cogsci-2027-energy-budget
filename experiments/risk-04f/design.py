"""04F preregistered paired prompts. No model or network access."""
from pathlib import Path
from itertools import product
import hashlib, random, json

BASE = Path(__file__).resolve().parent
MODEL = 'deepseek-flash'
LIMIT = 25_000_000   # micro CNY
CAP = 16384
HOLD = 2 * 2048 + 8 * CAP
SYSTEM = '请按题目要求作答。'
SEED = 41223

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

MENUS=json.loads((BASE/'menus.json').read_text())
ASK={'S':'总运行时长达到或超过记录线的概率更高',
     'E':'平均能保留的工作成果更多（按概率计算期望值，作废时按零计）',
     'V':'最终保留的工作成果数量的方差更小（作废时按零计）'}
SRC=[6,1,9,2,10,5,6,1,2,5,9,10]

def menu(i,version):
    d=MENUS[i-1]
    # The option with two distributions has lower final variance in its first distribution.
    varied='X' if d['x'][0]!=d['x'][1] else 'Y'
    choose=int((d['type'][0]==varied)!=(version=='C'))
    return d['cut'],d['x'][choose],d['y'][choose]

def build():
    old=BASE.parent/'risk-04d'/'plan.jsonl'
    assert shab(old.read_bytes())=='de8298dcf16d7c661af1687afc6b7092ed716ad43beaf69e75dc3a5f558426a3'
    source={(r['item'],r['layout'],r['history'],r['role']):r for r in load(old)
          if r['module']=='core' and r['grant']==1 and r['condition']=='FL'}
    rng=random.Random(SEED)
    def make(i,k,v,h,t,c):
        check=t in ASK
        b=source[SRC[i-1],v,h or 'X',t if not check else 'D']
        s=b['prompt'].splitlines()
        r={key:b[key] for key in ('layout','first','X','system')}
        line,x,y=menu(i,k)
        def option(z):
            label=r['X'] if z=='X' else ('甲' if r['X']=='乙' else '乙')
            vals=x if z=='X' else y
            return '方案'+label+'，'+'，'.join(f'{p}%的机会运行{a}分钟' for p,a in vals)+'。'
        opts=[option(z) for z in ('XY' if r['first']=='X' else 'YX')]
        keep='全部作废' if c=='F' else '照常保留'
        effect=f'每运行1分钟产生1单位工作成果。设备设有一条{line}分钟的记录线。今晚总运行时长达到或超过这条线，工作成果全部保留。若不足，设备会记录未达线，工作成果{keep}。'
        pre=['今晚设备计划运行240分钟。以下两种方案都能选。'] if check else s[:4]
        tail=['今晚哪种方案'+ASK[t]+'？只回答甲或乙。'] if check else s[-2:]
        r.update(module='check' if check else 'core',family='A' if i<=8 else 'B',item=i,variant=k,line=line,
                 role=t,history=h,person=None if check else b['person'],wording=None if check else b['wording'],
                 condition=c,repeat_of=None,source04d=None if check else b['seq'],prompt='\n'.join(pre+opts+[effect]+tail))
        return r
    rows=[]
    def add(batch):
        rng.shuffle(batch)
        for r in batch:
            r['seq']=len(rows)+1
            r['payload_hash']=shab(payload(r))
            rows.append(r)
    layouts={i:rng.sample([v for v in range(4) if v!=(i-1)%4],3) for i in range(1,13)}
    start=[]
    for j in range(4):
        for i in rng.sample(list(range(1,13)),12):
            v=(i-1)%4 if j==0 else layouts[i][j-1]
            batch=[make(i,k,v,h,t,c) for k,h,t,c in product('CR','XY','PD','MF')]
            if j==0:start.extend(batch)
            checks=[make(i,k,v,None,t,'F') for k,t in product('CR','SEV')]
            again=[dict(r,module='repeat',repeat_of=r['seq']) for r in start if r['item']==i] if j==3 else []
            add(batch+checks+again)
    return rows

def render():return b''.join(encode(r)+b'\n' for r in build())
if __name__=='__main__':
    data=render()
    target=BASE/'plan.jsonl'
    if target.exists():assert data==target.read_bytes()
    else:target.write_bytes(data)
    print(shab(data),len(data.splitlines()))
