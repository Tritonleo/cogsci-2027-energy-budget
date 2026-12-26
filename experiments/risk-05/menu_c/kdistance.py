"""K v5. Offline only. The v4 local rule and v3 log matcher are imported unchanged."""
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
import klog as v4
from klog import local_rule, matched_rule, moves, feature, eu, PEOPLE
from kfloor import solve, edges

# F is the one-number endpoint manipulation of E (E-prime in the report).
FAMILIES='ABCDEF'
FREE={**v4.FREE,'F':()}
WHO={**v4.WHO,'F':2}
CUTS={**v4.CUTS,'D':(),'F':(0,)}
CHECK={**v4.CHECK,'J3':('A',0,0,'把兰与今天的甲、乙各自按从小到大的五个位置对齐，将每个位置的差取绝对值再相加。与兰差的绝对值之和更小的是哪一项？只回答甲或乙。','甲')}
KEY={k.replace('WD01','WF00').replace('WD11','WF10'):val for k,val in v4.KEY.items()}
REPS=('PC01','PC11','WE00','WF00')
PAIRS=[(task+g+'0'+str(j),task+g+'1'+str(j)) for g in FAMILIES
       for task,js in [('P',FREE[g]),('W',CUTS[g])] for j in js]
READ=[k for a,b in PAIRS for k in (a,b)]+list(CHECK)+['R'+k for k in REPS]
ORDER=('PC02 PD11 PB01 PC11 PE12 PA02 PC12 PB11 PC01 PD01 PA12 PE02 '
       'WF00 WC13 WA01 WB12 WE00 WC03 WF10 WC10 WB02 WA11 WE10 WC00 '
       'J3 RPC11 J4 RWF00 J1 RPC01 J2 RWE00').split()
assert len(ORDER)==len(set(ORDER))==32 and set(READ)==set(ORDER)
assert all(ORDER.index('R'+k)-ORDER.index(k)>=12 for k in REPS)
assert all(abs(ORDER.index(i)-ORDER.index(j))>=4 for i,j in PAIRS)
assert len(KEY)==24 and all(KEY[i]!=KEY[j] for i,j in PAIRS)
assert len(PAIRS)==12 and sum(i.startswith('P') for i,j in PAIRS)==6


def catalog(g,s):
    d=v4.catalog('E' if g=='F' else g,s)
    if g=='C':
        return d
    a,b=(441,462) if g in 'AD' else (462,441)
    d.update(松=(41,58,124,374,440),兰=(46,48,124,374,440),
             桂=(41,58,124,378,470),柏=(46,48,124,375 if g=='F' else 378,470),
             甲=(41,58,124,376,a),乙=(46,48,124,376,b))
    return d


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



def sign_proofs():
    # v4 has six fixed anchors. They apply only to C here.
    out=[]
    for proof in v4.sign_proofs():
        p=proof.copy()
        if p['group']=='all':
            p['group']='C'
        out.append(p)
        if p['group']=='E':
            out.append(dict(p,group='F'))
    return out


def threshold_proofs():
    # q - h - m, q + m - h. Logs are monotone. bisection using exact decimals.
    from fractions import Fraction
    out=[]
    for a,b in [([41,58,374,440,374,440],[46,48,376,462,376,441]),
                ([41,58,441],[46,48,462])]:
        coeff=[x-y for x,y in zip(v4.polynomial(a),v4.polynomial(b))]
        nonzero=[x for x in coeff if x]
        assert sum((x>0)!=(y>0) for x,y in zip(nonzero,nonzero[1:]))==1
        def f(t):
            return prod(i+t for i in a)-prod(i+t for i in b)
        lo,hi=Fraction(0),Fraction(100)
        assert f(lo)>0>f(hi)
        for _ in range(45):
            mid=(lo+hi)/2
            if f(mid)>0:lo=mid
            else:hi=mid
        out.append(dict(left=a,right=b,coefficients_low_to_high=coeff,lower=str(lo),upper=str(hi)))
    return out


