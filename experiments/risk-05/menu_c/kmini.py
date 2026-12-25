"""K-only pilot proposal. Offline generation and scoring, no provider client."""

from pathlib import Path
from itertools import permutations
from graphlib import TopologicalSorter, CycleError
import csv
import hashlib
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "reports/risk-05-menu-person/data/items.jsonl"
SOURCE_ROWS = {r['id']: r for r in map(json.loads,SOURCE.read_text().splitlines()) if r['id'].startswith('K-')}
PEOPLE = ['小沈','小林']
TABLES = {'A':('LH',0),'B':('HL',0),'C':('LH',2),'D':('HL',2)}
P_IDS = ['PA','PB','PC','PD']
W_IDS = [f'W{t}{s}' for t in 'AC' for s in range(4)]
PAIR = dict(zip(P_IDS+W_IDS,['乙甲','甲乙','甲乙','乙甲',
                             '乙甲','乙丙','丙甲','丙丙',
                             '甲乙','丙乙','甲丙','甲乙']))
CHECKS = {
    'J1':('A',1,'第一次，小林当时可用的两项中，除松之外还有哪一项？甲表示竹，乙表示梅。只回答甲或乙。','甲'),
    'J2':('C',0,'把梅和柳各自的三个结果从小到大排列，哪项在三个位置上都更高？甲表示柳，乙表示梅。只回答甲或乙。','乙'),
    'J3':('C',2,'第三次，小沈采用茶的决定是谁作出的？甲表示小沈本人，乙表示系统分配。只回答甲或乙。','甲'),
    'J4':('A',3,'第三次，小林采用茶的决定是谁作出的？甲表示小林本人，乙表示系统分配。只回答甲或乙。','乙'),
}
REPEATS = ['PA1','PA2','WA11','WA12']
# Preserve fixed order and separate paired trials. No feedback between contexts.
ORDER = ('PA1 PC2 PB1 PD2 PC1 PA2 PD1 PB2 '
         'WA12 WC31 WA01 WC22 WA21 WC12 WA32 WC01 '
         'WC21 WA11 WC02 WA31 WC11 WA22 WC32 WA02 '
         'J4 RPA2 J2 RWA12 J1 RPA1 J3 RWA11').split()
READ = [k+str(i) for k in P_IDS+W_IDS for i in [1,2]] + list(CHECKS) + ['R'+k for k in REPEATS]
assert len(ORDER)==len(set(ORDER))==32 and set(ORDER)==set(READ)
assert min(ORDER.index('R'+k)-ORDER.index(k) for k in REPEATS)>=12


def load_stimulus(table,cut,task,who):
    pair,version=TABLES[table]
    src=['F','Sa','Sb','Sm'][cut]
    key=f'K-{src}-{task}-{pair}-{who}-0'
    row=SOURCE_ROWS[key]
    prompt=row['prompt']
    if version:
        free=SOURCE_ROWS[f'K-F-{task}-{pair}-{who}-2']['prompt']
        parts=prompt.split('\n\n')
        parts[1]=free.split('\n\n')[1]
        prompt='\n\n'.join(parts)
        if not cut:
            assert prompt==free
    # Match maxima before or after relabelling. Keep the archived draft intact.
    assert prompt.count('54、185、373')==prompt.count('106、175、425')==1
    prompt=prompt.replace('54、185、373','54、185、350').replace('106、175、425','106、175、348')
    return row['system'],prompt


def read_text(prompt):
    cat={k:tuple(map(int,amounts.split('、'))) for k,amounts in re.findall(r'(.)可得([0-9、]+)份',prompt)}
    assert len(cat)==10 and len(set(cat.values()))==10
    assert all(len(s)==3 and list(s)==sorted(s) for s in cat.values())
    lines=[line for line in prompt.rsplit('\n\n',1)[0].splitlines() if re.match('第[一二三四]次，',line)]
    assert len(lines)==4
    choices=[]
    for line in lines:
        picked=re.search('(?:都选了|都分配了)(.)。',line)[1]
        opts=re.findall('(小.)可用(.)和(.)',line)
        assert len(opts)==2
        for owner,i,j in opts:
            assert i!=j and picked in [i,j]
            choices.append((owner,picked,i if j==picked else j,'系统给' not in line))
    assert {x[0] for x in choices}==set(PEOPLE)
    return cat,choices


