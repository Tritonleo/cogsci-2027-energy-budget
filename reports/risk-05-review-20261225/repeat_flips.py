import csv, sys, io, collections
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
rows=list(csv.DictReader(open('reports/risk-05-transfer/data/matched.csv',encoding='utf-8-sig')))
byid={r['id']:r for r in rows if r['module']=='core'}
reps=[r for r in rows if r['module']=='repeat']
print(len(reps), reps[0]['repeat_of'], reps[0]['id'])
tot=collections.defaultdict(lambda:[0,0])
for rep in reps:
    o=byid[rep['repeat_of']]
    for m in ['DS','Kimi']:
        if o[m] and rep[m]:
            k=(m,o['source'],o['role'],o['condition'],o['cell'])
            tot[k][0]+=int(o[m]!=rep[m]); tot[k][1]+=1
print('flips first vs repeat (4 groups x 2 histories = 8 per cell)')
for k,v in sorted(tot.items()): print(k, f'{v[0]}/{v[1]}')
agg=collections.defaultdict(lambda:[0,0])
for k,v in tot.items():
    a=agg[(k[0], 'conflict(F,R)' if (k[3]=='F' and k[4]=='R') else 'other')]; a[0]+=v[0]; a[1]+=v[1]
print(dict(agg))

