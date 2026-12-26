"""K v4 offline proposal. Reuse v3 matching rules and all non-C catalogues unchanged."""
import csv
from collections import Counter
from itertools import product
import json
import hashlib
from math import log, prod
from pathlib import Path
import re
import sys

import kmini as old
import kcomplement as v3
from kcomplement import PEOPLE, FAMILIES, WHO, ANCHORS, CUTS, CHECK, moves, feature, matched_rule
from kfloor import solve, edges

NEW_C=((22,72,193,356,554),(22,97,156,368,554),
       (21,71,192,355,551),(21,57,220,341,551))
# Coefficients of min(x, knot), in addition to x. Existence witnesses only.
KNOTS={
    '乙':[(36,1),(38,1),(48,78),(193,1),(194,1),(314,19),(355,1),(369,1),(371,3)],
    '甲':[(57,164),(59,1),(73,11),(314,32),(341,11),(368,3),(369,1)]}
FREE={**v3.FREE,'A':(2,),'C':(1,2)}
KEY={k.replace('PA01','PC01').replace('PA11','PC11'):val for k,val in v3.KEY.items()}
REPS=('PC01','PC11','WC03','WC13')
PAIRS=[(task+g+'0'+str(j),task+g+'1'+str(j)) for g in FAMILIES
       for task,js in [('P',FREE[g]),('W',CUTS[g])] for j in js]
READ=[k for a,b in PAIRS for k in (a,b)]+list(CHECK)+['R'+k for k in REPS]
ORDER=('PC02 PD11 PB01 PC11 PE12 PA02 PC12 PB11 PC01 PD01 PA12 PE02 '
       'WC13 WD11 WC00 WB12 WE00 WC03 WA01 WC10 WD01 WB02 WA11 WE10 '
       'J3 RPC11 J4 RWC13 J1 RPC01 J2 RWC03').split()
assert len(ORDER)==len(set(ORDER))==32 and set(READ)==set(ORDER)
assert all(ORDER.index('R'+k)-ORDER.index(k)>=12 for k in REPS)
assert all(abs(ORDER.index(i)-ORDER.index(j))>=4 for i,j in PAIRS)
assert all({k[1] for k in KEY if k[0]==task}==set(FAMILIES) for task in 'PW')
assert len(KEY)==24 and all(KEY[i]!=KEY[j] for i,j in PAIRS)


def catalog(g,s):
    if g!='C':
        return v3.catalog(g,s)
    return dict(ANCHORS,竹=NEW_C[s],梅=NEW_C[1-s],茶=NEW_C[2+s],柳=NEW_C[3-s])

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


def eu(d,m,target):
    knots=KNOTS[target]
    def value(k):
        return sum(x+sum(weight*min(x,level) for level,weight in knots) for x in d[k])
    diffs=[value(i)-value(j) for i,j,_ in m]+[value(target)-value('甲' if target=='乙' else '乙')]
    assert min(diffs)>0
    return knots,diffs


def local_rule(d,m):
    # Pair an unused option from rounds 1/2 with a used option from rounds 3/4.
    # Require strict dominance, then use raw L1 proximity. No full ranking.
    pairs=[(a,b) for a,b in product(m[:2],m[2:]) if (a[1],b[0]) in edges(d)]
    assert len(pairs)==1
    a,b=pairs[0]
    if not (a[2] and b[2]):
        return '丙'
    cost=lambda j:sum(abs(x-y) for x,y in zip(d[a[0]],d[j]))
    assert cost('甲')!=cost('乙')
    return min('甲乙',key=cost)


def polynomial(xs):
    # Ascending coefficients of the product of (wealth + x).
    result=[1]
    for x in xs:
        result=[a*x+b for a,b in zip(result+[0],[0]+result)]
    return result


def sign_proofs():
    # Strict at wealth=0 and all higher coefficients nonnegative.
    out=[]
    def add(g,d,lo,hi):
        left,right=(polynomial([x for k in items for x in d[k]]) for items in (lo,hi))
        diff=[b-a for a,b in zip(left,right,strict=True)]
        assert diff[0]>0 and min(diff)>=0
        out.append(dict(group=g,greater=hi,less=lo,coefficients_low_to_high=diff))
    for g in FAMILIES:
        d=catalog(g,0)
        for i,j in (('竹','梅'),('柳','茶')) if g=='C' else (('梅','竹'),('茶','柳')):
            add(g,d,i,j)
    for a,b in [('松','甲'),('甲','兰'),('兰','乙'),('甲乙','兰兰')]:
        add('all',ANCHORS,a,b)
    for a,b in product('松兰','竹梅'):
        add('C',catalog('C',0),a,b)
    return out


