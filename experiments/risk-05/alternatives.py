"""Audit candidate cues on literal probabilities only. No observed answers."""
from collections import Counter
from verify import data,read

def features(x):
    success,mu,var,cv,skew,mass=x
    return dict(variance=var,cv=cv,skew=skew,low_success=-success,mean=mu,
                gini=sum(p*q*abs(i-j) for i,p in mass.items() for j,q in mass.items()),
                mad=sum(p*abs(t-mu) for t,p in mass.items()),
                downside=sum(p*min(0,t-mu)**2 for t,p in mass.items()),
                conditional=sum(p*(t-mu/success)**2 for t,p in mass.items() if t)/success,
                low_peak=-max(mass.values()),high_tail=sum(p for t,p in mass.items() if t>=sorted(mass)[-2]),
                low_floor=-min(t for t in mass if t),expected_sqrt=sum(float(p)*t**.5 for t,p in mass.items()))

def sign(z):return int(z>1e-9)-int(z< -1e-9)

def main():
    qs=read('draft.jsonl')
    for s in ('1','2'):
        choices=[r for r in qs if r['module']=='core' and r['menu'][0]==s and
                 r['source']=='free' and r['history']=='L' and r['role']=='D' and r['condition']=='F']
        counts=Counter()
        same=Counter()
        for q in choices:
            x,y=(features(i[0]) for i in data(q).values())
            v=sign(x['variance']-y['variance'])
            assert v
            align=sign(x['mean']-y['mean'])*sign(y['low_success']-x['low_success'])
            for k in x:
                side=sign(x[k]-y[k])
                counts[k,side*v]+=1
                same[k,side*v*align]+=1
        print('E'+s,len(choices),'menus. Cue: same ordering as variance, reverse, tie.'+
              (' Last two columns: same, reverse after multiplying by alignment.' if s=='2' else ''))
        for k in x:
            print(k,*[counts[k,j] for j in (1,-1,0)],*([same[k,j] for j in (1,-1)] if s=='2' else []))
if __name__=='__main__':main()
