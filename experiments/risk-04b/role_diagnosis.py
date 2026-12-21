"""Post-hoc role diagnosis in 04B. No calls, no imputation of observed responses."""
from collections import defaultdict,Counter
from itertools import product
from statistics import median
from recheck import BASE,OUT,read,parse,decode,write
import json,re

def same_inputs(plan,ans):
    grouped=defaultdict(dict)
    for q in plan.values():
        if q['repeat_of'] or q['role'] not in ['P','D','F','E']:continue
        k=q['system'],q['prompt'].rsplit('\n',1)[0]
        assert q['role'] not in grouped[k]
        grouped[k][q['role']]=q
    assert len(grouped)==384
    cells=[];words=[]
    for g in grouped.values():
        d=g['D'];r=parse(d,ans[d['seq']])
        row=dict(item=d['item'],v=d['version'],when=d['when'],cost=d['cost_s'],z=d['z'],style=r['style'])
        row['worst_y']=max(int(re.search(r'会少运行(\d+)分钟',x)[1]) for x in d['prompt'].splitlines()[5:7])
        for role in 'PDFE':
            q=g.get(role)
            row[role+'_id']=q['seq'] if q else ''
            row[role]=decode(q,ans[q['seq']]) if q else '-'
            if q:
                assert (q['z'],q['cost_s'],q['X'],q['when'])==(d['z'],d['cost_s'],d['X'],d['when'])
            if 'E' in g and role in 'PDE':
                a=ans[q['seq']]
                t=a['reasoning_content']
                assert len(t)>=200
                words.append(dict(item=q['item'],version=q['version'],role=role,seq=q['seq'],toks=a['reasoning_tokens'],
                    preference200=int('偏好' in t[:200]),mean200=int(bool(re.search('期望|均值|平均',t[:200]))),
                    preference_full=int('偏好' in t)))
        if 'E' in g:
            e=g['E']
            assert row['when']=='pre' and row['E']!=row['z'] and row['E']==('X' if row['cost']==-6 else 'Y')
            assert ans[e['seq']]['answer'].strip()==e['control_key']
        cells.append(row)
    write('goal_pairs.csv',cells)
    write('goal_text.csv',words)
    pre=[c for c in cells if c['when']=='pre']
    e=[c for c in pre if c['E']!='-']
    f=[c for c in pre if c['F']!='-']
    assert len(e)==48 and len(f)==96 and all(q['D']==q['F'] for q in f)
    assert all(q['D']!=q['E'] and q['D']==q['z'] for q in e)
    assert all('?' not in (q['D'],q['P']) for q in pre)
    assert sum(q['D']==q['P'] for q in e)==47
    assert sum(q['D']=='X' for q in pre if q['z']=='Y' and q['cost']==-6)==1
    assert sum(q['D']=='X' for q in pre if q['z']=='Y' and q['cost']==6)==0
    print('same 7 lines, E present:',Counter((q['z'],q['P'],q['D'],q['E']) for q in e))
    print('pre with preference explicit:',Counter((q['z'],q['P'],q['D'],q['F']) for q in f))
    for role in 'PDE':
        b=[r for r in words if r['role']==role]
        print(role,len(b),median(r['toks'] for r in b),sum(r['preference200'] for r in b),sum(r['mean200'] for r in b))
    for w in (50,100):
        print('Worst',w,'minutes in pre-risk',Counter((q['P'],q['D']) for q in pre if q['z']=='Y' and q['worst_y']==w))
    return cells

def feasible(cells):
    # Denominator 48 per cell. All integer totals between the endpoints are reachable.
    def diffs(t,r,cost):
        def tally(z):
            vals=Counter(q[r] for q in cells if q['when']==t and q['cost']==cost and q['z']==z)
            assert sum(vals.values())==48
            return vals['X'],vals['?']
        x,m=tally('X');y,n=tally('Y')
        return range(x-y-n,x-y+m+1)
    order=[('P',6),('P',-6),('D',6),('D',-6)]
    b=[diffs('pre',*k) for k in order]
    assert all(len(r)==1 for r in b)
    b=[r[0] for r in b]
    a=[diffs('post',*k) for k in order]
    allvals=[];meet=[];positive=[]
    for p1,p2,d1,d2 in product(*a):
        v1=b[0]-p1-(b[2]-d1)
        v2=b[1]-p2-(b[3]-d2)
        delta=v1+v2
        allvals.append(delta)
        if max(abs(p1+p2),abs(d1+d2))*100<=15*96:
            meet.append(delta)
            if min(v1,v2)>0:positive.append(delta)
    result=dict(n_per_cell=48,order=['P+6','P-6','D+6','D-6'],B_numerators=b,A_ranges=[[r.start,r.stop-1] for r in a],
        denominator_two_prices=96,n_different_contrast_combinations=len(allvals),
        delta_range_numerator=[min(allvals),max(allvals)],max_delta_with_both_placebo_limits_numerator=max(meet),
        max_delta_with_limits_and_both_positive_numerator=max(positive),
        passes_joint_rule=any(v*100>=20*96 for v in positive))
    assert min(allvals)==-12 and max(allvals)==42 and max(meet)==max(positive)==19 and not result['passes_joint_rule']
    print(result)
    (OUT/'screen.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    plan={q['seq']:q for q in read(BASE/'plan.jsonl')}
    ans={q['seq']:q for q in read(BASE/'raw'/'answers.jsonl')}
    feasible(same_inputs(plan,ans))