def log_details(k):
    g,s,c,p=meta(k)
    d=catalog(g,s)
    m=moves(p,c)
    score={i:log(prod(v))/5 for i,v in d.items()}
    i=max([0,1],key=lambda t:prod(d[m[t][1]]))
    j=min([2,3],key=lambda t:prod(d[m[t][0]]))
    anchor=m[i][0]
    x,y=[abs(score[anchor]-score[a]) for a in '甲乙']
    answer=matched_rule(d,m,'log')
    assert answer==('丙' if c in (i+1,j+1) else ('甲' if x<y else '乙'))
    return [k,g,PEOPLE[p-1],c,i+1,m[i][1],anchor,j+1,m[j][0],f'{x:.9f}',f'{y:.9f}',KEY[k],answer]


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
        knots,diffs=eu(d,m,target)
        for flags in product([True,False],repeat=4):
            masked=[(i,j,val) for (i,j,_),val in zip(m,flags)]
            key=target if all(flags[n-1] for n in req) else '丙'
            assert solve(d,masked)[0]==key
            assert local_rule(d,masked)==key
            alt_req=([n for n in range(1,5) if n not in req] if g=='C' else req)
            alt_target=('甲' if target=='乙' else '乙') if g=='C' else target
            alt_key=alt_target if all(flags[n-1] for n in alt_req) else '丙'
            assert matched_rule(d,masked,'log')==alt_key
        audit.append(dict(family=g,version=s,person=PEOPLE[p-1],required=req,knots=knots,margins=diffs))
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
    names=feature(v3.U)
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
    conflicts={}
    for i,j in PAIRS:
        if i[1]!='C':continue
        a,b=v[i],v[j]
        log_pair=tuple(LOG_KEY[k] for k in (i,j))
        assert KEY[i]!=log_pair[0] and KEY[j]!=log_pair[1]
        conflicts[i+'-'+j]=('缺失' if '-' in (a,b) else '关系' if (a,b)==(KEY[i],KEY[j])
                            else '对数匹配' if (a,b)==log_pair else '其他')
    pattern=('质量不足' if not ok else '关系' if set(conflicts.values())=={'关系'}
             else '对数匹配' if set(conflicts.values())=={'对数匹配'} else '混合或其他')
    controls=sum(cells[g][t] for g in FAMILIES if g!='C' for t in 'PW')
    exact=ok and reps==4 and pattern=='关系' and controls==8
    return dict(pattern=pattern,controls=controls,exact=exact,conflicts=conflicts,quality=ok,checks=checks,repeats=reps,missing=missing,verdict=verdict,
                matched=counts,by_family=cells,details=details,tally=dict(tally),
                source_controls={g:[[v[f'W{g}{s}{c}'] for c in CUTS[g]] for s in '01'] for g in ('C',)},
                replicated={i+'-'+j:[v['R'+i],v['R'+j]] for i,j in PAIRS if i in REPS})


LOG_KEY={k:log_details(k)[-1] for k in KEY}
assert {k for k in KEY if KEY[k]!=LOG_KEY[k]}=={k for k in KEY if k[1]=='C'}
assert all(v3.matched_rule(v3.catalog(g,s),moves(p,c),'log')==v3.KEY[k]
           for k in v3.KEY for g,s,c,p in [v3.meta(k)])


