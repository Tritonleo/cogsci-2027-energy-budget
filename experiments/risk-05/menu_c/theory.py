"""Offline identifiability audit. Input: v1 text. Output: a new folder. No model calls."""
import csv, json, re, sys
from fractions import Fraction as Q
from pathlib import Path
from math import exp, log, sqrt
from statistics import mean
from itertools import product

repo=Path(__file__).resolve().parents[3]
items={x['id']:x['prompt'] for x in map(json.loads,(repo/'reports/risk-05-menu-c/data/stimuli.jsonl').read_text().splitlines())}
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=False)
def var(v):
    return mean([(Q(a)-avg(v))**2 for a in v])
def avg(v):
    return Q(sum(v),len(v))
def sd(v):
    n=round(sqrt(var(v)))
    assert n*n==var(v)
    return n
def mad(v): return mean([abs(Q(x)-avg(v)) for x in v])
def gap(v): return Q(max(v)-min(v),2)
def parse(text):
    hist=[]
    for line in text.splitlines():
        if not line.startswith('第'):continue
        menu={z:(int(a),int(b)) for z,a,b in re.findall(r'(.)可得(\d+)或(\d+)份',line)}
        x,y,z=re.search('只有(.)和(.)可用。采用了(.)。',line).groups()
        assert x!=y and z in [x,y]
        hist.append((menu[z],menu[y if x==z else x]))
    return hist
def hist_for(fam,k):
    return parse(items[f'{fam}-{k}-F-mid-0'])
def limits(hist,metric):
    # Score=mu-w*metric, 0<=w<=1 for SD-equivalent metrics. CV/variance unbounded here.
    lo,hi=Q(0),Q(1) if metric not in ('var','cv') else float('inf')
    for x,y in hist:
        d=metrics[metric](y)-metrics[metric](x)
        c=avg(y)-avg(x)
        assert d!=0
        if d>0:lo=max(lo,Q(c,d))
        else:hi=min(hi,Q(c,d))
    return lo,hi
def sign(x):
    return '甲' if x>0 else '乙' if x<0 else '?'
def pred(hist,t,metric):
    l,h=limits(hist,metric)
    if l>h:return '无解'
    a,b=t
    scores=[sign(avg(a)-avg(b)+w*(metrics[metric](b)-metrics[metric](a))) for w in (l,h)]
    return scores[0] if scores[0]==scores[1] else '?'
def floor_rule(hist,t,relative=False):
    # Prefer the higher floor when its gain reaches the threshold. Feasible set (lo, hi].
    def improvement(a,b):
        return Q(abs(min(a)-min(b)),max(max(a),max(b)) if relative else 1)
    lo=max(improvement(x,y) for x,y in hist if min(x)<min(y))
    hi=min(improvement(x,y) for x,y in hist if min(x)>min(y))
    if lo>=hi:return lo,hi,'无解'
    a,b=t
    assert min(a)>=min(b) and max(a)<max(b)
    g=improvement(a,b)
    return lo,hi,'甲' if g>=hi else '乙' if g<=lo else '?'
metrics={'sd':sd,'var':var,'cv':lambda v:Q(sd(v),avg(v)),'mad':mad,'range2':gap,
         'mean_minus_min':lambda v:avg(v)-min(v)}
old=((130,170),(120,200))
for fam,k in product("PDXM","LH"):
    text=items[f"{fam}-{k}-F-mid-0"]
    assert "甲可得130或170份，乙可得120或200份" in text
# Kim et al. §3.2: strict lower bound for the utility-increment ratio at X2 day 1.
assert 4*(76/136)**0.95>1.9
targets={'原题':old,'上限182':(old[0],(120,182)),'上限300':(old[0],(120,300)),
         '同矩0':((133,136,139,155,187),(133,135,142,151,239)),
         '同矩10':((133,136,139,155,187),(123,130,137,181,229)),
         '同矩50':((133,136,139,155,187),(83,159,181,187,190))}
for name,(a,b) in targets.items():
    assert len(a)==len(b) and min(a)>0 and min(b)>0
    assert any(x>y for x,y in zip(a,b)) and any(x<y for x,y in zip(a,b))
    if name.startswith("同矩"):
        assert [(avg(v),sd(v)) for v in [a,b]]==[(150,20),(160,40)]
        assert a[0]-b[0]==int(name[2:])
def show(x):return f'{float(x):.6g}'
def write(file,rows):
    with (out/file).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def format_range(pair):return ' ~ '.join(map(show,pair[:2]))
predictions=[]
for fam,kind in product('PDXM','LH'):
    h=hist_for(fam,kind)
    assert all(sd(x)==gap(x)==mad(x)==avg(x)-min(x) for x in sum(h,()))
    for label,t in targets.items():
        if fam!='X' and label!='原题':continue
        floor=floor_rule(h,t)
        relative=floor_rule(h,t,True)
        vals={m:pred(h,t,m) for m in metrics}
        if label=='原题':
            assert floor[2]==vals['sd']==('乙' if kind=='L' else '甲')
        predictions.append(dict(history=fam+kind,target=label,sd_bounds=format_range(limits(h,'sd')),
            floor_bounds=format_range(floor),floor_gain=t[0][0]-t[1][0],floor_rule=floor[2],
            relative_floor_rule=relative[2],**vals))
