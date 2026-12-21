"""Post-hoc observational equivalence. All predictions from the prompts, never from response texts."""
from diagnostics import *
from math import sqrt
def parse(d):
    points=[(p/100,t) for p,t in d['values'] if (p,t) not in d['failure']]
    ef=d['ev']/100
    var=d['fv']/10000
    probs=[(1-d['pr']/100,0)]+points
    return dict(variance=var,relative=sqrt(var)/ef,
        mean_abs=sum(p*abs(t-ef) for p,t in probs),
        delta=sum(p*q*abs(t-u) for p,t in probs for q,u in probs),
        skew=sum(p*(t-ef)**3 for p,t in probs)/(var**1.5),
        max_result=max(t for p,t in points),best_prob=points[-1][0],
        lower_success=-min(t for p,t in points),failure=100-d['pr'],
        conditional_mean=ef/(d['pr']/100),n=len(d['values']),near_prob=points[0][0],
        downside=sum(p*min(t-ef,0)**2 for p,t in probs),
        raw_variance=d['var'],sd_upper=sum(p*max(t-ef,0)**2 for p,t in probs))
def make_rules(q):
    x,y=map(parse,decode(q))
    h=q['history']
    def choose(a,b):
        return '-' if abs(a-b)<1e-9 else 'X' if ((a<b)==(h=='X')) else 'Y'
    d={k:choose(x[k],y[k]) for k in x}
    assert d['variance']==q['Vol'] and d['raw_variance']==h
    d.update(always_success=q['S'],always_mean=q['E'],always_lowvar=q['V'],history_goal=q['Goal'],
        always_first=q['First'],always_jia=q['Jia'],priority=q['Vol'] if q['S']!=q['E'] else q['S'])
    return d

def main():
    rs,end=audit()
    src=[q for q in enrich(rs) if q['module']=='core' and q['condition']=='F']
    rec=[]
    for q in src:
        z={k:q[k] for k in ('seq','family','item','layout','variant','role','history','choice')}
        rec.append(dict(z,**make_rules(q)))
    savecsv(OUT/'rules.csv',rec)
    tab=[]
    for t in 'DP':
        for fam in ['A','B','AB']:
            for name in make_rules(src[0]):
                v=[r for r in rec if r['family'] in fam and r['role']==t and r['choice']!='?']
                count=sum(r[name]==r['choice'] for r in v)
                diff=[r for r in v if r[name]!=r['variance'] and r[name]!='-']
                ties=sum(r[name]=='-' for r in v)
                tab.append(dict(family=fam,role=t,rule=name,n=len(v),hits=count,tied=ties,half=count+0.5*ties,
                    unequal=len(diff),var_wins=sum(r['variance']==r['choice'] for r in diff)))
    savecsv(OUT/'scores.csv',tab)
    for t in 'DP':
        for fam in ('A','B','AB'):
            print(t,fam,[(r['rule'],r['half'],r['unequal'],r['var_wins']) for r in sorted(tab,key=lambda d:-d['half']) if r['family']==fam and r['role']==t][:9])
    for g in group(rec,['family','role','variant']):
        v=g.pop('rows')
        print(*g.values(),Counter((r['choice']==r['variance'],r['choice']==r['always_mean']) for r in v))
    for r in 'DP':
        print('spreads',r,Counter((q['variant'],q['choice']==q['variance']) for q in rec if q['family']=='A' and q['role']==r and q['item']==1))
if __name__=='__main__':main()