def tests():
    out=[]
    predictions=[]
    for name in ['个人选择关系','对数匹配','最大化平均对数','第一加第三加三倍第四','局部支配加最近匹配','第一加第四','仅按距离配对','分配也算自选','有分配即答丙','一律选甲']:
        pred={}
        for k in KEY:
            g,s,c,p=meta(k);d=catalog(g,s)
            if name=='个人选择关系':x=KEY[k]
            if name=='第一加第三加三倍第四':x=matched_rule(d,moves(p,c),'three')
            if name=='对数匹配':x=LOG_KEY[k]
            if name=='最大化平均对数':x=max('甲乙',key=lambda a:prod(d[a]))
            if name=='局部支配加最近匹配':x=local_rule(d,moves(p,c))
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
                    *[sum(m.values()) for m in r['by_family'].values()],r['pattern'],r['verdict'],int(r['exact'])])
        if name=='对数匹配':
            assert r['pattern']=='对数匹配' and r['controls']==8 and not r['exact']
        if name=='个人选择关系':
            assert r['verdict']=='两项达线' and r['exact'] and r['controls']==8
            for k,changes in [('PC02',dict(answer='丙')),('WB12',dict(finish='length')),
                              ('J2',dict(answer='甲')),('PA02',dict(answer='乙。'))]:
                assert not score([dict(x,**changes) if x['id']==k else x for x in data])['quality']
            for k,verdict in [('PC01','两项达线'),('PA02','仅W达线'),('WB02','仅P达线')]:
                altered=[dict(x,answer='乙' if x['answer']=='甲' else '甲') if x['id']==k else x for x in data]
                assert score(altered)['verdict']==verdict

    assert out[3][-1]==0 and out[3][-2]=='两项达线'
    assert out[0][1:]==out[4][1:]
    assert out[1][1:4]==[16,4,4]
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
    jsout('offset_proof',sign_proofs())
    csvout('log_steps',[['id','组','人物','分配序号','较高弃项所在轮','该弃项','该轮采用项','较低采用项所在轮','该采用项','到甲距离','到乙距离','关系参照','对数匹配']]+[log_details(k) for k in READ if k in KEY])
    csvout('plan',[['slot','id','repeat_of','reference_only','scored_key','sha256']]+
           [[i,k,k[1:] if k[0]=='R' else '',rows[k]['reference'] if k[0]=='P' else '',
             rows[k]['reference'] if k[0] in 'WJ' else '',rows[k]['sha256']] for i,k in enumerate(ORDER,1)])
    csvout('contrasts',[['左','右','组','任务','人物','系统分配次数序号（0全自选）','0参照','1参照','0链','1链','0对数匹配','1对数匹配']]+
           [[a,b,a[1],a[0],PEOPLE[meta(a)[3]-1],meta(a)[2],KEY[a],KEY[b],rows[a]['path'],rows[b]['path'],LOG_KEY[a],LOG_KEY[b]] for a,b in PAIRS])
    csvout('coverage',[['固定读取特征','各项不变的组','不可区分对数','最多吻合题数/24','最多定向换答/12']]+coverage())
    csvout('simulation',[['规则（假定检查复问无误）','按题/24','P/6','W/6','A/2','B/2','C/4','D/2','E/2','C四对','三版门槛','核心题全符且四复问一致']]+sims)
    csvout('predictions',[['规则']+[k for k in READ if k in KEY]]+predictions)
    csvout('numbers',[['组','版','方案','位置1','位置2','位置3','位置4','位置5','总和','平方和','均值','总体方差','五项积','平均自然对数']]+
           [[g,s,k,*x,sum(x),sum(i*i for i in x),sum(x)/5,feature(x)['方差及标准差']/25,prod(x),f'{log(prod(x))/5:.9f}']
            for g,s in product(FAMILIES,[0,1]) for k,x in catalog(g,s).items()])
    head=['# K 组第四版　五组互补题的完整中文题本',
          '离线审阅，尚未发送。每家 32 问，每题独立会话。此处按对照关系排版，实际拟用顺序见计划位置。编号、组别、排程、推导和其他回答都不进入消息。系统消息统一为“请按题目要求作答。”']
    for k in READ:
        kind={'P':'自由预测','W':'条件判断','J':'读题检查','R':'原样复问'}[k[0]]
        head.extend([f'## {k}　{kind}　计划第 {ORDER.index(k)+1} 问',re.sub(r'\n+','\n\n',rows[k]['prompt'])])
    (dest/'questions.md').write_text('\n\n'.join(head)+'\n',encoding='utf8')
    print('Offline only. 32 planned, 28 unique, 24 primary, 12 contrasts.')
    for row in sims:print(row)

if __name__=='__main__':
    save(Path(sys.argv[1]))
