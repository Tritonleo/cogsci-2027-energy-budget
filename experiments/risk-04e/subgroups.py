"""Recount primary outcomes by person history and menu, never choosing which rows to score."""
from diagnostics import *

def split(rows,keys):
    out=[]
    for g in group(rows,keys):
        z=g.pop('rows')
        v=[p for p in z if p['M']!=None and p['F']!=None]
        g.update(n=len(z),complete=len(v))
        for c in 'MF':
            g[c+'_X']=sum(p[c] for p in v)
            for mark in ('pr','ev','history'):
                g[c+'_'+mark]=sum(p[c]==int(p[mark]=='X') for p in v)
        for mark in ('pr','ev','history'):
            for sign,change in [(1,'to_'),(-1,'away_')]:
                g[change+mark]=sum((p['F']-p['M'])*(1 if p[mark]=='X' else -1)==sign for p in v)
        out.append(g)
    return out

def main():
    rs,end=audit()
    pairs=overview(rs)[1]
    for p in pairs:
        q=rs[p['F_id']-1]
        p.update(**numbers(q))
        p['goal']='same' if p['pr']==p['ev'] else 'different'
        p['history_support']='success' if p['history']==p['pr'] else 'amount'
    a=[p for p in pairs if p['family']=='A']
    g=[p for p in pairs if p['family']=='G']
    savecsv(OUT/'subgroups.csv',split(a+g,('family','variant','role','goal','history')))
    savecsv(OUT/'by_menu.csv',split(a+g,('family','item','variant','role')))
    for row in split(a,('goal','role','history_support'))+split(g,('goal','variant','role','history')):
        print(*(v for k,v in row.items() if k in ['goal','variant','role','history','history_support','complete','M_pr','F_pr','to_pr','away_pr']))
    print('Per menu G compared to N')
    for i in range(1,7):
        for t in 'DP':
            zz=[p for p in g if p['item']==i and p['role']==t]
            print(i,t,[(k,c,sum(p[c] for p in zz if p['variant']==k and p[c]!=None)) for c,k in product('MF','GN')])
    new={q['repeat_of']:q for q in rs if q['module']=='repeat'}
    for t in 'DP':
        for k in ['A','G']:
            z=[p for p in pairs if p['F_id'] in new and p['family']==k and p['role']==t and (k=='G' or p['goal']=='different')]
            for variant in (['XY','YX'] if k=='A' else ['G','N']):
                v=[p for p in z if p['variant']==variant and p['F']!=None and new[p['F_id']]['value']!=None]
                print('selected',t,k,variant,len(v),[sum(p[c] for p in v if p[c]!=None) for c in 'MF'],sum(new[p['F_id']]['value'] for p in v))
    print('Direct P vs D comparison in F')
    for f in ['A','G','N']:
        for criterion in ['same','different']:
            z=[p for p in pairs if (p['family']=='A' if f=='A' else p['variant']==f) and p['goal']==criterion]
            matched=group(z,('item','layout','variant','history'))
            comparison=Counter()
            for u in matched:
                d={q['role']:q for q in u['rows']}
                if any(q['F']==None for q in d.values()): continue
                comparison[tuple(int(d[t]['F']==int(d[t]['pr']=='X')) for t in 'PD')]+=1
            print(f,criterion,comparison)
if __name__=='__main__':main()
