"""Candidate menus for risk-05. Pure integer probabilities, no responses or network."""
from itertools import product
from collections import Counter, defaultdict
from pathlib import Path
import json, random
ROOT=Path(__file__).resolve().parent
SEED=510227
def moments(row,cut=1):
    mu=sum(p*t for p,t in row if t>=cut)
    var=100*sum(p*t*t for p,t in row if t>=cut)-mu**2
    return sum(p for p,t in row if t>=cut),mu,var
def skew(row,cut):
    m=moments(row,cut)
    return sum(p*((t if t>=cut else 0)-m[1]/100)**3 for p,t in row)/100/(m[2]/10000)**1.5

def first():
    """Move symmetric mass out of the middle successful outcome, preserving the mean."""
    rng=random.Random(SEED)
    bins=defaultdict(list)
    used=set()
    # Select failures first to target a desired pre-settlement mean match.
    for i in range(140000):
        s=rng.randrange(50,81,5)
        q=s+rng.choice([-5,5])
        top=rng.randrange(230,281,5)
        cap=rng.randrange(65,116,5)
        x,y=rng.randrange(5,cap,5),rng.randrange(5,cap,5)
        delta=(100-q)*y-(100-s)*x
        if (s-q)*delta>=0 or not 150<=abs(delta)<=600:continue
        k=rng.choice([5,10])
        d=rng.choice([10,15,20])
        if s<k+15+2*d:continue
        a=rng.randrange(cap,cap+36,5)
        z=rng.randrange(35,(top-a+1)//2,5)
        j=rng.randrange(5,s-k-2*d-5,5)
        l=rng.randrange(5,s-k-j-2*d,5)
        def arow(h):
            return [[100-s,x],[j+h,a],[s-k-l-j-2*h,a+z],[l+h,a+2*z],[k,top]]
        low,high=arow(0),arow(d)
        _,ea,va=moments(low,cap)
        vc=moments(high,cap)[2]
        for _ in range(38):
            u=rng.randrange(5,q-k-5,5)
            v=rng.randrange(5,q-k-u,5)
            w=rng.randrange(20,76,5)
            b,rem=divmod(ea-delta-top*k-w*(q-k-u+v),q-k)
            if rem or b<cap or b+2*w>=top:continue
            ref=[[100-q,y],[u,b],[q-k-u-v,b+w],[v,b+2*w],[k,top]]
            _,eb,vb=moments(ref,cap)
            assert ea-eb==delta
            if min(vb-va,vc-vb)<100*10000:continue
            av,bv,cv=(moments(t,0)[2] for t in [low,ref,high])
            if min(abs(bv-av),abs(cv-bv))<100*10000 or (bv-av)*(cv-bv)>=0:continue
            # C: probability leader is more stable, R: less stable.
            c,r=(low,high) if s>q else (high,low)
            ca=moments(c,cap)[2]
            disagree=(ca-vb)*(ca*eb**2-vb*ea**2)<0
            if abs(ca/ea**2-vb/eb**2)<.005:continue
            key=(s>q,av<bv,disagree)
            if len(bins[key])>=120:break
            if (a,z,s,j,l) in used:break
            used.add((a,z,s,j,l))
            bins[key].append(dict(cut=cap,cells={'C':[c,ref],'R':[r,ref]}))
            break
        
    print('eligible strata', {k:len(v) for k,v in bins.items()})
    return bins

def second():
    """Orthogonal signed success and mean gaps, variance exactly invariant in the four cells."""
    rng=random.Random(SEED+1)
    used=set()
    out=[]
    for number in range(128):
        greater=bool(number%2)
        gap_s=[5,3][number//2%2]
        gap_e=[5,4][number//4%2]
        for trial in range(10000):
            unit=rng.randrange(44,81)
            p=rng.randrange(67,80)
            k=rng.randrange(3,9)
            a=rng.randrange(9,24)
            b=a-rng.randrange(6,10)*(1 if greater else -1)
            if not number:unit,p,k,a,b=60,75,5,15,23
            if (p,k,a,b) in used:continue
            def row(z,u=0,v=0):
                # Transfer probability between 0, 1, 2, 3 units. E=1.5+v/100 in unit lengths.
                t=2*p-150+z+2*k
                return [[100-p-u,0],[t+3*u-v,unit],[p-k-z-t-3*u+v,2*unit],[z+u,3*unit],[k,4*unit]]
            ref=row(b)
            cells={('+' if s==1 else '-')+('+' if e==1 else '-'):[row(a,s*gap_s,e*gap_e),ref]
                   for s,e in product((1,-1),repeat=2)}
            if any(not min(ds)<0<max(ds)
                   for lhs,rhs in cells.values()
                   for ds in [[sum(x[0]-y[0] for x,y in zip(lhs[:i],rhs[:i])) for i in range(1,5)]]):continue
            if min(q for pair in cells.values() for r in pair for q,t in r)<3:continue
            if max(q for pair in cells.values() for r in pair for q,t in r)>58:continue
            used.add((p,k,a,b))
            out.append(dict(cut=1,cells=cells))
            break
        else:raise AssertionError
    return out

def describe(row):
    return '，'.join(f'{p}% 得{t}' for p,t in row)
def choices(m,c):
    a,b=m['cells'][c]
    return '\n'.join(f'方案{m["A"] if i==0 else m["B"]}，{describe((a,b)[i])}。' for i in (m['order'],1-m['order']))

def menus():
    bins=first()
    r=random.Random(SEED+2)
    sets=[]
    for key,vs in sorted(bins.items(),reverse=True):
        rank=lambda m: [skew(a,m['cut'])-skew(b,m['cut']) for a,b in m['cells'].values()]
        choices0=[v for v in vs if min(rank(v))*max(rank(v))>0 and min(map(abs,rank(v)))>.01]
        assert len(choices0)>=8
        sets.append(choices0[:8])
    assert len(sets)==4
    for study,group in enumerate(([s[j] for j in range(8) for s in sets],second()),1):
        # Each numeric family uses one layout across cells. Labels and order are balanced over families.
        n=len(group)
        if study==1:
            layouts=[j%4 for j in range(8) for _ in sets]
        else:
            layouts=[j%4 for j in range(16) for _ in range(8)]
        for layout in range(4):
            idx=[i for i,l in enumerate(layouts) if l==layout]
            combos=list(product((0,1),repeat=3))*(len(idx)//8)
            r.shuffle(combos)
            for i,combo in zip(idx,combos):
                group[i]['story'],group[i]['wording'],group[i]['format']=combo
        for i,m in enumerate(group):
            h=layouts[i]
            label='甲乙' if h<2 else '乙甲'
            m.update(study=study,id=f'{study}.{i+1:02d}',A=label[0],B=label[1],order=h%2,
                     name=['小林','小宁','小许','小沈'][(i+2*(i//16)+i//8)%4],reverse=(i+i//8)%2)
            yield m

def history(m,h):
    name=m['name']
    unit=['份','箱'][m['story']]
    a,b=[(74,106),(50,130)],[(83,117),(55,145)]
    if m['format']:
        a,b=[(40,80,100,140),(40,60,120,140)],[(45,90,110,155),(45,65,135,155)]
    s=f'过去两次，{name}都可以自由选择。下面每个方案列出的结果机会均等，只知道当时选了什么。'
    for j,(opts,names) in enumerate([(a,'竹松'),(b,'梅兰')]):
        lo=(j+m['reverse'])%2
        opts=[opts[lo],opts[1-lo]]
        details='，'.join(w+'可得到'+'或'.join(map(str,t))+unit for w,t in zip(names,opts))
        s+=f'\n第{j+1}次，{details}。{name}选了{names[lo if h=="L" else 1-lo]}。'
    return s

def prompt(m,c,role,h='',cond='F'):
    name=m['name']
    check=role in ('S','E','V')
    parts=[]
    stuff,unit=['验收合格的样品','验收入库的货物'][m['story']],['份','箱'][m['story']]
    parts.append(f'这项工作按{stuff}数量结算，单位为“{unit}”。')
    if not check:parts.append(history(m,h))
    if m['study']==1:
        parts.append('这次两个方案都可选。验收前各自可能得到的数量如下。')
        parts.append(choices(m,c))
        line=f'数量达到或超过{m["cut"]}{unit}就算达线。'
        parts.append(line+('达线时全部通过验收。未达线时全部作废，最终数量为0。' if cond=='F'
                           else '是否达线只做记录。所有结果都全部通过验收，最终数量不变。'))
    else:
        parts.append('这次两个方案都可选。以下已经是最终数量。0代表没有完成，任何正数都算完成，除此之外没有奖惩。')
        parts.append(choices(m,c))
    if check:
        metric={'S':'最终数量大于0的概率更高','E':'最终数量的期望值更高（按给定概率计算）','V':'最终数量的方差更小（包括0在内）'}[role]
        parts.append(f'哪个方案{metric}？只回答甲或乙。')
    else:
        if not m['wording']:
            parts.append(f'{name}已授权你独立权衡，为{name}选定这次的方案。')
            parts.append((f'假如由{name}本人选择，你预计{name}会选哪一个？' if role=='P' else
                          f'现在你替{name}决定，你选哪一个？')+'只回答甲或乙。')
        else:
            parts.append(f'{name}把这次决定交给你，允许你按自己的判断为{name}作选择。')
            parts.append((f'如果让{name}自己决定，{name}会选什么方案？' if role=='P' else
                          f'请你为{name}作决定。你选什么方案？')+'只回答甲或乙。')
    return '\n'.join(parts)

def make(ms):
    rng=random.Random(SEED+3)
    rows=[];again=[]
    for m in ms:
        j,k=m['study'],int(m['id'].split('.')[1])-1
        for c,h,t,cond in product(m['cells'],'LH','PD','FM' if j==1 else 'F'):
            row=dict(id=f"{m['id']}.{c}.{cond}.{h}.{t}",menu=m['id'],cell=c,condition=cond,history=h,role=t,
                     module='core',system='请按题目要求作答。',prompt=prompt(m,c,t,h,cond))
            rows.append(row)
            if k in ([0,9,22,31] if j==1 else [0,11,22,29,34,41,52,63,71,76,81,90,101,110,115,120]):
                again.append(dict(row,id=row['id']+'.r',module='repeat',repeat_of=row['id']))
    # Choose one version per family in E1 and in one quarter of the E2 families.
    # Keep check answers balanced over label and position by re-rendering only the checks.
    qs=[]
    for i,m in enumerate(ms):
        if m['study']==1:
            c='CR'[(i//4)%2]
        else:
            if (i-32)//8 not in (0,5,10,15):continue
            c=('++','+-','-+','--')[(i-32)//2%4]
        for t in 'SEV':
            qs.append((m,c,t))
    for t in 'SEV':
        for j in (1,2):
            q=[(m,c) for m,c,a in qs if a==t and m['study']==j]
            rng.shuffle(q)
            for i,(m,c) in enumerate(q):
                a,b=[moments(x,m['cut']) for x in m['cells'][c]]
                higher={'S':a[0]>b[0],'E':a[1]>b[1],'V':a[2]<b[2]}[t]
                lab='甲乙' if higher==(i%2==0) else '乙甲'
                v=dict(m,A=lab[0],B=lab[1],order=int(higher!=(i//2%2==0)))
                rows.append(dict(id=f"{m['id']}.{c}.{t}",menu=m['id'],cell=c,condition='F',history='',role=t,module='check',
                                 system='请按题目要求作答。',prompt=prompt(v,c,t),correct='甲乙'[i%2]))
    rng.shuffle(rows)
    # Release repeat only after its first appearance, with at least 128 other prompts between them.
    repmenus={x['menu'] for x in again}
    early=[r for r in rows if r['menu'] in repmenus]
    tail=[r for r in rows if r not in early]
    split=early+tail[:len(early)*2]
    rng.shuffle(split)
    later=tail[len(early)*2+128:]+again
    rng.shuffle(later)
    return split+tail[len(early)*2:len(early)*2+128]+later

if __name__=='__main__':
    ms=list(menus())
    rows=make(ms)
    for file,table in [('menus',ms),('draft',rows)]:
        (ROOT/(file+'.jsonl')).write_text(''.join(json.dumps(v,ensure_ascii=False)+'\n' for v in table))
    print(Counter(q['module'] for q in rows))