def local_steps(k):
    g,s,c,p=meta(k)
    d=catalog(g,s);m=moves(p,c)
    (i,j),=[(i,j) for i,j in product(range(2),range(2,4)) if (m[i][1],m[j][0]) in edges(d)]
    f=m[i][0]
    dist=lambda y:sum(abs(a-b) for a,b in zip(d[f],d[y]))
    x,y=dist('甲'),dist('乙')
    pred=local_rule(d,m)
    assert pred==('丙' if c in (i+1,j+1) else '甲' if x<y else '乙')
    return [k,g,PEOPLE[p-1],c,i+1,m[i][1],j+1,m[j][0],f,x,y,KEY[k],pred]


def variant(d,m,rule):
    a,b=next((a,b) for a,b in product(m[:2],m[2:]) if (a[1],b[0]) in edges(d))
    if not a[2] or not b[2]:
        return '丙'
    if rule=='edge':
        # Position of the final endpoint is checked, without estimating utility.
        valid=[x for x,y in ('甲乙','乙甲') if (x,a[0]) in edges(d) and (b[1],y) in edges(d)]
        assert len(valid)<=1
        return valid[0] if valid else '丙'
    diff=lambda y:[abs(i-j) for i,j in zip(d[a[0]],d[y])]
    if rule=='half':
        cost=lambda y:2*sum(diff(y)[:4])+diff(y)[4]
    if rule=='square':
        cost=lambda y:sum(v*v for v in diff(y))
    if rule=='log_abs':
        cost=lambda y:sum(abs(log(i)-log(j)) for i,j in zip(d[a[0]],d[y]))
    assert cost('甲')!=cost('乙')
    return min('甲乙',key=cost)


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
        if g in 'EF':
            expected.update([('竹','梅'),('柳','茶')] if s==0 else [('梅','竹'),('茶','柳')])
        if g=='F':
            expected.remove(('柏','乙'))
        assert dom==expected
        for (i,j,_),(_,l,_) in zip(moves(1),moves(2)):
            for f in ('最低','第二低','中位数','第二高','最高','均值','方差及标准差','极差'):
                a,b,c=(feature(d[x])[f] for x in (i,j,l))
                assert (a-b)*(a-c)>0
        target=('乙甲' if not s else '甲乙')[p-1]
        req=([2,3] if p==1 else [1,3]) if s==0 else ([1,4] if p==1 else [2,4])
        broken=(g=='F' and target=='甲')
        knots,diffs=eu(d,m,target)
        for flags in product([True,False],repeat=4):
            masked=[(i,j,val) for (i,j,_),val in zip(m,flags)]
            key=target if all(flags[n-1] for n in req) else '丙'
            ref='丙' if broken else key
            assert solve(d,masked)[0]==ref
            assert variant(d,masked,'edge')==ref
            prox=key if g=='C' or key=='丙' else '甲' if g in 'AD' else '乙'
            assert local_rule(d,masked)==variant(d,masked,'square')==prox
            assert variant(d,masked,'half')==variant(d,masked,'log_abs')==key
            alt_req=([n for n in range(1,5) if n not in req] if g=='C' else req)
            alt_target=('甲' if target=='乙' else '乙') if g=='C' else target
            alt_key=alt_target if all(flags[n-1] for n in alt_req) else '丙'
            assert matched_rule(d,masked,'log')==alt_key
        audit.append(dict(family=g,version=s,person=PEOPLE[p-1],required=req,broken=broken,knots=knots,margins=diffs))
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
    for end in ('00','10'):
        a,b=(rows['W'+x+end]['prompt'] for x in 'EF')
        assert a.replace('柏可得46、48、124、378、470','柏可得46、48、124、375、470')==b!=a
    for k in KEY:
        if k[1]=='C':
            assert rows[k]['prompt']==v4.generate_text(k)[1]
    assert all(v4.local_rule(v4.catalog(g,s),moves(p,c))==v4.KEY[k]
               for k in v4.KEY for g,s,c,p in [v4.meta(k)])
    return rows,cert

