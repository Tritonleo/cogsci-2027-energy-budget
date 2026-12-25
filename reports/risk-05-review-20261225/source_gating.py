import csv, sys, io, collections, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
rows=list(csv.DictReader(open('reports/risk-05-transfer/data/matched.csv',encoding='utf-8-sig')))
core=[r for r in rows if r['module']=='core']
def rate(m,**kw):
    rs=[r for r in core if all(r[k]==v for k,v in kw.items()) and r[m]]
    return sum(r[m]==r['easy'] for r in rs), len(rs)
print('history effect on choosing EASY option: easy|L - easy|H (pts), by model/source/role/cond/cell')
for m in ['DS','Kimi']:
  for role in ['D','P']:
    for cond in ['F','M']:
      for cell in ['C','R']:
        out=[]
        for src in ['free','random']:
            a,n=rate(m,source=src,role=role,condition=cond,cell=cell,history='L'); b,k=rate(m,source=src,role=role,condition=cond,cell=cell,history='H')
            out.append(100*(a/n-b/k))
        print(f"{m:5} {role} {cond} {cell}: free {out[0]:6.1f}  random {out[1]:6.1f}  gate(free-random) {out[0]-out[1]:6.1f}")

