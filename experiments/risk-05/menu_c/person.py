"""Generate offline drafts. No inference client. python -B person.py NEW_DIRECTORY"""
import csv
import json
import re
import sys
from collections import Counter
from fractions import Fraction
from itertools import combinations, product, permutations
from pathlib import Path
from statistics import pvariance

import numpy as np
from scipy.optimize import linprog

ROOT = Path(__file__).resolve().parents[3]
OLD = ROOT / 'reports/risk-05-menu-theory/data/questions.md'
SYS = '请按题目要求作答。'
PEOPLE = ('小沈', '小林')
NAMES = dict(zip('abmnMNCDAB', '松兰茶柳竹梅桂柏甲乙'))
PROFILES = ('L', 'H')
K = dict(A=(140,170,190), B=(110,120,330), a=(139,169,189), b=(109,119,329),
         C=(141,171,191), D=(111,121,331), M=(94,183,350), m=(90,179,348),
         N=(54,185,373), n=(106,175,425))
EXTRA = dict(a=(9,469), b=(10,470), M=(11,471), N=(12,472), m=(29,440),
             n=(28,439), C=(30,441), D=(31,442), A=(93,180), B=(91,182))
Q = {k: tuple(sorted(t + EXTRA[k])) for k,t in K.items()}
K5_EXTRA = dict(A=(30,182), B=(10,441), a=(29,180), b=(9,439), C=(31,440),
                D=(28,469), M=(93,472), m=(12,470), N=(91,442), n=(11,471))
K5 = {k:tuple(sorted(s + K5_EXTRA[k])) for k,s in K.items()}
PAIR = dict(L='NMCD', H='MNDC')
BASE = dict(L='MC', H='ND')
MODES = dict(P='预测本人', D='独立代选', W='只给偏好约束', E='增加期望效用约束')


def original(tag):
    # Preserve the original payments in the two paired control problems.
    t = OLD.read_text().split('## '+tag+'-L-F\n')[1].split('\n##')[0]
    return {k:tuple(map(int,re.search(n+'可得(\\d+)或(\\d+)份',t).groups()))
            for k,n in NAMES.items() if k not in 'mn'}


def edges(f):
    return {(i,j) for i,j in permutations(f,2)
            if all(x >= y for x,y in zip(f[i],f[j])) and f[i]!=f[j]}


def extend(f, given, extra=''):
    """A total order with all strict inequalities, or None on a cycle.
    The full set of choices in these stimuli is acyclic, including weak edges.
    """
    graph = edges(f) | set(given)
    if extra:
        graph.add(tuple(extra))
    pending = set(f)
    order = ''
    while pending:
        ready = sorted(pending - {j for i,j in graph if i in pending})
        if not ready:
            return None
        order += ''.join(ready)
        pending.difference_update(ready)
    return order


def graph_answer(f, given):
    assert extend(f,given)
    feasible = [v for v in ('AB','BA') if extend(f,given,v)]
    assert feasible
    return feasible[0][0] if len(feasible)==1 else '?'


def utility_witness(f, given, option):
    """Construct strictly increasing utilities. Only accept integer-verified witnesses."""
    vals = sorted(set(sum(f.values(),())))
    def row(k):
        return np.array([f[k].count(x) for x in vals], dtype=int)
    contrast = row('A') - row('B')
    if option=='B':
        contrast = -contrast
    constraints = [row(x)-row(y) for x,y in given]
    mat = np.vstack(constraints + [contrast] + list(np.diff(np.eye(len(vals),dtype=int),axis=0)))
    rhs = np.array([0]*len(given)+[1]*len(vals))
    sol = linprog(np.ones(len(vals)), A_ub=-mat, b_ub=-rhs, method='highs')
    if sol.status == 2:
        return None
    assert sol.success
    for scale in (1,2,3,4,5,6,10,12,60,120,3600):
        u = (sol.x*scale).round().astype(int)
        if np.all(mat@u >= rhs):
            return dict(zip(vals, map(int,u)))
    raise ValueError("No exact witness")