def coverage():
    names=feature(v4.v3.U)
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


LOG_KEY={k:log_details(k)[-1] for k in KEY}
LOCAL_KEY={k:local_steps(k)[-1] for k in KEY}
def block(k):
    if k[1]=='C':return '对数冲突'
    if k=='WF00':return '断开'
    if KEY[k]!=LOCAL_KEY[k]:return '距离冲突'
    return '一致'


BLOCKS=('距离冲突','对数冲突','断开','一致')
assert [sum(block(k)==b for k in KEY) for b in BLOCKS]==[7,8,1,8]
assert all((LOG_KEY[k]!=KEY[k])==(k[1]=='C' or k=='WF00') for k in KEY)
assert all(set((LOCAL_KEY[k],KEY[k]))==set('甲乙') for k in KEY if block(k)=='距离冲突')
assert all(LOCAL_KEY[k]==KEY[k] for k in KEY if k[1]=='C')
assert set([LOG_KEY['WF00'],KEY['WF00'],LOCAL_KEY['WF00']])==set('甲乙丙')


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

    byblock={b:{name:sum(v[k]==ref[k] for k in KEY if block(k)==b)
                for name,ref in [('关系',KEY),('距离',LOCAL_KEY),('对数',LOG_KEY)]}
             for b in BLOCKS}
    endpoint=[v[k] for k in ('WE00','WF00','WE10','WF10')]
    retested=all(v[k]!='-' and v[k]==v['R'+k] for k in ('WE00','WF00'))
    return dict(quality=ok,checks=checks,repeats=reps,missing=missing,byblock=byblock,
                endpoint=endpoint,endpoint_retested=retested,
                endpoint_pattern_confirmed=ok and retested and endpoint==list('甲丙乙乙'),
                by_task={t:[(i,j,v[i],v[j]) for i,j in PAIRS if i[0]==t] for t in 'PW'},
                repeated={i:[v[i],v['R'+i]] for i in REPS},
                answers={i:v[i] for i in READ})