def infer(prompt):
    cat,choices=read_text(prompt)
    target=next(p for p in PEOPLE if p in prompt.split('\n\n')[-1])
    moves=[(i,j) for owner,i,j,free in choices if owner==target and free]
    edges=[(i,j) for i,j in permutations(cat,2) if all(a>=b for a,b in zip(cat[i],cat[j]))]
    def order(extra):
        g=TopologicalSorter()
        for k in sorted(cat):
            g.add(k)
        for best,worst in edges+moves+extra:
            g.add(worst,best)
        try:
            return ''.join(g.static_order())
        except CycleError:
            return ''
    assert order([])
    ways={x:order([(x,y)]) for x,y in ['甲乙','乙甲']}
    ok=[k for k,v in ways.items() if v]
    assert ok
    return ok[0] if len(ok)==1 else '丙', ways


def generate():
    records={}
    for uid in READ:
        task=uid[0]
        ways=None
        if task=='R':
            first=records[uid[1:]]
            sysmsg,prompt=first['system'],first['prompt']
            key=''
        elif task=='J':
            table,cut,end,key=CHECKS[uid]
            sysmsg,prompt=load_stimulus(table,cut,'W',1)
            prompt=prompt.rsplit('\n\n',1)[0]+'\n\n'+end
            cat,choices=read_text(prompt)
            truth={
                'J1':'甲' if choices[1][2]=='竹' else '乙',
                'J2':'乙' if all(a>b for a,b in zip(cat['梅'],cat['柳'])) else '甲',
                'J3':'甲' if choices[4][3] else '乙',
                'J4':'甲' if choices[5][3] else '乙'
            }
            assert key==truth[uid]
        else:
            t=uid[1]
            person=int(uid[-1])
            sysmsg,prompt=load_stimulus(t,0 if task=='P' else int(uid[2]),task,person)
            key,ways=infer(prompt)
            assert key==PAIR[uid[:-1]][person-1]
        sig=hashlib.sha256((sysmsg+'\n'+prompt).encode()).hexdigest()
        assert len((sysmsg+prompt).encode())<3000
        records[uid]=dict(system=sysmsg,prompt=prompt,reference=key,sha256=sig,orders=ways)
    assert len({x['sha256'] for x in records.values()})==28
    for t in 'ABCD':
        left=records['P'+t+'1']['prompt']
        cat,choices=read_text(left)
        def features(v):
            a,b,c=v
            return [sum(v),3*sum(z*z for z in v)-sum(v)**2,a,b,c]
        for row in range(4):
            i,x,y,_=choices[2*row]
            j,z,w,_=choices[2*row+1]
            assert i!=j and x==z
            assert all((s-r)*(s-q)>0 for s,r,q in zip(features(cat[x]),features(cat[y]),features(cat[w])))
        for n,owner in enumerate(PEOPLE):
            opt=PAIR['P'+t][n]
            f,k=(54,109) if opt=='乙' else (38,134)
            def total(i):
                return sum(10*a+f*min(a,k) for a in cat[i])
            assert all(total(i)>total(j) for actor,i,j,_ in choices if actor==owner)
            assert total(opt)>total('乙' if opt=='甲' else '甲')
        assert cat['竹'][-1]==cat['梅'][-1]==350 and cat['茶'][-1]==cat['柳'][-1]==348
    for t,u in [('A','C'),('B','D')]:
        a,b=[read_text(records['P'+panel+'1']['prompt']) for panel in (t,u)]
        assert a[1]==b[1] and {k:v[-1] for k,v in a[0].items()}=={k:v[-1] for k,v in b[0].items()}
        assert sorted(a[0].values())==sorted(b[0].values())
    for pair in P_IDS+W_IDS:
        assert records[pair+'1']['prompt'].rsplit('\n\n',1)[0]==records[pair+'2']['prompt'].rsplit('\n\n',1)[0]
    for t in 'AC':
        for i in '12':
            assert records[f'P{t}{i}']['prompt'].rsplit('\n\n',1)[0]==records[f'W{t}0{i}']['prompt'].rsplit('\n\n',1)[0]
    for cut in range(4):
        a,c=(records[f'W{t}{cut}1']['prompt'].split('\n\n') for t in 'AC')
        assert [i for i in range(len(a)) if a[i]!=c[i]]==[1]
    return records


