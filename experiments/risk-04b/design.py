"""04B stimulus proposal. No collector or model answers. Python standard library."""
from pathlib import Path
from collections import Counter
from itertools import product
from importlib.util import module_from_spec, spec_from_file_location
import random, json, hashlib
BASE=Path(__file__).resolve().parent
spec=spec_from_file_location('rp04', BASE.parent/'risk-04'/'design.py')
prev=module_from_spec(spec)
spec.loader.exec_module(prev)
SEED=2026122011
ITEMS=[k for k in prev.ITEMS if int(k[1:]) in prev.WAVE1]
COSTS=(6,-6)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def serial(rows):return ''.join(prev.encode(r)+'\n' for r in rows)

def setup(i,v):
    a,b=v//2,v%2
    # Two balanced bit columns over twelve menus. The maintenance night is
    # x_first_night XOR repeat_x in the retest subset. Balance that column too.
    u,w=i%2,(i//2)%2
    return dict(x_first_night=a^b^w, style=b^w, named=a^w,
                x_code=b^u, left=a^b^u^w, repeat_x=a^u, time_pre=a^u^w)
def lotteries(i,j):
    # Four outcomes per night, all losses in minutes. Equal means, no common perfect outcome.
    m=20+i%4 if j==0 else 24+(i//4)
    w=2+(i//4 if j==0 else i%4)
    t=15+(i+j)%4
    return ((m-w,m+w),(m-t,m+t))
def past(i,v,z,when):
    # z is the chosen TYPE on the night without maintenance, including the after-event placebo.
    a=setup(i,v)
    name=['小周','小林'][a['named']]
    lines=[f'此前有两晚，{name}分别为自己的设备选方案。每晚计划运行240分钟，下面每个方案的两种结果机会各半。记录中没有实际运行结果。']
    codes=['松竹','云星']
    for j in range(2):
        xc,yc=codes[j][::1-2*(a['x_code']^j)]
        (l,r),(s,t)=lotteries(i,j)
        parts=[f'{xc}少运行{l}或{r}分钟',f'{yc}少运行{s}或{t}分钟']
        if a['left']:parts.reverse()
        pickx=a['x_first_night']^j
        pick=xc if pickx else yc
        if pickx!=(z=='X'):
            other=yc if pickx else xc
            event='一二'[j]
        lines.append('第'+'一二'[j]+'晚，'+'，'.join(parts)+f'。{name}选了{pick}。')
    if a['style']==0:
        intro=f'这两晚只有一次临时维护，事先没人知道维护安排。第{event}晚的{other}方案'
        time=[f'在{name}打开菜单前就已停用',f'在{name}提交最终选择后才停用'][when=='post']
        end='，停用后当晚不可选。其余方案均可选。'
    else:
        intro=f'系统只临时锁过一个选项，锁定安排无法提前知道。第{event}晚，'
        time=[f'{name}看到菜单之前',f'{name}确认选择之后'][when=='post']
        end=f'，系统锁住了{other}，当晚不再可选。其他选项没有限制。'
    lines.append(intro+time+end)
    return name,lines,event
def question(role,name,w):
    return prev.ask(role,name,w)

def build():
    src=[json.loads(s) for s in prev.OLD.read_text().splitlines()]
    opts={(r['item'],r['version'],r['cost10']):r for r in src
          if r['style']=='R' and abs(r['cost10'])==1}
    first=[];retest=[]
    for r in prev.build():
        if r['wave']!=1 or r['group']!='bridge' or r['repeat_of']:continue
        tag='old-'+r['id']
        first.append(dict(r,id=tag,seq=0,when=None,z=None,control_key=None))
        if r['role']=='B11':retest.append(dict(first[-1],id=tag+'-rep',repeat_of=tag))
    for i,k in enumerate(ITEMS):
        for v in range(4):
            cfg=setup(i,v)
            rx='X' if cfg['repeat_x'] else 'Y'
            for z,when in product('XY',('pre','post')):
                name,lines,event=past(i,v,z,when)
                def add(group,role,cost,body,answer=None,rep=False):
                    key=f'{k}-{v}-{role}-{z}-{when}-{cost:+}'
                    text='\n'.join(body)
                    row=dict(seq=0,id=key,item=k,version=v,wave=1,group=group,role=role,
                             hist=None,cost_s=cost,X='甲乙'[v//2],first='XY'[v%2],system=prev.SYS,
                             stem=None,wording=cfg['style'],prompt=text,
                             text_sha=sha(prev.SYS+'\n'+text),repeat_of=None,when=when,z=z,control_key=answer)
                    first.append(row)
                    if rep:retest.append(dict(row,id=key+'-rep',repeat_of=key))
                if z==rx and when==('pre' if cfg['time_pre'] else 'post'):
                    add('timing','T',0,[*lines,f'在{name}作选择时，哪一晚只有一个方案可选？只回答一、二或无。无表示两晚都能二选一。'],
                        event if when=='pre' else '无')
                for cost in COSTS:
                    old=opts[k,v,cost//6]
                    now=[*lines,f'今晚{name}的设备仍计划运行240分钟。以下两种方案都能选，只影响今晚的运行时长。',
                         *old['prompt'].splitlines()[1:3]]
                    for role in ('PDF' if cost==6 else 'PD'):
                        add('core',role,cost,[*now,question(role,name,cfg['style'])],
                            rep=when=='pre' and cost==6 and z==rx)
                    # E deliberately conflicts with the unconstrained historical choice.
                    if when=='pre' and z==rx and (z=='X')==(cost>0):
                        add('mean','E',cost,[*now,question('E',name,cfg['style'])],
                            old['X'] if cost<0 else ('乙' if old['X']=='甲' else '甲'))
    rng=random.Random(SEED)
    rng.shuffle(first);rng.shuffle(retest)
    return [dict(r,seq=i) for i,r in enumerate(first+retest,1)]
if __name__=='__main__':
    rs=build()
    print(len(rs),Counter((r['group'],bool(r['repeat_of'])) for r in rs),sha(serial(rs)))
