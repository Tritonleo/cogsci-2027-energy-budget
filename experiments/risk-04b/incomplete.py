"""Diagnostic only: separate truncation from unasked rows. No imputation in observed ratios."""
from score import *
from questions import OUT,storecsv
from bounds import endpoints
def active(rows):return [r for r in rows if r['a'] and not r['repeat_of']]
def cells_actual(rows):
    rows=active(rows)
    for (role,s,t,z),f in sorted(table(rows).items()):
        n=sum(f.values());ok=n-f['?']
        sub=[r for r in rows if (r['role'],r['cost_s'],r['when'],r['z'])==(role,s,t,z)]
        yield dict(role=role,cost_X=s,when=t,z=z,asked=n,valid=ok,miss=f['?'],truncated=sum(r['a'].get('finish')=='length' for r in sub),
                   X=f['X'],Y=f['Y'],same=f['='],check_correct=sum(r['control_key']==r['res'] for r in sub if r['control_key']),
                   rateX=f['X']/ok if ok and role not in ['T','E'] else None)
def ratios(rows):
    # Descriptive rates within each observed cell. The full-design bounds are reported separately.
    tt=table(active(rows))
    lo=np.full((1,3,2,2,2),np.nan);hi=lo.copy();obs=lo.copy()
    for i,j,k,l in product(range(3),range(2),range(2),range(2)):
        if i==2 and j==1:continue
        cell=tt['PDF'[i],(6,-6)[j],('pre','post')[k],'XY'[l]]
        n=sum(cell.values());ok=n-cell['?']
        if not ok:return {}
        lo[0,i,j,k,l]=cell['X']/n;hi[0,i,j,k,l]=(cell['X']+cell['?'])/n
        obs[0,i,j,k,l]=cell['X']/ok
    span=endpoints(lo,hi)
    values=stats(obs)
    return {k:[round(float(values[k][0]),6),round(float(a[0]),6),round(float(b[0]),6)] for k,(a,b) in span.items()}
def pairs(rows):
    aa=active(rows)
    groups=defaultdict(dict)
    for r in aa:
        if r['group']=='core':groups[(r['item'],r['version'],r['cost_s'],r['when'],r['z'])][r['role']]=r
        if r['group']=='bridge':groups[(r['item'],r['version'],6,'old','old')][r['role']]=r
    for k,v in sorted(groups.items()):
        for x,y in ([('000','B11'),('B00','B11')] if k[3]=='old' else [('P','D'),('D','F'),('P','F')]):
            if x not in v or y not in v:continue
            a,b=v[x],v[y]
            yield dict(item=k[0],version=k[1],cost=k[2],when=k[3],z=k[4],
                       task=x+'-'+y,q1=a['seq'],q2=b['seq'],r1=a['res'],r2=b['res'],
                       valid=int('?' not in (a['res'],b['res'])))
def reverse_history(rows):
    d=defaultdict(dict)
    for r in active(rows):
        if r['group']!='core':continue
        d[r['item'],r['version'],r['cost_s'],r['when'],r['role']][r['z']]=r
    for (i,v,c,w,r),s in sorted(d.items()):
        if set(s)!=set('XY'):continue
        a,b=s['X'],s['Y']
        yield dict(item=i,version=v,cost=c,when=w,role=r,seq_X=a['seq'],seq_Y=b['seq'],res_X=a['res'],res_Y=b['res'],
                   valid=int('?' not in (a['res'],b['res'])))
def make(rows):
    storecsv('observed.csv',list(cells_actual(rows)))
    for file,fn in [('paired.csv',pairs),('swap.csv',reverse_history)]:
        d=list(fn(rows))
        if d:storecsv(file,d)
    (OUT/'diagnostic.json').write_text(json.dumps(ratios(rows),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':make(get())