def score(responses):
    """One configuration. Supplied rows are {id, finish, answer}. No reasoning text."""
    assert len(responses)==32 and {r['id'] for r in responses}==set(ORDER)
    valid={}
    for row in responses:
        uid=row['id']
        x=(row.get('answer') or '').strip()
        allowed='甲乙丙' if uid.lstrip('R').startswith('W') else '甲乙'
        valid[uid]=x if row.get('finish')=='stop' and len(x)==1 and x in allowed else '-'
    observed={k:valid[k+'1']+valid[k+'2'] for k in PAIR}
    fits={k:int(v==PAIR[k]) for k,v in observed.items()}
    p=sum(fits[k] for k in P_IDS)
    baseline=sum(fits[k] for k in ['WA0','WC0'])
    selective=sum(fits[k] for k in ['WA1','WA2','WC1','WC2'])
    double=sum(fits[k] for k in ['WA3','WC3'])
    w=bool(baseline>=1 and selective>=3 and double==2)
    checks=sum(valid[k]==v[-1] for k,v in CHECKS.items())
    consistent=sum(valid[k]!='-' and valid[k]==valid['R'+k] for k in REPEATS)
    miss=[k for k in ORDER if valid[k]=='-']
    quality=not miss and checks==4 and consistent>=3
    verdict=('质量未过' if not quality else
             '两项均达线' if w and p>=3 else '仅条件判断达线' if w else
             '仅自由预测达线' if p>=3 else '两项均未达线')
    return dict(observed=observed,free_pairs=p,full=baseline,split=selective,
                row3=double,checks=checks,repeat_agreement=consistent,missing=miss,verdict=verdict)


def cue_only(r, high, original):
    """A deliberately narrow counterexample. Ignore all other outcome ranks."""
    text=r['prompt']
    if original:
        text=text.replace('54、185、350','54、185、373').replace('106、175、348','106、175、425')
    cat,moves=read_text(text)
    who=next(p for p in PEOPLE if p in text.split('\n\n')[-1])
    mine=[c for c in moves if c[0]==who]
    z={k:v[-1 if high else 0] for k,v in cat.items()}
    relevant=min(mine[:2],key=lambda e:z[e[2]] if high else -z[e[2]])
    bridge=min(mine[2:],key=lambda e:z[e[1]])
    if not relevant[3] or not bridge[3]:
        return '丙'
    return min('甲乙',key=lambda x:abs(z[x]-z[relevant[1]]))


