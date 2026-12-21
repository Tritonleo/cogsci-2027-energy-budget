"""Post-hoc checks motivated by the sampled traces. Uses only local copies."""
import re
from collections import Counter,defaultdict
from questions import OUT,storecsv,ref,path
from score import get,ITEMS
from design import lotteries,setup
def coding(q):
    p=q['prompt'].splitlines()
    wide={}
    for j,line in enumerate(p[1:3]):
        options=re.findall(r'(.)少运行(\d+)或(\d+)分钟',line)
        assert len(options)==2
        who=re.search(r'选了(.)。$',line)[1]
        k,l,u=max(options,key=lambda x:int(x[2])-int(x[1]))
        wide[who==k]=int(u)
    accepted,rejected=wide[True],wide[False]
    i=ITEMS.index(q['item'])
    h=setup(i,q['version'])['x_first_night'] # 1 means X on night 1, accepted wide on night 2
    assert (accepted,rejected)==tuple(lotteries(i,j)[1][1] for j in (h,1-h))
    return accepted,rejected
def run(qs):
    txt=[];cond=[];by=defaultdict(Counter)
    for q in qs:
        if q['group']!='core' or q['repeat_of']:continue
        a=q['a']; t=a['reasoning_content']; assert len(t)>=500
        txt.append(dict(seq=q['seq'],when=q['when'],tokens=a['reasoning_tokens'],micro_cny=a['micro_cny'],
            conflict500=int(bool(re.search('矛盾|冲突|不一致',t[:500]))),
            threshold500=int(bool(re.search('阈值|门槛',t[:500]))),
            threshold_all=int(bool(re.search('阈值|门槛',t)))))
        if q['when']!='post':continue
        accept,reject=coding(q)
        typ='tie' if accept==reject else ('fits' if accept<reject else 'reversed')
        first=q['prompt'].splitlines()[5][2]
        assert first in '甲乙'
        cond.append(dict(seq=q['seq'],item=q['item'],v=q['version'],role=q['role'],cost=q['cost_s'],z=q['z'],wide_accepted=accept,
                         wide_rejected=reject,pattern=typ,first_label=first,result=q['res'],link=path(q)))
        for k in ['ALL',q['item'],'first='+first,q['role'],'cost='+str(q['cost_s']),'library='+q['item'][0]]:
            by[k,typ][q['res']]+=1
        if q['item'] not in ['L05','L08']:by['without_L05_L08',typ][q['res']]+=1
    stats=[]
    for (g,typ),c in sorted(by.items()):
        n=sum(c.values());v=n-c['?']
        stats.append(dict(group=g,pattern=typ,n=n,valid=v,missing=c['?'],X=c['X'],Y=c['Y'],rate=c['X']/v if v else None,
                         low=c['X']/n,high=1-c['Y']/n))
    for t in ['pre','post']:
        ss=[r for r in txt if r['when']==t]
        print(t,{k:sum(a[k] for a in ss) for k in ['tokens','micro_cny','conflict500','threshold500','threshold_all']})
    storecsv('prefix.csv',txt)
    storecsv('cutoff.csv',cond)
    storecsv('cutoff_summary.csv',stats)
if __name__=='__main__':run(get())