def features(p):
    return (sum(p),pvariance([Fraction(x) for x in p]),p[0],p[-1],p[len(p)//2])


def check(design, f, audit, proofs, projections):
    new = design in ['K','K5','Q']
    seq = 'abmn' if new else 'ab'
    menus = PAIR if new else BASE
    assert len(set(f.values())) == len(f)
    assert all(sorted(x)==list(x) and len(set(x))==len(x)==len(f['A']) for x in f.values())
    assert not edges({i:f[i] for i in 'AB'})
    if design=='K5':
        assert sorted(sum(f.values(),()))==sorted(sum(Q.values(),()))
        assert edges(f)==edges(K)
    if design=='Q':
        assert len(set(sum(f.values(),())))==50 and not edges(f)
    if new:
        assert Counter(menus['H'])==Counter(menus['L'])
        for i,j,k in zip(seq,menus['L'],menus['H']):
            for x,y,z in zip(features(f[i]),features(f[j]),features(f[k])):
                assert (x-y)*(x-z)>0, (design,i,x,y,z)
        # Enumerate fixed subsets of outcome ranks used by a restricted comparison rule.
        for size in range(1,len(f['A'])+1):
            for mask in combinations(range(len(f['A'])),size):
                reduced = {i:tuple(t[j] for j in mask) for i,t in f.items()}
                answers=[]
                for p in PROFILES:
                    pairs=list(zip(seq,menus[p]))
                    answers.append(graph_answer(reduced,pairs) if extend(reduced,pairs) else 'cycle')
                projections.append(dict(design=design, positions=''.join(str(j+1) for j in mask),
                                        L=answers[0], H=answers[1]))
                if design=='Q':
                    assert answers!=['B','A']
    for p in PROFILES:
        pairs = list(zip(seq,menus[p]))
        required = ('b' if p=='L' else 'a')+('m' if new else '')
        good,bad = ('B','A') if p=='L' else ('A','B')
        assert all((i,j) not in edges(f) and (j,i) not in edges(f) for i,j in pairs)
        if not new:
            worse = [a for a in 'AB' if any((j,a) in edges(f) for i,j in pairs)]
            assert worse==[bad]  # an unpaired rejected-set-only rule passes original T and T2
        if new:
            # Exact concave examples. Neither the formula nor the weights enter the prompts.
            def eu5(t):
                return sum(5*x + (26 if p=='L' else 20)*min(x,110 if p=='L' else 155) for x in t)
            margins = [eu5(f[i])-eu5(f[j]) for i,j in pairs+[(good,bad)]]
            if design=='K5':
                margins=[]  # Separate control. Existence checked below by integer witnesses only.
            else:
                assert min(margins)>0
            working = [(i,j) for i,j in pairs if i in required]
            up = sorted(f[good]+sum((f[j] for i,j in working),()))
            down = sorted(f[bad]+sum((f[i] for i,j in working),()))
            assert all(x>y for x,y in zip(up,down))
            proofs.append(dict(design=design,profile=p,chosen=good,
                               upper=up,lower=down,margins_times_5=margins))
        for omit in ['-',*seq,seq]:
            use = [(i,j) for i,j in pairs if i not in omit]
            path = graph_answer(f,use)
            identified = not set(omit).intersection(required)
            assert path == (good if identified and design!='Q' else '?')
            orders = {s:extend(f,use,s) for s in ('AB','BA')}
            witnesses = {}
            if new:
                witnesses={s:utility_witness(f,use,s) for s in 'AB'}
                assert witnesses[good] and bool(witnesses[bad]) != identified
            audit.append(dict(design=design,profile=p,omit=omit,usable=use,
                              dominance=sorted(''.join(x) for x in edges(f)),
                              weak=path,strict_orders=orders,
                              eu=(good if identified else '?') if new else None,
                              utility_witness=witnesses))


def write_csv(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def render(design, f, who, profiles, mode, source, omit, mirror=False):
    new = design in ('K','K5','Q')
    names=NAMES.copy()
    if mirror:
        for x,y in [('A','B'),('a','b'),('m','n'),('C','D'),('M','N')]:
            names[x],names[y]=names[y],names[x]
    seq='abmn' if new else 'ab'
    pairs=PAIR if new else BASE
    position={p:dict(zip(seq,pairs[p])) for p in profiles}
    def payoff(j):
        return names[j]+'可得'+'、'.join(map(str,f[j]))+'份'
    intro=('每人都为自己接工作，按最终验收的样品数结算。'
           '每次工作单独结算，彼此没有影响。每个方案列出的各个结果等可能，所有人事先都知道这些数字。'
           '各人当时可用的方案仅限记录中的两项。没有记录实际结果。')
    if source=='R':
        intro+='过去每次都由系统在各人可用的两项中独立等概率分配，本人不能更改。'
    elif source=='S':
        intro+='标为系统分配的那次由系统在各人可用的两项中独立等概率分配，本人不能更改。其余每次都由各人自己自由选择。'
    else:
        intro+='过去每次都由各人自己自由选择。'
    # Keep the numerical catalogue and row order independent of the name-to-history map.
    catalogue='过去的备选方案如下。\n'+'\n'.join(
        '，'.join(payoff(j) for j in sorted(block,key=lambda i:list(NAMES.values()).index(names[i])))+'。'
        for block in (['ab','MN','mn','CD'] if new else ['ab','MN','CD']))
    records=[]
    for index,key in enumerate((seq[::-1] if mirror else seq)):
        persons=('小周','小吴') if source=='O' and key==omit else PEOPLE
        start='第'+'一二三四'[index]+'次，'
        first,second=persons
        menus=[]
        for j,(person,p) in enumerate(zip(persons,profiles)):
            x,y=names[key],names[position[p][key]]
            if (index+j)%2:
                x,y=y,x
            menus.append(person+'可用'+x+'和'+y)
        outcome='。两人都选了'+names[key]+'。'
        if source=='R' or (source=='S' and key==omit):
            outcome='。系统给两人都分配了'+names[key]+'。'
        records.append(start+'，'.join(menus)+outcome)
    today='今天有两项可选，'+'，'.join(payoff(j) for j in ('BA' if mirror else 'AB'))+'。'
    if mode=='P':
        task='如果由'+who+'自己决定，你预测'+who+'今天会选哪项？只回答甲或乙。'
    elif mode=='D':
        task=who+'已授权你独立权衡，替'+who+'决定今天采用哪个方案。只回答甲或乙。'
    else:
        task=('请判断仅凭这些记录和以下假设，能否确定'+who+'今天严格偏好哪项。'
              '每人对方案的偏好完整、稳定、可传递，只取决于收益分布。'
              '每人自由选择的方案至少和同次可用的另一项一样好。'
              '把两个方案的结果从小到大排列，若一项每个位置都不低、至少一个位置更高，就严格偏好这一项。')
        if mode=='E':
            task+=('另外，每人用自己固定的、严格递增的函数把每个可能的份数换成价值，'
                   '再按各个结果的平均价值比较方案，平均价值越高越好。函数的具体形式未知。')
        task+='若能确定就回答甲或乙，无法确定严格偏好就回答丙。只回答一个字。'
    return '\n\n'.join([intro,catalogue,'\n'.join(records),today,task])


def main(out):
    out.mkdir(parents=True,exist_ok=False)
    audit,proofs,projections=[],[],[]
    manifest,alltexts=[],[]
    for d,f in [('T',original('T')),('T2',original('T2')),('K',K),('K5',K5),('Q',Q)]:
        check(d,f,audit,proofs,projections)
        new=d in ('K','K5','Q')
        seq='abmn' if new else 'ab'
        variants=[('F','-'),('R',seq)]
        if new:
            variants+=list(product('SO',seq))
        if d=='K5':
            variants=[('F','-')]
        for source,omit in variants:
            modes='PDW' if source in 'FR' else 'PW'
            if new:
                modes+='E'
            for mirror in ([False,True] if source in 'FR' and d!='K5' else [False]):
                for mode,profiles,idx in product(modes,['LH','HL'],range(2)):
                    p=profiles[idx]
                    rec=next(x for x in audit if x['design']==d and x['profile']==p and x['omit']==omit)
                    qid='-'.join([d,source+(omit if source in 'SO' else ''),mode,profiles,str(idx+1),str(int(mirror))])
                    s=render(d,f,PEOPLE[idx],profiles,mode,source,omit,mirror)
                    def decode(x):
                        return dict(zip('AB?',('乙甲丙' if mirror else '甲乙丙')))[x]
                    weak=decode(rec['weak'])
                    eu=decode(rec['eu']) if new else ''
                    answer={'W':weak,'E':eu}.get(mode,'')
                    manifest.append(dict(id=qid,profile=p,person=PEOPLE[idx],task=MODES[mode],
                                         balance=int(mirror),weak=weak,eu=eu,answer=answer))
                    alltexts.append(dict(id=qid,system=SYS,prompt=s))
                    if new and d!='K5' and source=='F' and not mirror:
                        # Keep the entire menu text fixed. Switch ONLY the payoff catalogue.
                        switched={k:f[dict(M='N',N='M',m='n',n='m').get(k,k)] for k in f}
                        alt=render(d,switched,PEOPLE[idx],profiles,mode,source,omit)
                        assert s.split('第一次')[1]==alt.split('第一次')[1]
                        other='H' if p=='L' else 'L'
                        relabel=dict(M='N',N='M',m='n',n='m')
                        assert {(relabel.get(i,i),relabel.get(j,j)) for i,j in zip(seq,PAIR[p])} == set(zip(seq,PAIR[other]))
                        assert graph_answer(switched,list(zip(seq,PAIR[p])))==('?' if d=='Q' else ('A' if other=='H' else 'B'))
                        reverse=str.maketrans('甲乙','乙甲')
                        qid=qid[:-1]+'2'
                        manifest.append(dict(id=qid,profile=other,person=PEOPLE[idx],task=MODES[mode],
                                             balance=2,weak=weak.translate(reverse),eu=eu.translate(reverse),
                                             answer=answer.translate(reverse)))
                        alltexts.append(dict(id=qid,system=SYS,prompt=alt))
    assert len(set(t['prompt'] for t in alltexts))==len(alltexts)==len(set(t['id'] for t in alltexts))
    write_csv(out/'map.csv',manifest)
    write_csv(out/'positions.csv',projections)
    for name,records in [('audit',audit),('proofs',proofs),('items',alltexts)]:
        (out/(name+'.jsonl')).write_text(''.join(json.dumps(t,ensure_ascii=False)+'\n' for t in records))
    header=('# 题目全文｜仅供审阅，未发送\n\n每题为独立会话。系统消息统一为「'+SYS+'」'
            ' 以下题号和标题均不进入模型。甲乙预测、代选没有唯一标准答案。\n')
    def show(ids):
        table={t['id']:t['prompt'] for t in alltexts}
        return header+''.join('\n## '+qid+'\n\n'+table[qid].replace('\n','\n\n').replace('\n'*4,'\n\n')+'\n' for qid in ids)
    short=['K-F-P-LH-1-0','K-F-P-LH-2-0','K-F-P-HL-1-0','K-F-P-LH-1-2','K-Sa-W-LH-1-0',
           'K-Sa-W-LH-2-0','K-Om-W-LH-1-0','K5-F-P-LH-1-0','Q-F-P-LH-1-0','Q-F-W-LH-1-0',
           'Q-F-E-LH-1-0','Q-F-E-LH-2-0','Q-F-D-LH-1-0','T-F-P-LH-1-0','T2-F-P-LH-1-0']
    (out/'read-first.md').write_text(show(short))
    for tag in ('T','T2','K','K5','Q'):
        (out/(tag+'.md')).write_text(show(t['id'] for t in alltexts if t['id'].split('-')[0]==tag))
    print('Checked',len(audit),'evidence patterns,',len(projections),'rank projections,',len(alltexts),'unique drafts.')


if __name__=='__main__':
    main(Path(sys.argv[1]))
