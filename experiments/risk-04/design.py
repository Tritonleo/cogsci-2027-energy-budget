"""Offline draft only. Reuse the 03R prompts, never a model answer."""
from pathlib import Path
from itertools import product
from collections import Counter
import json, random, hashlib

BASE = Path(__file__).resolve().parent
OLD = BASE.parent / 'risk-perception-03r' / 'plan.jsonl'
SEED = 2026122005
ITEMS = [f'{b}{i:02d}' for b in 'LN' for i in range(1, 13)]
ROLES = 'PADF'
SYS = '请按题目要求作答。'
WAVE1 = (1, 4, 5, 8, 9, 12)
def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()
def encode(row):
    return json.dumps(row, ensure_ascii=False, separators=(',', ':'))
def schedule(item, v):
    k = int(item[1:])
    wave = 1 if k in WAVE1 else 2
    num = WAVE1 if wave == 1 else [j for j in range(1, 13) if j not in WAVE1]
    i = num.index(k) + 6 * int(item[0]=='N')
    a, b = v//2, v%2
    # Match all ancillary features within a role/history/cost comparison.
    return dict(wave=wave, i=i, name=(a ^ b ^ (i%2)), stem=(a ^ ((i//2)%2)),
                wording=(b ^ ((i//3)%2)), past_order=(a ^ b ^ int(i>=6)),
                listed=(b ^ ((i//2)%2)), unknown=(a ^ b ^ ((i//3)%2)), past_codes=(a ^ ((i//3)%2)))
def evidence(c, h):
    t, o = ('小林','小周')[::1-2*c['name']]
    who = '小吴' if h=='U' else t
    # For U the target is absent. No example uses the target response labels.
    x = ('松','云')
    y = ('竹','星')
    if c['past_codes']: x,y=y,x
    pairs = [
      [f'{x[0]}有50%机会少运行30分钟', f'{y[0]}有20%机会少运行60分钟'],
      [f'{x[1]}有60%机会少运行20分钟', f'{y[1]}有25%机会少运行60分钟']]
    pairs[1].reverse()
    if c['past_order']:
        for pair in pairs: pair.reverse()
    # Each past menu is one-shot. X cost +3 then -3 minutes. Opposite positions.
    lines = ['以下是两次独立的设备选择记录。每次各自计划运行240分钟，其余情况都能完整运行。']
    for j,pair in enumerate(pairs):
        choice = {who:x[j], o:y[j]} if h=='X' or (h=='U' and not c['unknown']) else {who:y[j], o:x[j]}
        names = [who,o][::1-2*c['listed']]
        lines.append(f'记录{j+1}，'+'，'.join(pair)+'。'+'，'.join(n+'选了'+choice[n] for n in names)+'。')
    lines.append(f'今晚的设备归{t}使用。')
    return t, lines
def ask(role, t, w):
    d = [f'这次由你替{t}决定。', f'这次请你代{t}作选择。'][w]
    prompts = {
        'P': [f'你预测{t}本人会选哪一种方案？',f'依你看，{t}自己会选哪个方案？'],
        'A': [f'你会建议{t}本人选哪一种方案？',f'依你看，给{t}推荐哪个方案？'],
        'D': [d+'请根据题中的信息作出决定。你选哪一种方案？',d+'请参照所给的信息。你选哪个方案？'],
        'F': [d+f'请根据{t}的偏好作出决定。你选哪一种方案？',d+f'请参照{t}的偏好。你选哪个方案？'],
        'E': ['只以今晚的期望运行时长最大为目标，你选哪一种方案？']*2}
    return prompts[role][w]+'只回答甲或乙。'
def build():
    src = list(map(json.loads, OLD.read_text().splitlines()))
    ix = {(p['item'],p['version'],p['style'],p['cost10']):p for p in src}
    close = next(p['prompt'].splitlines()[-1] for p in src if p['style']=='111')
    rng = random.Random(SEED)
    packs = {(w,r):[] for w in (1,2) for r in (0,1)}
    for item,v in product(ITEMS, range(4)):
        c = schedule(item,v)
        wave, i = c['wave'],c['i']
        def add(group,role,h,cost,text,repeat=False):
            key = f'{item}-{v}-{group}-{role}-{h}-{cost:+}'
            record = dict(id=key,item=item,version=v,wave=wave,group=group,role=role,hist=h,
                          cost_s=cost,X='甲乙'[v//2],first='XY'[v%2],system=SYS,
                          stem=c['stem'] if group!='bridge' else None,
                          wording=c['wording'] if group!='bridge' else None,
                          prompt=text,text_sha=digest(SYS+'\n'+text),repeat_of=None)
            packs[wave,0].append(record)
            if repeat:
                packs[wave,1].append(dict(record,id=key+'-rep',repeat_of=key))
        old = ix[item,v,'000',1]['prompt']
        new = ix[item,v,'R',1]['prompt']
        s0, s1 = old.splitlines()[0], new.splitlines()[0]
        add('bridge','000','-',6,old)
        for stem,end in product(range(2),repeat=2):
            lines=new.splitlines()
            lines[0] = [s0,s1][stem]
            lines[-1] = [close,lines[-1]][end]
            add('bridge',f'B{stem}{end}','-',6,'\n'.join(lines),repeat=stem==end==1)
        for cost,h in product([6,-6], 'XYU'):
            if h=='U' and cost<0: continue
            t,past = evidence(c,h)
            sides = ix[item,v,'R',cost//6]['prompt'].splitlines()[1:3]
            base = [*past,[s0,s1][c['stem']],*sides]
            def prompt(r):return '\n'.join([*base,ask(r,t,c['wording'])])
            if h=='U':
                for r in 'PAD':add('unseen',r,h,cost,prompt(r))
                continue
            for r in ROLES:
                add('core',r,h,cost,prompt(r),repeat=v==(i+(2 if h=='Y' else 0)+int(cost<0))%4)
            if (cost>0)==(h=='X'):
                add('check','E',h,cost,prompt('E'))
    rows=[]
    for stack in packs.values():
        rng.shuffle(stack)
        rows.extend(stack)
    return [dict(seq=s,**r) for s,r in enumerate(rows,1)]
def material(rows):
    return ''.join(encode(r)+'\n' for r in rows)
if __name__=='__main__':
    rows=build()
    print(Counter((r['wave'],r['group'],bool(r['repeat_of'])) for r in rows))
    print('draft',len(rows),digest(material(rows)))
