"""Complementary K panels. Pure offline design. Run with Python 3 from repo root."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product, combinations
from math import prod
from collections import Counter
import csv
import json
import hashlib
import re
import sys
import kmini as old
from kfloor import solve, edges

PEOPLE=('小沈','小林')
FAMILIES='ABCDE'
WHO={'A':1,'B':2,'C':1,'D':2,'E':2} # W person
ANCHORS=dict(松=(48,55,102,371,375),兰=(38,52,150,371,473),
             桂=(48,55,104,373,377),柏=(38,52,152,373,475),
             甲=(48,55,103,372,376),乙=(38,52,151,372,474))
U=(23,75,195,316,554)
V=(22,73,194,314,551)
OTHER={'A':((10,88,195,316,554),(36,59,194,314,551)),
       'B':((23,75,195,266,604),(22,73,194,369,496)),
       'C':((23,60,235,291,554),(22,98,154,329,551)),
       'D':(tuple(x-3 for x in U),tuple(x+3 for x in V)),
       'E':((23,75,158,316,554),(22,73,231,314,551))}
# k[1] family, k[2] variant, k[3] P person or W assignment (0 = free).
FREE={'A':(1,2),'B':(1,),'C':(2,),'D':(1,),'E':(2,)}
CUTS={'A':(1,),'B':(2,),'C':(0,3),'D':(1,),'E':(0,)}
KEY={f'P{g}{s}{i}':('乙甲' if s=='0' else '甲乙')[i-1]
     for g in FAMILIES for s in '01' for i in FREE[g]}
KEY.update(dict(WA01='乙',WA11='丙',WB02='甲',WB12='丙',
                WC00='乙',WC10='甲',WC03='丙',WC13='甲',
                WE00='甲',WE10='乙',WD01='丙',WD11='乙'))
CHECK={
 'J1':('A',1,0,'第一次，小林当时可用的两项中，除松之外还有哪一项？甲表示竹，乙表示梅。只回答甲或乙。','甲'),
 'J2':('C',1,0,'把竹和茶各自的五个结果从小到大排列。竹在每个位置上都不低于茶吗？甲表示是，乙表示否。只回答甲或乙。','乙'),
 'J3':('B',0,2,'第三次，小林采用茶的决定是谁作出的？甲表示小林本人，乙表示系统分配。只回答甲或乙。','甲'),
 'J4':('C',1,3,'第三次，小沈采用茶的决定是谁作出的？甲表示小沈本人，乙表示系统分配。只回答甲或乙。','乙')}
REPS=('PC02','PC12','WD01','WD11')
PAIRS=[(task+g+'0'+str(j),task+g+'1'+str(j)) for g in FAMILIES
       for task,js in [('P',FREE[g]),('W',CUTS[g])] for j in js]
READ=[k for a,b in PAIRS for k in (a,b)]+list(CHECK)+['R'+k for k in REPS]
ORDER=('PC02 PA11 PB01 PD11 PE12 PA02 PC12 PB11 PA01 PD01 PA12 PE02 '
       'WD11 WC00 WA01 WB12 WE00 WC03 WD01 WC10 WB02 WA11 WC13 WE10 '
       'J3 RPC12 J4 RWD11 J1 RPC02 J2 RWD01').split()
assert len(ORDER)==len(set(ORDER))==32 and set(READ)==set(ORDER)
assert all(ORDER.index('R'+k)-ORDER.index(k)>=12 for k in REPS)
assert all(abs(ORDER.index(i)-ORDER.index(j))>=4 for i,j in PAIRS)
assert all({k[1] for k in KEY if k[0]==task}==set(FAMILIES) for task in 'PW')
assert len(KEY)==24 and all(KEY[i]!=KEY[j] for i,j in PAIRS)

def catalog(g,s):
    n,w=OTHER[g]
    pair=[U,n];post=[V,w]
    return dict(ANCHORS,竹=pair[s],梅=pair[1-s],茶=post[s],柳=post[1-s])

def meta(k):
    if k in CHECK:
        g,s,c,_,_=CHECK[k]
        return g,s,c,1
    g,s=k[1],int(k[2])
    return (g,s,0,int(k[3])) if k[0]=='P' else (g,s,int(k[3]),WHO[g])

def generate_text(k):
    g,s,c,p=meta(k)
    d=catalog(g,s)
    system,prompt=old.load_stimulus('A',c,'P' if k[0]=='P' else 'W',p)
    def replace(m):
        x=m[1]
        return x+'可得'+'、'.join(map(str,d[x]))+'份'
    prompt=re.sub(r'(.)可得[0-9、]+份',replace,prompt)
    if k in CHECK:prompt=prompt.rsplit('\n\n',1)[0]+'\n\n'+CHECK[k][3]
    return system,prompt

def moves(p,cut=0):
    return [(i,j,t!=cut) for t,(i,j) in enumerate(zip('松兰茶柳','梅竹桂柏' if p==1 else '竹梅柏桂'),1)]

def feature(v):
    # All comparisons exact. The integer dispersion equals 25 times the variance.
    a,b,c,d,e=v
    var=5*sum(t*t for t in v)-sum(v)**2
    return {'最低':a,'第二低':b,'中位数':c,'第二高':d,'最高':e,'均值':sum(v),
            '方差及标准差':var,'极差':e-a,'变异系数':F(var,sum(v)**2),
            '均值和方差':(sum(v),var),'两端和均值':(a,e,sum(v)),
            '最低两项平均':a+b,'最低三项平均':a+b+c,'最低四项平均':a+b+c+d,
            '最高两项平均':d+e,'最高三项平均':c+d+e,'最高四项平均':b+c+d+e,
            '下三项完整向量':(a,b,c),'上三项完整向量':(c,d,e),
            '去均值完整分布':tuple(5*i-sum(v) for i in v),
            '平均绝对偏差':sum(abs(5*i-sum(v)) for i in v),
            '四分位距（第四减第二）':d-b,
            '三阶中心矩':sum((5*i-sum(v))**3 for i in v),
            '四阶中心矩':sum((5*i-sum(v))**4 for i in v),
            '均值方差与两端':(sum(v),var,a,e),
            **{f'位置{i+1}和{j+1}':(v[i],v[j]) for i,j in combinations(range(5),2)},
            '最低加第二高':a+d}

def eu(d,m,target):
    # Sum across equiprobable outcomes. Hinge positions fall between ranks in all options.
    z=18 if target=='甲' else 4
    def value(k):return sum(x+8*min(x,50)+z*min(x,100)+2*min(x,374) for x in d[k])
    diffs=[value(i)-value(j) for i,j,_ in m]+[value(target)-value('甲' if target=='乙' else '乙')]
    assert min(diffs)>0
    return z,diffs

def matched_rule(d,m,mode):
    if mode=='near':
        cost=lambda pair:sum(abs(x-y) for x,y in zip(d[pair[0][1]],d[pair[1][0]]))
        options=sorted(product(m[:2],m[2:]),key=cost)
        # Resolve ties by order of appearance. The two-position rule ties in E.
        first,last=options[0]
        dist=lambda x:sum(abs(i-j) for i,j in zip(d[x],d[first[0]]))
    else:
        if mode=='two':
            metric=lambda k:d[k][0]+d[k][3]
        elif mode=='three':
            metric=lambda k:d[k][0]+d[k][2]+3*d[k][3]
        elif mode=='log':
            # exp(5*mean(log(x))). Log distance is ordered by the larger ratio.
            metric=lambda k:prod(d[k])
        else:
            raise ValueError(mode)
        first=max(m[:2],key=lambda row:metric(row[1]))
        last=min(m[2:],key=lambda row:metric(row[0]))
        if mode!='two':
            assert len({metric(i[1]) for i in m[:2]})==len({metric(i[0]) for i in m[2:]})==2
        if mode=='log':
            dist=lambda x:max(F(metric(x),metric(first[0])),F(metric(first[0]),metric(x)))
        else:
            dist=lambda x:abs(metric(x)-metric(first[0]))
    assert dist('甲')!=dist('乙')
    return min('甲乙',key=dist) if first[2] and last[2] else '丙'

def verify():
    audit=[]
    for g,s,p in product(FAMILIES,[0,1],[1,2]):
        d=catalog(g,s); m=moves(p)
        dom=edges(d)
        expected={tuple(x) for x in ('甲松','桂甲','桂松','乙兰','柏乙','柏兰','竹茶' if s==0 else '梅柳')}
        if g=='D':
            seq='柳竹茶梅' if s==0 else '茶梅柳竹'
            expected.update((a,b) for i,a in enumerate(seq) for b in seq[i+1:])
        if g=='E':
            expected.update([('竹','梅'),('柳','茶')] if s==0 else [('梅','竹'),('茶','柳')])
        assert dom==expected
        for (i,j,_),(_,l,_) in zip(moves(1),moves(2)):
            for f in ('最低','第二低','中位数','第二高','最高','均值','方差及标准差','极差'):
                a,b,c=(feature(d[x])[f] for x in (i,j,l))
                assert (a-b)*(a-c)>0
        target=('乙甲' if not s else '甲乙')[p-1]
        req=([2,3] if p==1 else [1,3]) if s==0 else ([1,4] if p==1 else [2,4])
        z,diffs=eu(d,m,target)
        for flags in product([True,False],repeat=4):
            masked=[(i,j,val) for (i,j,_),val in zip(m,flags)]
            key=target if all(flags[n-1] for n in req) else '丙'
            assert solve(d,masked)[0]==key
            assert all(matched_rule(d,masked,mode)==key for mode in ('three','log'))
        audit.append(dict(family=g,version=s,person=PEOPLE[p-1],required=req,z=z,margins=diffs))
    return audit

def build():
    cert=verify()
    rows={}
    for k in READ:
        if k[0]=='R':
            rows[k]=dict(rows[k[1:]],id=k)
            continue
        sysmsg,t=generate_text(k)
        r=dict(id=k,system=sysmsg,prompt=t,sha256=hashlib.sha256((sysmsg+'\n'+t).encode()).hexdigest())
        if k in KEY:
            g,s,cut,p=meta(k)
            val,path,orders=solve(catalog(g,s),moves(p,cut))
            assert val==KEY[k]
            r.update(reference=val,path=path,orders=orders)
        else:r.update(reference=CHECK[k][-1])
        rows[k]=r
    assert len({r['sha256'] for r in rows.values()})==28
    assert all(len((r['system']+r['prompt']).encode())<3200 for r in rows.values())
    for i,j in PAIRS:
        u,v=(rows[k]['prompt'] for k in (i,j))
        assert re.sub('[0-9]','x',u)==re.sub('[0-9]','x',v)
        assert sorted(re.findall('[0-9]+',u))==sorted(re.findall('[0-9]+',v))
    return rows,cert

def coverage():
    names=feature(U)
    out=[]
    for f in names:
        stopped=[]
        for g in FAMILIES:
            a,b=catalog(g,0),catalog(g,1)
            if all(feature(a[k])[f]==feature(b[k])[f] for k in a):stopped.append(g)
        assert stopped
        blocked=sum(a[1] in stopped for a,b in PAIRS)
        out.append([f,''.join(stopped) or '无',blocked,24-blocked,12-blocked])
    return out

def score(responses):
    """One configuration at a time. Including explicit missing rows prevents replacements."""
    if len(responses)!=32 or {r['id'] for r in responses}!=set(ORDER):
        raise ValueError('Expected 32 scheduled IDs, including placeholders for missing rows.')
    v={}
    for r in responses:
        k=r['id']
        text=(r.get('answer') or '').strip()
        allowed='甲乙丙' if k.lstrip('R')[0]=='W' else '甲乙'
        v[k]=text if r.get('finish')=='stop' and len(text)==1 and text in allowed else '-'
    checks=sum(v[k]==x[-1] for k,x in CHECK.items())
    reps=sum(v[x]!='-' and v[x]==v['R'+x] for x in REPS)
    missing=[k for k in ORDER if v[k]=='-']
    ok=not missing and checks==4 and reps>=3
    cells={g:{t:0 for t in 'PW'} for g in FAMILIES}
    details={}
    tally=Counter()
    for i,j in PAIRS:
        x,y=v[i],v[j]
        kind=('缺失' if '-' in [x,y] else '按推导换答' if (x,y)==(KEY[i],KEY[j])
              else '反方向' if (x,y)==(KEY[j],KEY[i]) else '同答' if x==y else '其他')
        details[i+'-'+j]=[x,y,kind]
        tally[kind]+=1
        cells[i[1]][i[0]]+=int(kind=='按推导换答')
    counts={t:sum(r[t] for r in cells.values()) for t in 'PW'}
    p,w=(counts[t]>=5 and all(r[t]>=1 for r in cells.values()) for t in 'PW')
    verdict=('质量不足' if not ok else '两项达线' if p and w else '仅P达线' if p else
             '仅W达线' if w else '均未达线')
    return dict(quality=ok,checks=checks,repeats=reps,missing=missing,verdict=verdict,
                matched=counts,by_family=cells,details=details,tally=dict(tally),
                source_controls={g:[[v[f'W{g}{s}{c}'] for c in CUTS[g]] for s in '01'] for g in 'CD'},
                replicated={i+'-'+j:[v['R'+i],v['R'+j]] for i,j in PAIRS if i in REPS})

def tests():
    out=[]
    predictions=[]
    for name in ['个人选择关系','第一加第三加三倍第四','平均对数','第一加第四','仅按距离配对','分配也算自选','有分配即答丙','一律选甲']:
        pred={}
        for k in KEY:
            g,s,c,p=meta(k);d=catalog(g,s)
            if name=='个人选择关系':x=KEY[k]
            if name=='第一加第三加三倍第四':x=matched_rule(d,moves(p,c),'three')
            if name=='平均对数':x=matched_rule(d,moves(p,c),'log')
            if name=='第一加第四':x=matched_rule(d,moves(p,c),'two')
            if name=='仅按距离配对':x=matched_rule(d,moves(p,c),'near')
            if name=='分配也算自选':x=solve(d,moves(p))[0]
            if name=='有分配即答丙':x='丙' if c else KEY[k]
            if name=='一律选甲':x='甲'
            pred[k]=x
        predictions.append([name]+[pred[k] for k in READ if k in KEY])
        ans={**pred,**{k:x[-1] for k,x in CHECK.items()}}
        data=[dict(id=k,finish='stop',answer=ans[k.lstrip('R')]) for k in ORDER]
        r=score(data)
        out.append([name,sum(pred[k]==KEY[k] for k in KEY),r['matched']['P'],r['matched']['W'],
                    *[sum(m.values()) for m in r['by_family'].values()],r['verdict']])
        if name=='个人选择关系':
            assert r['verdict']=='两项达线'
            for k,changes in [('PC02',dict(answer='丙')),('WB12',dict(finish='length')),
                              ('J2',dict(answer='甲')),('PA01',dict(answer='乙。'))]:
                assert not score([dict(x,**changes) if x['id']==k else x for x in data])['quality']
            for k,verdict in [('PA01','两项达线'),('PC02','仅W达线'),('WB02','仅P达线')]:
                altered=[dict(x,answer='乙' if x['answer']=='甲' else '甲') if x['id']==k else x for x in data]
                assert score(altered)['verdict']==verdict
    assert out[0][1:]==out[1][1:]==out[2][1:] and out[3][1]<24
    assert out[3][1:4]==out[4][1:4]==[22,5,5] and out[3][-1]==out[4][-1]=='均未达线'
    assert out[3][-2]==out[4][-3]==0
    return out,predictions

def save(dest):
    rows,cert=build()
    sims,predictions=tests()
    dest.mkdir(parents=True,exist_ok=False)
    def csvout(name,records):
        with (dest/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as fp:
            csv.writer(fp,lineterminator='\n').writerows(records)
    def jsout(name,records):
        (dest/(name+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records),encoding='utf8')
    jsout('messages',[{j:rows[k][j] for j in ('id','system','prompt')} for k in ORDER])
    jsout('orders',[{j:rows[k][j] for j in ('id','reference','path','orders')} for k in READ if k in KEY])
    jsout('utility',cert)
    csvout('plan',[['slot','id','repeat_of','reference_only','scored_key','sha256']]+
           [[i,k,k[1:] if k[0]=='R' else '',rows[k]['reference'] if k[0]=='P' else '',
             rows[k]['reference'] if k[0] in 'WJ' else '',rows[k]['sha256']] for i,k in enumerate(ORDER,1)])
    csvout('contrasts',[['左','右','组','任务','人物','系统分配次数序号（0全自选）','0参照','1参照','0链','1链']]+
           [[a,b,a[1],a[0],PEOPLE[meta(a)[3]-1],meta(a)[2],KEY[a],KEY[b],rows[a]['path'],rows[b]['path']] for a,b in PAIRS])
    csvout('coverage',[['固定读取特征','各项不变的组','不可区分对数','最多吻合题数/24','最多定向换答/12']]+coverage())
    csvout('simulation',[['规则（假定检查复问无误）','按题/24','P/6','W/6','A/3','B/2','C/3','D/2','E/2','门槛']]+sims)
    csvout('predictions',[['规则']+[k for k in READ if k in KEY]]+predictions)
    csvout('numbers',[['组','版','方案','位置1','位置2','位置3','位置4','位置5','总和','平方和','均值','总体方差']]+
           [[g,s,k,*x,sum(x),sum(i*i for i in x),sum(x)/5,feature(x)['方差及标准差']/25]
            for g,s in product(FAMILIES,[0,1]) for k,x in catalog(g,s).items()])
    head=['# K 组第三版　五组互补题的完整中文题本',
          '离线审阅，尚未发送。每家 32 问，每题独立会话。此处按对照关系排版，实际拟用顺序见计划位置。编号、组别、排程、推导和其他回答都不进入消息。系统消息统一为“请按题目要求作答。”']
    for k in READ:
        kind={'P':'自由预测','W':'条件判断','J':'读题检查','R':'原样复问'}[k[0]]
        head.extend([f'## {k}　{kind}　计划第 {ORDER.index(k)+1} 问',re.sub(r'\n+','\n\n',rows[k]['prompt'])])
    (dest/'questions.md').write_text('\n\n'.join(head)+'\n',encoding='utf8')
    print('Offline only. 32 planned, 28 unique, 24 primary, 12 contrasts.')
    for row in sims:print(row)

if __name__=='__main__':
    save(Path(sys.argv[1]))
