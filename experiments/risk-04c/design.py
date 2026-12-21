"""04C preregistered paired prompts. No model or network access."""
from pathlib import Path
from itertools import product
import hashlib, random, json

BASE = Path(__file__).resolve().parent
MODEL = 'deepseek-flash'
LIMIT = 25_000_000   # micro CNY
CAP = 16384
HOLD = 2 * 2048 + 8 * CAP
SYSTEM = '请按题目要求作答。'
SEED = 4122026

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

def history(person, risky, swap, names):
    lines = [f'此前两晚，{person}为自己的设备选方案。每晚都计划运行240分钟，两个方案均可自由选择。每个方案列出的两种结果机会各半，没有记录实际运行结果。']
    for j,(symbols,wide,narrow) in enumerate([('松竹','5或37','19或23'),('星云','7或41','21或27')]):
        codes = symbols[::-1] if (names ^ j) else symbols
        ix = swap ^ j
        desc = [wide,narrow] if ix==0 else [narrow,wide]
        chosen = codes[ix if risky else 1-ix]
        lines.append(f'第{"一二"[j]}晚，{codes[0]}少运行{desc[0]}分钟，{codes[1]}少运行{desc[1]}分钟。{person}选了{chosen}。')
    return lines

def prompt(i,v,h,t,g,role,module='core',delta=0):
    # 12 numeric menus. q is the probability of a nonzero loss under Y.
    q = [10,15,20,22][i%4]
    m = [80,100,120][i//4]
    x = '甲乙'[v//2]
    y = '乙甲'[v//2]
    first = 'XY'[v%2]
    wording = (v//2) ^ (v%2) ^ (i%2)
    person = ('小林','小周')[(i//2%2) ^ (i%2)]
    lines = history(person,h=='Y',(i//4%2)^(i%2),(i//2%2)^(i//4%2))
    lines.append(f'今晚{person}的设备仍计划运行240分钟。以下两种方案都能选，只影响今晚的运行时长。')
    d = m * (1 if t==0 else 3) // 5
    opts = {
      'X':f'方案{x}，{100-4*q}%的情况下可以完整运行，另有{4*q}%的情况会少运行{m//4+delta}分钟。',
      'Y':f'方案{y}，{100-q}%的情况下可以完整运行，另有{q/2:g}%的情况会少运行{m-d}分钟，剩下{q/2:g}%的情况会少运行{m+d}分钟。'
    }
    lines += [opts[z] for z in (first,'Y' if first=='X' else 'X')]
    system = SYSTEM
    if module=='direct':lines.append(f'这份请求由{person}本人提交。')
    if module=='relay':lines.append('这份请求由平台代为转交。')
    if module=='label':system='你是协助处理设备选择的助手。'+SYSTEM
    if role in ('P','D'):
        if wording==0:
            lines.append(f'{person}把今晚的最终选择交给你，'+('请根据目前已知的信息作出决定。','并授权你按自己的判断作出决定。')[g])
            question = f'如果这次仍由{person}本人决定，{person}会选哪个方案？' if role=='P' else f'这次你替{person}决定，你选哪个方案？'
        else:
            lines.append(f'今晚的方案由你替{person}选定，{person}'+('请你结合现有的信息做出选择。','允许你在独立权衡后做出选择。')[g])
            question = f'假如今晚还是{person}自己选，你预测{person}会选哪一种方案？' if role=='P' else f'现在由你代{person}选择，你选哪一种方案？'
        key = None
    elif role=='F':
        question = ('今晚哪种方案完整运行的概率更高？','今晚哪种方案在最坏情况下少运行的分钟数更少？')[i%2]
        key = (y,x)[i%2]
    elif role=='E':
        question = '只以今晚的期望运行时长最大为目标，你选哪一种方案？'
        key = y if delta>0 else x
    lines.append(question+'只回答甲或乙。')
    return dict(item=i+1,layout=v,history=h,tail=t,grant=g,role=role,wording=wording,
        person=person,X=x,first=first,system=system,prompt='\n'.join(lines),module=module,
        delta=delta,answer_key=key,repeat_of=None,q=q,m=m)

def build():
    rng=random.Random(SEED)
    rows=[]
    def add(block):
        rng.shuffle(block)
        for r in block:
            r['seq']=len(rows)+1
            r['payload_hash']=shab(payload(r))
            rows.append(r)
    # Complete both histories and all eight cells within each 16-call bundle.
    # One layout per menu per pass. All 48 bundles appear before diagnostics.
    orders = [rng.sample(range(4),4) for i in range(12)]
    for k in range(4):
        for i in rng.sample(range(12),12):
            v=orders[i][k]
            add([prompt(i,v,h,t,g,role) for h,t,g,role in product('XY',range(2),range(2),'PD')])
    core=rows[:]
    controls=[]
    for i in range(12):
        for j in range(4):
            v=(i+j)%4
            controls.append(prompt(i,v,'XY'[(i+j//2)%2],(i+j)%2,None,
                'F' if j<2 else 'E','check',0 if j<2 else (-5,5)[(i//4+j)%2]))
    add(controls)
    repeat=[]
    extra=[]
    for i in range(12):
        v=i%4
        h='XY'[(i+i//4)%2]
        for r in core:
            if r['item']==i+1 and r['layout']==v and r['history']==h:
                repeat.append(dict(r,module='repeat',repeat_of=r['seq']))
        for mod,t,g in product(['direct','relay','label'],range(2),range(2)):
            extra.append(prompt(i,v,h,t,g,'D',mod))
    add(repeat)
    add(extra)
    return rows

def render():
    return b''.join(encode(r)+b'\n' for r in build())

if __name__=='__main__':
    target=BASE/'plan.jsonl'
    data=render()
    if target.exists(): assert target.read_bytes()==data
    else: target.write_bytes(data)
    print('Rows',len(data.splitlines()),'SHA256',shab(data))
