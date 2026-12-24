"""Apply four idealized rules to the proposed conflicts. No observations or API use."""
from collections import defaultdict
from statistics import mean
from design import build, data

core=[r for r in build() if r['kind']=='core']
def check(rule):
    obs=defaultdict(list)
    for r in core:
        group,role,s,p,u=[r[k] for k in ('group','role','source','filed','used')]
        terms=data({'prompt':r['text']})
        high=max(terms,key=lambda k:terms[k][0][2])
        leader=max(terms,key=lambda k:terms[k][0][1])
        outcome=int(high==leader)
        if role=='P':
            if rule=='filing' or (rule=='agent' and s=='person'):
                outcome=int(p=='H')
            if rule=='used':
                outcome=int(u=='H')
        obs[group,role,s,'F',p].append(outcome)
        obs[group,role,s,'U',u].append(outcome)
        if p!=u:
            obs[group,role,s,'conflict','match'].append(int(outcome==int(p=='H')))
    assert set(map(len,obs.values()))=={4}
    groups=sorted({g for g,*_ in obs})
    def contrast(role,src,key):
        return mean(mean(obs[g,role,src,key,'H'])-mean(obs[g,role,src,key,'L']) for g in groups)
    f=contrast('P','person','F')
    control=contrast('P','machine','F')
    u=contrast('P','person','U')
    match=mean(mean(obs[g,'P','person','conflict','match']) for g in groups)
    return (f,control,f-control,u,match)
for name,expected in [('agent',(1,0,1,0,1)),('filing',(1,1,0,0,1)),('used',(0,0,0,1,0)),('mean',(0,0,0,0,.5))]:
    values=check(name)
    assert values==expected
    print(name,values)
