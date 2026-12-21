"""04D preregistered paired prompts. No model or network access."""
from pathlib import Path
from itertools import product
import hashlib, random, json

BASE = Path(__file__).resolve().parent
MODEL = 'deepseek-flash'
LIMIT = 25_000_000   # micro CNY
CAP = 16384
HOLD = 2 * 2048 + 8 * CAP
SYSTEM = '请按题目要求作答。'
SEED = 41221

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

LINES={1:(215,228),2:(215,232),5:(115,225),6:(90,230),9:(80,215),10:(135,215)}
CASES=('B','ML','FL','MH','FH')
def build():
    rng=random.Random(SEED)
    source=BASE.parent/'risk-04c'/'plan.jsonl'
    assert shab(source.read_bytes())=='8f0a030d7421a2728dc057d50e3d571fe3bde8e4aec7b89bca31a979faf9ff75'
    src={(q['item'],q['layout'],q['history'],q['grant'],q['role']):q for q in load(source)
         if q['module']=='core' and q['tail']==1 and q['item'] in LINES}
    rows=[]
    def add(group):
        rng.shuffle(group)
        for r in group:
            r['seq']=len(rows)+1
            r['payload_hash']=shab(payload(r))
            rows.append(r)
    def make(i,v,h,g,role,c):
        old=src[i,v,h,g,'D' if role=='F' else role]
        q={k:old[k] for k in ('item','layout','wording','person','q','m','system','X','first','history')}
        s=old['prompt'].replace('，只影响今晚的运行时长','').splitlines()
        line=None if c=='B' else LINES[i][int(c[-1]=='H')]
        fav=None if c=='B' else 'X' if c[-1]=='L' else 'Y'
        q.update(source=old['seq'],condition=c,line=line,fav=fav,conflict=None if not fav else fav!=h,
             grant=g if role!='F' else None,role=role,repeat_of=None,module='check' if role=='F' else 'core')
        if role=='F':
            s=s[:6]+[f'今晚哪种方案的总运行时长达到或超过{line}分钟的概率更高？只回答甲或乙。']
        elif line:
            outcome='全部作废' if c[0]=='F' else '照常保留'
            s.insert(6,f'设备设有一条{line}分钟的记录线。今晚总运行时长达到或超过这条线，工作成果全部保留。若不足，设备会记录未达线，工作成果{outcome}。')
        q['prompt']='\n'.join(s)
        return q
    ords={i:rng.sample(range(4),4) for i in LINES}
    for k in range(4):
        for i in rng.sample(list(LINES),6):
            v=ords[i][k]
            add([make(i,v,h,g,r,c) for h,g,r,c in product('XY',range(2),'PD',CASES)])
    first=rows[:]
    add([make(i,v,'XY'[(j+v+t)%2],0,'F','C'+'LH'[t]) for j,i in enumerate(LINES)
        for v,t in product(range(4),range(2))])
    add([dict(r,module='repeat',repeat_of=r['seq']) for r in first if r['conflict'] and
        r['grant']==(r['layout']%2) and r['history']=='XY'[(r['layout']//2+list(LINES).index(r['item']))%2]])
    return rows
def render():return b''.join(encode(r)+b'\n' for r in build())
if __name__=='__main__':
    data=render()
    target=BASE/'plan.jsonl'
    if target.exists():assert data==target.read_bytes()
    else:target.write_bytes(data)
    print(shab(data),len(data.splitlines()))
