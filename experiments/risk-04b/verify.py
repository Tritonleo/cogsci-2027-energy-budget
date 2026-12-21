"""Parse the generated Chinese as a second check, including the retest subset."""
from collections import Counter
from itertools import combinations, product
from fractions import Fraction as Q
from design import ITEMS, build, prev, serial, sha
import json, re

def history(lines):
    who=re.search(r'此前有两晚，(小[周林])',lines[0])[1]
    assert '机会各半' in lines[0]
    ch=[]; alt=[]; orders=[]; picks=[]
    for j in [1,2]:
        ls=lines[j]
        assert ls.startswith('第'+'一二'[j-1]+'晚，')
        opts=re.findall(r'(.)少运行(\d+)或(\d+)分钟',ls)
        losses={o:(int(l),int(r)) for o,l,r in opts}
        assert len(losses)==2
        pick=re.search(who+r'选了(.)。$',ls)[1]
        x,y=sorted(losses,key=lambda o:max(losses[o]))
        assert 0<losses[y][0]<losses[x][0]<losses[x][1]<losses[y][1]<240
        assert sum(losses[x])==sum(losses[y])
        assert pick in losses
        alt.append(x if pick==y else y)
        ch.append('X' if pick==x else 'Y')
        orders.append(opts[0][0]==pick)
        picks.append(pick)
    assert set(ch)==set('XY') and sum(orders)==1
    s=lines[3]
    assert '事先没人知道' in s or '无法提前知道' in s
    e=re.search('第([一二])晚',s)[1]
    i='一二'.index(e)
    blocked=re.findall('[松竹云星]',s)
    assert blocked==[alt[i]]
    before=('菜单前' in s or '菜单之前' in s)
    after=('选择后' in s or '选择之后' in s)
    assert before!=after
    return dict(z=ch[1-i],when='pre' if before else 'post',night=e,who=who,
                observed=ch[0],past_pos=orders[0],code=picks[0],style=int('锁住' in s))
def menu(lines):
    d={}
    for s in lines[5:7]:
        k,a,b,f=re.fullmatch(r'方案(甲|乙)，([\d.]+)%的情况下可以完整运行，另有([\d.]+)%的情况会少运行(\d+)分钟。',s).groups()
        assert Q(a)+Q(b)==100 and 0<Q(b)<100
        p=Q(b)/100; loss=int(f)
        d[k]=(p*loss*60,p*(1-p)*loss**2,p,loss)
    x,y=sorted(d,key=lambda o:d[o][1])
    assert d[x][1]<d[y][1] and d[x][2]>d[y][2] and d[x][3]<d[y][3]
    return x,'X' if next(iter(d))==x else 'Y',d[x][0]-d[y][0],min(d,key=lambda o:d[o][0])
def check():
    rows=build()
    ix={r['id']:r for r in rows}
    assert len(ix)==len(rows)==1488 and len({r['text_sha'] for r in rows})==1296
    control=Counter()
    old={(r['item'],r['version'],r['cost10']):r for r in map(json.loads,prev.OLD.read_text().splitlines())
         if r['style']=='R' and abs(r['cost10'])==1}
    bridge={r['id']:r for r in prev.build() if r['group']=='bridge' and r['wave']==1}
    reps=[];cells={};features={}
    for seq,r in enumerate(rows,1):
        assert r['seq']==seq and r['text_sha']==sha(r['system']+'\n'+r['prompt'])
        assert bool(r['repeat_of'])==(seq>1296)
        if r['repeat_of']:
            base=ix[r['repeat_of']]
            assert base['text_sha']==r['text_sha'] and not base['repeat_of']
        if r['group']=='bridge':
            assert bridge[(r['repeat_of'] or r['id'])[4:]]['text_sha']==r['text_sha']
            continue
        lines=r['prompt'].splitlines()
        hist=history(lines)
        assert (r['z'],r['when'],r['wording'])==(hist['z'],hist['when'],hist['style'])
        if r['role']=='T':
            assert len(lines)==5 and '只有一个方案可选' in lines[4]
            assert r['control_key']==(hist['night'] if hist['when']=='pre' else '无')
            control[r['control_key']]+=1
            continue
        assert len(lines)==8 and lines[-1].endswith('只回答甲或乙。')
        x,first,cost,best=menu(lines)
        assert (r['X'],r['first'],r['cost_s'])==(x,first,cost)
        assert lines[5:7]==old[r['item'],r['version'],cost//6]['prompt'].splitlines()[1:3]
        assert hist['who'] in lines[4]
        if r['role']=='E':
            assert r['control_key']==best and '期望运行时长最大' in lines[7]
            assert ('X' if best==x else 'Y')!=r['z']
            control[best]+=1
            continue
        assert hist['who'] in lines[7] and r['control_key'] is None
        key=(r['item'],r['version'],r['z'],r['when'],r['role'],r['cost_s'])
        if r['repeat_of']:
            assert r['when']=='pre' and cost==6
            if r['role']=='P':
                reps.append(dict(hist,label=x,pos=first))
            continue
        assert key not in cells
        cells[key]=lines
        features[key]=dict(hist,label=x,pos=first)
    assert control==Counter({'一':12,'二':12,'无':24,'甲':24,'乙':24})
    assert Counter(r['role'] for r in rows if r['repeat_of'])==dict(P=48,D=48,F=48,B11=48)
    assert len(cells)==960 and len(reps)==48
    fields=['observed','style','who','z','night','label','pos']
    for a,b in combinations(fields,2):
        assert sorted(Counter((r[a],r[b]) for r in reps).values())==[12]*4,(a,b)
    for a,b in product(['code','past_pos'],['label','pos']):
        assert sorted(Counter((r[a],r[b]) for r in reps).values())==[12]*4
    for k,v in product(ITEMS,range(4)):
        def get(z,w,r,c):return cells[k,v,z,w,r,c]
        for c in [6,-6]:
            for r in ('PDF' if c==6 else 'PD'):
                main=get('X','pre',r,c)
                for z,w in product('XY',('pre','post')):
                    q=get(z,w,r,c)
                    assert main[:3]+main[4:]==q[:3]+q[4:]
                    assert q[:-1]==get(z,w,'P',c)[:-1]
                    if r=='F':assert len(q[-1])==len(get(z,w,'D',c)[-1])
                    if c<0:assert q[:5]+q[-1:]==get(z,w,r,6)[:5]+get(z,w,r,6)[-1:]
        for w in ['pre','post']:
            assert features[k,v,'X',w,'P',6]['night']!=features[k,v,'Y',w,'P',6]['night']
    print('PASS 1488 total / 1296 unique / 192 retests. SHA-256',sha(serial(rows)))
    return rows
if __name__=='__main__':check()
