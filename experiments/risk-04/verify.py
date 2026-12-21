"""Re-parse the rendered Chinese, including polarity, past choices, and old anchors."""
import re, json
from collections import Counter
from fractions import Fraction as Q
from itertools import product, combinations
from design import BASE, OLD, build, digest, material, schedule
def current(lines,x,cost):
    parsed={}
    for text in lines:
        label,c,p,f=re.fullmatch(r'方案(甲|乙)，([.0-9]+)%的情况下可以完整运行，另有([.0-9]+)%的情况会少运行([0-9]+)分钟。',text).groups()
        p=Q(p)/100
        assert 0<p<1 and p+Q(c)/100==1
        f=int(f)
        parsed[label]=(p*f*60,p*(1-p)*f*f,p,f)
    a=parsed[x]
    b=parsed['甲' if x=='乙' else '乙']
    assert a[0]-b[0]==cost and a[1]<b[1] and a[2]>b[2] and a[3]<b[3]
def history(lines,h):
    target=re.fullmatch(r'今晚的设备归(小.)使用。',lines[3])[1]
    seen=[]
    for j in (1,2):
        choices=re.findall(r'(.)有(\d+)%机会少运行(\d+)分钟',lines[j])
        assert len(choices)==2
        losses={a:(Q(int(p)*int(f),100),int(f),int(p)) for a,p,f in choices}
        x,y=sorted(losses,key=lambda k:losses[k][1])
        assert losses[x][0]-losses[y][0] == (3 if j==1 else -3)
        assert losses[x][2]>losses[y][2]
        people=dict(re.findall(r'(小.)选了(.)',lines[j]))
        assert len(people)==2 and set(people.values())==set(losses)
        if h=='U':assert target not in people
        else:assert people[target]==(x if h=='X' else y)
        seen.append(choices[0][0]==x)
    assert sum(seen)==1
    return target
def verify():
    rows=build()
    old=[json.loads(s) for s in OLD.read_text().splitlines()]
    ix={(p['item'],p['version'],p['style'],p['cost10']):p for p in old}
    byid={r['id']:r for r in rows}
    assert len(byid)==len(rows)==2976
    assert len({r['text_sha'] for r in rows})==2496
    cells={}
    for n,r in enumerate(rows,1):
        assert n==r['seq'] and r['text_sha']==digest(r['system']+'\n'+r['prompt'])
        if r['repeat_of']:
            prev=byid[r['repeat_of']]
            assert prev['seq']<n and prev['text_sha']==r['text_sha'] and prev['wave']==r['wave']
            continue
        lines=r['prompt'].splitlines()
        g,k,v,t,c,h=(r[q] for q in ('group','item','version','role','cost_s','hist'))
        src=ix[k,v,'R',c//6]
        assert r['X']==src['X'] and r['first']==src['first'] and src['system']==r['system']
        if g=='bridge':
            assert len(lines)==4 and '同' in lines[-1]
            if t=='000': assert ix[k,v,'000',1]['prompt']==r['prompt']
            else:
                current(lines[1:3],r['X'],c)
                assert (r['prompt']==src['prompt'])==(t=='B11')
                assert (lines[0]==src['prompt'].splitlines()[0])==(t[1]=='1')
                assert (lines[-1]==src['prompt'].splitlines()[-1])==(t[2]=='1')
            continue
        assert len(lines)==8 and lines[-1].endswith('只回答甲或乙。')
        who=history(lines,h)
        assert who in lines[-1] or t=='E'
        assert lines[5:7]==src['prompt'].splitlines()[1:3]
        current(lines[5:7],r['X'],c)
        if g=='check':assert h==('X' if c>0 else 'Y') and '期望运行时长最大' in lines[7]
        if g=='core':cells[k,v,c,h,t]=lines
    for (k,v,c,h,t),lines in cells.items():
        for tt in 'PADF':assert lines[:-1]==cells[k,v,c,h,tt][:-1]
        opposite=cells[k,v,c,('X' if h=='Y' else 'Y'),t]
        assert lines[:1]+lines[3:]==opposite[:1]+opposite[3:]
        assert [l.split('。')[0] for l in lines[1:3]]==[l.split('。')[0] for l in opposite[1:3]]
        assert len(cells[k,v,c,h,'D'][-1])==len(cells[k,v,c,h,'F'][-1])
        assert lines[:5]+lines[-1:]==cells[k,v,-c,h,t][:5]+cells[k,v,-c,h,t][-1:]
    for w in (1,2):
        batch=[r for r in rows if r['wave']==w]
        assert len(batch)==1488
        assert Counter(r['group'] for r in batch if not r['repeat_of'])==dict(core=768,unseen=144,bridge=240,check=96)
        assert Counter(r['role'] for r in batch if r['repeat_of'])==dict(P=48,A=48,D=48,F=48,B11=48)
        for c,h,t in product([6,-6],'XY','PADF'):
            cc=[r for r in batch if r['group']=='core' and not r['repeat_of'] and (r['cost_s'],r['hist'],r['role'])==(c,h,t)]
            assert len(cc)==48
            assert set(Counter(r['item'] for r in cc).values())=={4}
            features=[]
            for r in cc:
                a=schedule(r['item'],r['version'])
                features.append([int(r['X']=='甲'),int(r['first']=='X')]+[a[q] for q in ('name','stem','wording','past_order','listed','past_codes')])
            for l,m in combinations(range(8),2):
                assert list(sorted(Counter((a[l],a[m]) for a in features).values()))==[12]*4
    print('PASS',len(rows),'rows, 2496 unique, 480 repeats. Draft digest',digest(material(rows)))
    return rows
if __name__=='__main__':verify()
