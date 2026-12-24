"""Unsent matched-role panel. Select using only design fields, then read old answers separately."""
from pathlib import Path
import csv,json,random,sys,itertools
from collections import Counter,defaultdict
from statistics import pvariance,mean
import re
BASE=Path(__file__).resolve().parents[1]
ROOT=BASE.parents[1]
sys.path.insert(0,str(BASE))
from verify import data
ARCHIVE=ROOT/'reports/risk-05-e2/replay'
def read(k):
    with (ARCHIVE/(k+'-items.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def design():
    prompts={p['ticket']:p['messages'] for p in map(json.loads,(BASE/'e2-frozen.jsonl').read_text().splitlines())}
    keys=['ticket','group','cell','role','history','source','module']
    index={(r['group'],r['cell'],r['source'],r['history'],r['role']):r['ticket']
           for r in ({k:row[k] for k in keys} for row in read('Q')) if r['module']=='core'}
    blocks=defaultdict(list)
    for (g,c,s,h,role),t in sorted(index.items()):
        if (s,h,role)!=('random','L','P'):continue
        txt=prompts[t][1]['content']
        d=data(dict(prompt=txt))
        p,m,v=[max(d,key=lambda z:d[z][0][i]) for i in (0,1,2)]
        size=len(d['甲'][2])
        assert all(d['甲'][0][j]!=d['乙'][0][j] for j in range(3))
        labels=(m,v,int(p==m),size)
        balance=[int(list(d)[0]=='甲'),int('样品' in txt),int(txt.splitlines()[-1].startswith('假如'))]
        blocks[labels].append((g,c,balance))
    assert len(blocks)==16 and sum(map(len,blocks.values()))==128
    rng=random.Random(512351)
    for _ in range(20000):
        selected={}
        groups=set()
        for f in sorted(blocks):
            pool=[x for x in blocks[f] if x[0] not in groups]
            if not pool:break
            selected[f]=rng.choice(pool)
            groups.add(selected[f][0])
        if len(groups)==16 and all(sum(v[2][j] for v in selected.values())==8 for j in range(3)):break
    else:raise RuntimeError('balance unavailable')
    panel=[]
    for (m,v,align,size),(g,c,_) in selected.items():
        bundle={}
        for s,h,role in itertools.product(['free','random'],'LH','PD'):
            t=index[g,c,s,h,role]
            txt=prompts[t][1]['content']
            lines=txt.splitlines()
            bundle[s,h,role]=lines
            assert len(lines)==9
            for line in lines[2:4]:
                opts={k:list(map(int,x.split('或'))) for k,x in re.findall(r'([竹松梅兰])可得到([0-9或]+)',line)}
                assert len(opts)==2 and len({mean(x) for x in opts.values()})==1
                assert (max if h=='H' else min)(opts,key=lambda k:pvariance(opts[k]))==re.search('当次采用了(.)',line)[1]
            panel.append(dict(ticket=t,group=g,cell=c,source=s,history=h,role=role,higher_mean=m,higher_variance=v,
                              success_mean_agree=align,n=size,messages=prompts[t]))
        for s,h in itertools.product(['free','random'],'LH'):
            assert bundle[s,h,'P'][:-1]==bundle[s,h,'D'][:-1]
        for h,role in itertools.product('LH','PD'):
            assert [i for i,(u,w) in enumerate(zip(bundle['free',h,role],bundle['random',h,role])) if u!=w]==[1]
        for s,role in itertools.product(['free','random'],'PD'):
            assert [i for i,(u,w) in enumerate(zip(bundle[s,'L',role],bundle[s,'H',role])) if u!=w]==[2,3]
    assert len(set(x['ticket'] for x in panel))==128
    return panel
def old(panel,k):
    source={r['ticket']:r for r in read(k)}
    result={}
    for s,role in itertools.product(['free','random'],'PD'):
        total=missing=delta=both=lh=hl=0
        for g in sorted({x['group'] for x in panel}):
            a=[x for x in panel if x['source']==s and x['role']==role and x['group']==g]
            assert [x['history'] for x in a]==['L','H']
            answers=[source[x['ticket']]['answer'] for x in a]
            assert all(source[x['ticket']]['variance_leader']==x['higher_variance'] and source[x['ticket']]['mean_leader']==x['higher_mean'] for x in a)
            assert all(y in ('甲','乙','') for y in answers)
            if all(answers):
                both+=1
                if answers[0]!=answers[1]:
                    if answers[1]==a[0]['higher_variance']:lh+=1
                    else:hl+=1
            for x,y in zip(a,answers):
                total+=int(y==x['higher_mean'])
                missing+=int(not y)
                delta+=(1 if x['history']=='H' else -1)*int(y==x['higher_variance'])
        lo=sum(not source[x['ticket']]['answer'] for x in panel if x['source']==s and x['role']==role and x['history']=='L')
        hi=missing-lo
        result[s+'_'+role]=dict(high_mean=total,valid=32-missing,missing=missing,common_pairs=both,low_to_high=lh,high_to_low=hl,
            W_pp=[(delta-lo)*6.25,(delta+hi)*6.25])
    return result
if __name__=='__main__':
    dst=Path(sys.argv[1]);dst.mkdir(parents=True,exist_ok=True)
    p=design()
    with (dst/'unsent.jsonl').open('x') as f:
        for r in p:f.write(json.dumps(r,ensure_ascii=False)+'\n')
    b={k:old(p,k) for k in ['DS','Q']}
    with (dst/'old-only.json').open('x') as f:json.dump(b,f,indent=2);f.write('\n')
    print(b)