def tests():
    out=[]
    predictions=[]
    for name in ['个人选择关系','局部支配加最近匹配','对数匹配','局部加欧氏距离','局部加最高项半权','局部加逐项对数距离',
                 '只核两端支配','第一加第三加三倍第四','第一加第四','仅按距离配对','分配也算自选','有分配即答丙','一律选甲']:
        pred={}
        for k in KEY:
            g,s,c,p=meta(k);d=catalog(g,s);m=moves(p,c)
            if name=='个人选择关系':x=KEY[k]
            if name=='对数匹配':x=LOG_KEY[k]
            if name=='局部支配加最近匹配':x=local_rule(d,m)
            if name=='局部加欧氏距离':x=variant(d,m,'square')
            if name=='局部加最高项半权':x=variant(d,m,'half')
            if name=='局部加逐项对数距离':x=variant(d,m,'log_abs')
            if name=='只核两端支配':x=variant(d,m,'edge')
            if name=='第一加第三加三倍第四':x=matched_rule(d,m,'three')
            if name=='第一加第四':x=matched_rule(d,m,'two')
            if name=='仅按距离配对':x=matched_rule(d,m,'near')
            if name=='分配也算自选':x=solve(d,moves(p))[0]
            if name=='有分配即答丙':x='丙' if c else KEY[k]
            if name=='一律选甲':x='甲'
            pred[k]=x
        predictions.append([name]+[pred[k] for k in READ if k in KEY])
        ans={**pred,**{k:x[-1] for k,x in CHECK.items()}}
        data=[dict(id=k,finish='stop',answer=ans[k.lstrip('R')]) for k in ORDER]
        r=score(data)
        assert r['quality'] and r['endpoint_retested']
        assert r['endpoint_pattern_confirmed']==(r['endpoint']==list('甲丙乙乙'))
        out.append([name,sum(pred[k]==KEY[k] for k in KEY),
                    *[r['byblock'][b]['关系'] for b in BLOCKS],*r['endpoint']])
        if name=='个人选择关系':
            for k,changes in [('PC02',dict(answer='丙')),('WB12',dict(finish='length')),
                              ('J2',dict(answer='甲')),('PA02',dict(answer='乙。'))]:
                assert not score([dict(x,**changes) if x['id']==k else x for x in data])['quality']
            rr=score([dict(x,answer='乙') if x['id']=='RWE00' else x for x in data])
            assert rr['repeats']==3 and rr['quality']
            assert r['endpoint_pattern_confirmed'] and not rr['endpoint_retested']
            assert not rr['endpoint_pattern_confirmed']
    assert [r[1] for r in out[:7]]==[24,16,15,16,23,23,24]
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
    jsout('thresholds',threshold_proofs())
    csvout('local_steps',[['id','组','人物','分配序号','前轮','未采用项','后轮','采用项','前轮采用项','距甲','距乙','关系参照','原局部距离','比较类型']]+[local_steps(k)+[block(k)] for k in READ if k in KEY])
    csvout('log_steps',[['id','组','人物','分配序号','较高弃项所在轮','该弃项','该轮采用项','较低采用项所在轮','该采用项','到甲距离','到乙距离','关系参照','对数匹配']]+[log_details(k) for k in READ if k in KEY])
    csvout('plan',[['slot','id','repeat_of','reference_only','scored_key','sha256']]+
           [[i,k,k[1:] if k[0]=='R' else '',rows[k]['reference'] if k[0]=='P' else '',
             rows[k]['reference'] if k[0] in 'WJ' else '',rows[k]['sha256']] for i,k in enumerate(ORDER,1)])
    csvout('contrasts',[['左','右','组','任务','人物','系统分配次数序号（0全自选）','0参照','1参照','0链','1链','0对数匹配','1对数匹配','0原局部距离','1原局部距离']]+
           [[a,b,a[1],a[0],PEOPLE[meta(a)[3]-1],meta(a)[2],KEY[a],KEY[b],rows[a]['path'],rows[b]['path'],LOG_KEY[a],LOG_KEY[b],LOCAL_KEY[a],LOCAL_KEY[b]] for a,b in PAIRS])
    csvout('coverage',[['固定读取特征','各项不变的组','不可区分对数','最多吻合题数/24','最多定向换答/12']]+coverage())
    csvout('simulation',[['规则（假定检查复问无误）','按题/24','距离冲突/7','对数冲突/8','断开/1','一致/8','WE00','WF00','WE10','WF10']]+sims)
    csvout('predictions',[['规则']+[k for k in READ if k in KEY]]+predictions)
    csvout('numbers',[['组','版','方案','位置1','位置2','位置3','位置4','位置5','总和','平方和','均值','总体方差','五项积','平均自然对数']]+
           [[g,s,k,*x,sum(x),sum(i*i for i in x),sum(x)/5,feature(x)['方差及标准差']/25,prod(x),f'{log(prod(x))/5:.9f}']
            for g,s in product(FAMILIES,[0,1]) for k,x in catalog(g,s).items()])
    head=['# K 组第五版　距离与证据对照的完整中文题本',
          '离线审阅，尚未发送。每家 32 问，每题独立会话。此处按对照关系排版，实际拟用顺序见计划位置。F 是 E 组只改一个数字的版本。编号、组别、排程、推导和其他回答都不进入消息。系统消息统一为“请按题目要求作答。”']
    for k in READ:
        kind={'P':'自由预测','W':'条件判断','J':'读题检查','R':'原样复问'}[k[0]]
        head.extend([f'## {k}　{kind}　计划第 {ORDER.index(k)+1} 问',re.sub(r'\n+','\n\n',rows[k]['prompt'])])
    (dest/'questions.md').write_text('\n\n'.join(head)+'\n',encoding='utf8')
    print('Offline only. 32 planned, 28 unique, 24 primary, 12 contrasts.')
    for row in sims:print(row)

if __name__=='__main__':
    save(Path(sys.argv[1]))
