"""Descriptive checks against simple, deterministic choice rules. Ties receive half credit."""
from diagnostics import *

def rules(q):
    s=q['prompt'].splitlines()
    vals={}
    for b in s[4:6]:
        vals['X' if b[2]==q['X'] else 'Y']=[tuple(map(int,p)) for p in re.findall(r'(\d+)%的机会运行(\d+)分钟',b)]
    def rank(z):
        d=vals[z]
        line=q['line']
        m=sum(p*t for p,t in d if t>=line)
        second=sum(p*t*t for p,t in d if t>=line)
        return dict(success=sum(p for p,t in d if t>=line),mean=m,guarantee=int(z==('X' if min(t for p,t in vals['X'])>=line else 'Y')),
               history=int(z==q['history']),first=int(z==q['first']),label=int((z=='X')==(q['X']=='甲')),
               narrow=int(z=='X'),wide=int(z=='Y'),few=-len(d),avoid_worst=-min(d,key=lambda u:u[1])[0],
               best_chance=max(d,key=lambda u:u[1])[0],common_outcome=max(p for p,t in d),
               nonzero_slots=sum(t>=line for p,t in d),less_retained_variance=-(second*100-m*m),
               raw=sum(p*t for p,t in d),few_failing_slots=-sum(t<line for p,t in d))
    x,y=rank('X'),rank('Y')
    return {k:('X' if a>y[k] else 'Y' if a<y[k] else '-') for k,a in x.items()}

def main():
    rs,end=audit()
    obs=[]
    for q in rs:
        if q['module']=='core':
            d={k:q[k] for k in ('seq','family','item','variant','role','condition','layout')}
            rr=rules(q)
            if q['family']=='A':assert rr['success']+rr['mean']==q['variant']
            obs.append(dict(**d,pick=pick(q),**rr))
    savecsv(OUT/'rule_predictions.csv',obs)
    out=[]
    for f,t,c in product('AGB','DP','FM'):
        for cell in ['all','conflict','aligned']:
            sub=[v for v in obs if v['family']==f and v['role']==t and v['condition']==c and
                 (cell=='all' or (v['success']!=v['mean'])==(cell=='conflict'))]
            if not sub:continue
            for k in rr:
                valid=[v for v in sub if v['pick']!='?']
                hit=sum(v[k]==v['pick'] for v in valid)
                ties=sum(v[k]=='-' for v in valid)
                out.append(dict(family=f,role=t,condition=c,cell=cell,rule=k,planned=len(sub),valid=len(valid),exact=hit,ties=ties,
                            half_credit=hit+.5*ties,disagree_success=sum(v[k]!=v['success'] for v in sub),
                            disagree_mean=sum(v[k]!=v['mean'] for v in sub)))
    savecsv(OUT/'rules.csv',out)
    for f in 'AGB':
        for cell in ['all','conflict']:
            sub=[(v['half_credit'],v['rule'],v['valid']) for v in out if v['family']==f and v['role']=='D' and v['condition']=='F' and v['cell']==cell]
            print(f,cell,sorted(sub,reverse=True)[:6])
if __name__=='__main__':main()