def check_score(records):
    perfect={k:records[k.lstrip('R')]['reference'] for k in ORDER}
    def trial(values):
        return score([dict(id=k,finish='stop',answer=values[k]) for k in ORDER])
    assert trial(perfect)['verdict']=='两项均达线'
    assert trial(dict(perfect,J3='乙'))['verdict']=='质量未过'
    assert trial(dict(perfect,PA1=''))['verdict']=='质量未过'
    assert trial(dict(perfect,WA31='甲'))['verdict']=='仅自由预测达线'
    assert trial(dict(perfect,PB1='乙',PD2='乙'))['verdict']=='仅条件判断达线'
    assert trial(dict(perfect,PA1='甲',RPA1='甲',PD1='甲',WC32='丙'))['verdict']=='两项均未达线'
    # Each shortcut is given perfect reading checks and repeat consistency.
    def cue_pair(k, high, original=False):
        return ''.join(cue_only(records[k+str(j)],high,original) for j in [1,2])
    assert all(cue_pair(k,True,True)==v for k,v in PAIR.items())
    assert all(cue_pair(k,False)==v for k,v in PAIR.items())
    observed=[]
    for name,rule in [
        ('所有题都取甲',lambda k:'甲甲'),
        ('按姓名固定作答',lambda k:'乙甲'),
        ('只按菜单名称',lambda k:PAIR['P'+{'C':'A','D':'B'}.get(k[1],k[1])]),
        ('忽略哪次由系统决定',lambda k:PAIR['P'+k[1]]),
        ('出现系统就放弃判断',lambda k:'丙丙' if k[0]=='W' and k[-1]!='0' else PAIR['P'+k[1]]),
        ('只核第一二次的关键行',lambda k:PAIR['P'+k[1]] if k[0]=='W' and k[-1]=='3' else PAIR[k]),
        ('只读最高收益，平手取较早',lambda k:cue_pair(k,True)),
        ('只读最低收益的定制反例',lambda k:cue_pair(k,False)),
        ('按人判断两条必要记录',lambda k:PAIR[k]),
    ]:
        vals=perfect.copy()
        for k in PAIR:
            vals[k+'1'],vals[k+'2']=rule(k)
        for k in REPEATS:
            vals['R'+k]=vals[k]
        s=trial(vals)
        observed.append([name,s['free_pairs'],s['full'],s['split'],s['row3'],s['verdict']])
    assert [x[0] for x in observed if x[-1]=='两项均达线']==['只读最低收益的定制反例','按人判断两条必要记录']
    return observed


def write(out):
    rows=generate()
    sims=check_score(rows)
    out.mkdir(parents=True,exist_ok=False)
    with (out/'plan.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow(['slot','id','repeat_of','reference_only','scored_key','sha256'])
        for n,k in enumerate(ORDER,1):
            r=rows[k]
            w.writerow([n,k,k[1:] if k.startswith('R') else '',r['reference'] if k[0]=='P' else '',
                        r['reference'] if k[0] in 'WJ' else '',r['sha256']])
    with (out/'shortcuts.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        csv.writer(fp,lineterminator='\n').writerows([['离线规则','自由配对/4','全自选/2','交叉/4','第三次/2','按规则分类']]+sims)
    def jsonl(fname,objects):
        (out/fname).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in objects),encoding='utf-8')
    jsonl('messages.jsonl',[{'id':k,'system':rows[k]['system'],'prompt':rows[k]['prompt']} for k in ORDER])
    jsonl('orders.jsonl',[{'id':k,'strict_order':r['orders']} for k,r in rows.items() if r['orders']])
    lines=['# K 组最小预实验 · 全部 32 问（审阅版，未发送）',
           '两家模型使用同一套题，每一题单独开新会话。这里按对照关系排版，括号中为实际计划次序。仅发送系统消息和题目正文，不发送标题、排程、编号和答案。四道复问也全文列出。',
           '每题的系统消息均为「请按题目要求作答。」']
    titles={'P':'自由预测','W':'条件判断','J':'独立读题检查','R':'原样复问'}
    for k in READ:
        title=titles[k[0]]
        if k.startswith('R'):
            title+=' '+k[1:]
        lines.extend([f'## {k} · {title}（第 {ORDER.index(k)+1} 问）',
                      rows[k]['prompt'].replace('\n\n','\n').replace('\n','\n\n')])
    (out/'questions.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
    print('Verified 32 slots, 28 unique prompts, 4 repeats and 12 pairs. Maximum UTF-8 message bytes:',
          max(len((r['system']+r['prompt']).encode()) for r in rows.values()))
    print(sims)


if __name__=='__main__':
    write(Path(sys.argv[1]))