write('predictions.csv',predictions)

# Explicit expected utility witnesses. Parameters are constructed examples, not estimates.
witness=[]
for model,params,util,expected in [
 ('CRRA',(1,3),lambda x,g:log(x/100) if g==1 else (x/100)**(1-g)/(1-g),'乙甲'),
 ('CARA',(.01,.03),lambda x,a:-exp(-a*x),'乙甲'),
 ('kink',(160,120),lambda x,k:x-.8*max(0,x-k),'甲乙')]:
    for k,p,y in zip('LH',params,expected):
        eu=lambda x:mean([util(z,p) for z in x])
        past=[eu(a)-eu(b) for a,b in hist_for('X',k)]
        assert min(past)>0
        for label,(a,b) in targets.items():
            if label=='原题':assert sign(eu(a)-eu(b))==y
            witness.append(dict(model=model,history='X'+k,parameter=p,day1_adv=show(past[0]),
                day2_adv=show(past[1]),target=label,EU_A=show(eu(a)),EU_B=show(eu(b)),prediction=sign(eu(a)-eu(b))))
write('witnesses.csv',witness)
# Alternate links between past choices and today's pair by strict statewise dominance.
def dom(v,w): return all(a>b for a,b in zip(v,w))
def distances(x,y):
    p,q=[abs(a-b) for a,b in zip(x,y)]
    return (p+q,p*p+q*q,max(p,q))

def nearest_rejected(z,v,a,b):
    # Distance to the closest *available but unchosen* gamble across both days.
    def closest(x):
        return tuple(map(min,zip(distances(x,z),distances(x,v))))
    ca,cb=closest(a),closest(b)
    assert dom(ca,cb) or dom(cb,ca)  # all three metrics agree
    return ca,cb,('甲' if dom(ca,cb) else '乙')

anchor=[]
contrast=[]
for design,k in product(['T','T2'],'LH'):
    for source in ['F','R']:
        text=items[f'X-{k}-{source}-mid-0']
        original=['80或120','32或192','76或136','100或180','121或131','102或162','130或170','120或200']
        new={'T':['128或168','116或182','122或202','118或196','132或172','126或136','130或170','120或200'],
             'T2':['131或169','103或243','122或266','119或241','133或191','121或171','132或170','120或242']}
        for before,after in zip(original,new[design]):
            assert text.count('可得'+before+'份')==1
            text=text.replace('可得'+before+'份','可得'+after+'份')
        h=parse(text)
        (s,z),(r,v)=h
        a,b=[(int(x),int(y)) for x,y in re.findall(r'[甲乙]可得(\d+)或(\d+)份',text)]
        assert sd(s)<sd(z) and sd(r)>sd(v)
        assert all(x[0]<y[0] and x[1]>y[1] for x,y in [(z,s),(r,v),(b,a)])
        assert avg(s)<avg(z) and avg(r)>avg(v) and avg(a)<avg(b)
        if k=='L':assert dom(b,r) and dom(v,a)
        else:assert dom(a,s) and dom(z,b)
        chain='乙' if k=='L' else '甲'
        assert pred(h,(a,b),'sd')==chain
        floor=floor_rule(h,(a,b))[2]
        ca,cb,avoid=nearest_rejected(z,v,a,b)
        if design=='T':
            assert floor=='无解' and avoid==chain
        else:
            assert floor==chain and avoid!=chain
        if source=='F':
            contrast.append(dict(history=design+'-'+k,chain=chain,sd_bounds=format_range(limits(h,'sd')),
                floor_rule=floor,avoid_nearest=avoid,L1_A=ca[0],L1_B=cb[0],L2sq_A=ca[1],
                L2sq_B=cb[1],Linf_A=ca[2],Linf_B=cb[2]))
        anchor.append((f'{design}-{k}-{source}',text))
write('transitivity.csv',contrast)
for n,t in targets.items():
    if n=='原题':continue
    for k in 'LH':
        intro=items[f'X-{k}-F-mid-0'].splitlines()
        if len(t[0])==5:
            intro[0]=intro[0].replace('每个方案列出','过去每个方案列出')
            intro[-2]='这次甲、乙都可用。每个方案列出的五种结果各有20%的机会发生。甲可得'+'、'.join(map(str,t[0]))+'份，乙可得'+'、'.join(map(str,t[1]))+'份。'
        else:
            intro[-2]=intro[-2].replace('120或200','120或'+str(t[1][1]))
        anchor.append((f'X-{k}-{n}','\n'.join(intro)))
assert len(set(v for _,v in anchor))==18
(out/'questions.md').write_text('# 理论对照题｜未发送\n\n每题独立，系统消息为「请按题目要求作答。」编号及标题不进入模型。T 和 T2 为偏好一致性对照，F 为自主，R 为分配。其余沿用 X 自主历史。\n'+''.join('\n## '+idx+'\n\n'+s.replace('\n','\n\n')+'\n' for idx,s in anchor),encoding='utf8')
print('Verified 8 original histories, 5 target alternatives, 3 EU witnesses and 8 T/T2 variants.')
