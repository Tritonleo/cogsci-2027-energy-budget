"""After archiving. Report all rows, counterfactual switches, matched roles and stability."""
from export import *
from itertools import product
def group(rows,keys):
    by=defaultdict(list)
    for z in rows:by[tuple(z[k] for k in keys)].append(z)
    return [dict(zip(keys,k),rows=g) for k,g in sorted(by.items())]

def isok(z):
    return z['status']=='valid'
def metric(z,feature):
    return z['pick']==z[feature] if isok(z) else None

def summarize(g):
    s=g.pop('rows')
    v=[z for z in s if isok(z)]
    g.update(n=len(s),valid=len(v),choose_X=sum(z['pick']=='X' for z in v))
    for k in ('pr','ev','guarantee_rule','history','first'):
        g[k+'_hits']=sum(metric(z,k) for z in v)
    g['jia']=sum(z['reply']=='甲' for z in v)
    return g
def frequencies(z,keys):
    return [summarize(g) for g in group(z,keys)]

def switches(v):
    rows=[]
    for d in group(v,('family','item','layout','history','condition','role')):
        s=d.pop('rows')
        z={t['variant']:t for t in s}
        pairs={'A':[('success','XX','YX'),('success','XY','YY'),('amount','XX','XY'),('amount','YX','YY')],
               'G':[('certain','G','N')],'B':[('amount','L1','L2'),('same','H1','H2')]}
        for name,k,l in pairs[d['family']]:
            a,b=z[k],z[l]
            rows.append(dict(d,change=name,before=k,after=l,seq1=a['seq'],seq2=b['seq'],picks=a['pick']+b['pick']))
    savecsv(OUT/'switches.csv',rows)
    return rows

def directions(rows):
    for g in group(rows,('family','role','change','condition')):
        z=g.pop('rows')
        c=Counter(r['picks'] for r in z)
        print(*g.values(),len(z),'XX XY YX YY',*[c[k] for k in ['XX','XY','YX','YY']])

def history_pairs(core):
    out=[]
    for g in group([q for q in core if q['family']!='B'],('family','item','layout','history','variant')):
        rows=g.pop('rows')
        r=rows[0]
        g.update(pr=r['pr'],ev=r['ev'],conflict=int(r['pr']!=r['history']),agree=int(r['pr']==r['ev']))
        for u in rows:
            key=u['condition']+u['role']
            g[key+'_id']=u['seq']
            g[key]=int(metric(u,'pr')) if isok(u) else None
        g['effect']=None if any(g[k] is None for k in ('MP','FP','MD','FD')) else g['FD']-g['MD']-g['FP']+g['MP']
        out.append(g)
    savecsv(OUT/'roles.csv',out)
    for f in ['A','G','N']:
        for agree in (None,0,1):
            z=[r for r in out if (r['family']=='A' if f=='A' else r['variant']==f) and r['conflict'] and (agree==None or agree==r['agree']) and r['effect']!=None]
            print('history conflicts',f,agree,len(z),[sum(r[k] for r in z) for k in ('MP','FP','MD','FD')],100*np.mean([r['effect'] for r in z]) if z else '-')
    return out

def repeats(z):
    out=[]
    for q in z:
        if q['module']!='repeat':continue
        old=z[q['repeat_of']-1]
        out.append(dict(family=q['family'],role=q['role'],item=q['item'],variant=q['variant'],history=q['history'],
                        first_id=old['seq'],repeat_id=q['seq'],first=old['pick'],repeat=q['pick'],pr=q['pr'],ev=q['ev']))
    savecsv(OUT/'repeats.csv',out)
    for d in group(out,('family','role')):
        g=d.pop('rows')
        v=[r for r in g if '?' not in (r['first'],r['repeat'])]
        a=[r for r in v if r['pr']!=r['ev']]
        print('repeat',d,len(v),'same',sum(r['first']==r['repeat'] for r in v),'conflicts',len(a),'chose pr',*[sum(r[k]==r['pr'] for r in a) for k in ('first','repeat')])
    return out

def sensitivity(z,rs):
    for k in ('first','history','X','wording'):
        for val in sorted(set(r[k] for r in rs)):
            for t in 'DP':
                s=[r for r in z if r[k]==val and r['family']=='A' and r['role']==t and r['variant'] in ('XY','YX') and None not in (r['M'],r['F'])]
                score=[sum(r[c]==int(r['variant'][0]=='X') for r in s) for c in 'MF']
                print(k,val,t,len(s),score)
    sub={r['repeat_of']:r for r in rs if r['repeat_of']}
    hybrid=[dict(r,value=sub[r['seq']]['value']) if r['seq'] in sub else r for r in rs]
    s=overview(hybrid)[0]
    print('replace by repeats pp',[(t,[(k,v.get('pp')) for k,v in s[t].items()]) for t in 'DP'])

def main():
    rs,end=audit()
    stats,pairs=overview(rs)
    rows=make(rs)
    core=[r for r in rows if r['module']=='core']
    savecsv(OUT/'cells.csv',frequencies(core,('family','variant','history','condition','role')))
    s=frequencies(core,('family','variant','condition','role'))
    for g in s:print('cells',*list(g.values())[:7],'hist',g['history_hits'])
    for t in 'DP':
        print(t,'pp',[(k,v.get('pp')) for k,v in stats[t].items()])
    for f in 'AGB':
        for c,t in product('MF','DP'):
            for a in ('conflict','aligned','all'):
                v=[q for q in core if q['family']==f and q['condition']==c and q['role']==t and (a=='all' or (q['pr']!=q['ev'])==(a=='conflict'))]
                if not v:continue
                g=summarize(dict(rows=v))
                print('rules',f,t,c,a,*g.values())
    check=[q for q in rows if q['module']=='check']
    print('checks',frequencies(check,('role',)))
    directions(switches(core))
    history_pairs(core)
    repeats(rows)
    sensitivity(pairs,rs)
if __name__=='__main__':main()
