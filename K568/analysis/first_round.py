"""After-stop descriptive checks. The registered 2-round analyses stay in score.py."""
from score import *
from decimal import Decimal
def run(folder):
    rs=rows(folder/'answers.csv')
    data=[r for r in rs if r['test']=='2' and r['rep']=='1']
    groups=sorted(set(r['group']for r in data))
    comparison=[];first=[];changes=[];allpairs=[]
    for g in groups:
        items=[r for r in data if r['group']==g]
        core=[r for r in items if r['kind']=='prediction']
        f=core[0]['form']
        base=[r for r in items if r['kind']=='baseline']
        matched=[r for r in base if r['form']==f][0]
        assert len(base)==4 and len(core)==8
        def tally(v):
            x=sum(r['response']=='X'for r in v);n=sum(bool(r['response']) for r in v)
            return [x,n,len(v),(x/len(v))*100,(x+len(v)-n)*100/len(v)]
        line=dict(group=g,template=core[0]['stratum'],format=f,match_id=matched['id'],match=matched['response'])
        for code,arm in [('base',base),('matched',[matched]),('history',core),('h0',[r for r in core if r['h']=='0']),('h1',[r for r in core if r['h']=='1'])]:
            for k,v in zip(('x','valid','planned','lo','hi'),tally(arm)):line[code+'_'+k]=v
        first.append(line)
        for key in ('A','B','h'):
            for l in core:
                if l[key]!='0':continue
                r,=[z for z in core if z[key]=='1' and all(z[k]==l[k]for k in ('A','B','h') if k!=key)]
                complete=bool(l['response']and r['response'])
                changes.append(dict(group=g,template=l['stratum'],factor=key,h=l['h'] if key!='h'else '',A=l['A']if key!='A'else '',B=l['B']if key!='B'else '',id0=l['id'],id1=r['id'],state0=l['state'],state1=r['state'],choice0=l['response'],choice1=r['response'],complete=int(complete),change=int(l['response']!=r['response'])if complete else ''))
    for a,b in [('history','matched'),('history','base'),('h0','matched'),('h1','matched'),('h0','base'),('h1','base')]:
        for t in ('all','N02','N04'):
            v=[r for r in first if r['template']==t or t=='all']
            def s(k):return sum(r[k]for r in v)
            def bounds(x,y):return (s(a+'_'+x)-s(b+'_'+y))/len(v)
            comparison.append(dict(contrast=a+' minus '+b,stratum=t,n_groups=len(v),history_X=s(a+'_x'),history_valid=s(a+'_valid'),history_planned=s(a+'_planned'),base_X=s(b+'_x'),base_valid=s(b+'_valid'),base_planned=s(b+'_planned'),low_pp=bounds('lo','hi'),high_pp=bounds('hi','lo')))
    for k in 'ABh':
        for h in (['all'] if k=='h' else ['all','0','1']):
            part=[q for q in changes if q['factor']==k and (h=='all' or q['h']==h)]
            idx=[q for q in part if q['complete']]
            cnt=Counter(r['choice0']+r['choice1']for r in idx)
            allpairs.append(dict(factor=k,h=h,n_groups=len(set(q['group']for q in idx)),planned=len(part),complete=len(idx),changed=sum(q['change']for q in idx),**{v:cnt[v]for v in ['XX','XY','YX','YY']}))
    for name,v in [('first_round_groups',first),('first_round_bounds',comparison),('first_round_pairs',changes),('first_round_counts',allpairs)]:save(folder,name,v)
    costs=rows(folder/'costs.csv');sums=[]
    for k,rr in [('T1',costs[:168]),('T2',costs[168:]),('all',costs)]:
        z=[r for r in rr if r['prompt']]
        sums.append(dict(stage=k,planned=len(rr),sent=sum(bool(r['start_BJT'])for r in rr),known=len(z),pending=sum(r['state']=='unsettled'for r in rr),unissued=sum(r['state']=='unissued'for r in rr),**{c:sum(int(v[c])for v in z)for c in ['prompt','completion','cached','reasoning']},max_out=max(int(u['completion'])for u in z)if z else 0,above_16384=sum(int(u['completion'])>16384 for u in z),known_estimate=sum(Decimal(r['estimate_cny'])for r in z),upper_incl_pending=sum(Decimal(r['upper_cny'])for r in rr)))
    save(folder,'budget',sums)
if __name__=='__main__':run(HOME/'results')
