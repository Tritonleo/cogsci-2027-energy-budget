import csv, sys, io, math, collections
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
rows=list(csv.DictReader(open('reports/risk-05-transfer/candidates.csv',encoding='utf-8-sig')))
G=collections.defaultdict(dict)
for r in rows:
    G[int(r['group'])][r['variant']]=[int(r[f'p{x}_pct'])/100 for x in (0,40,80,120,160)]
xs=[0,40,80,120,160]
def mean(p): return sum(a*b for a,b in zip(xs,p))
def eu(p,f): return sum(f(a)*b for a,b in zip(xs,p))
def var(p): m=mean(p); return sum((a-m)**2*b for a,b in zip(xs,p))
def semi(p): m=mean(p); return sum(min(0,a-m)**2*b for a,b in zip(xs,p))
def p_ge(p,t): return sum(b for a,b in zip(xs,p) if a>=t)
def skew(p): m=mean(p); v=var(p); return sum((a-m)**3*b for a,b in zip(xs,p))/v**1.5
rules={
 'minP0':lambda p:-p[0],
 'minVar':lambda p:-var(p),
 'minSemiVar':lambda p:-semi(p),
 'maxP(>=80)':lambda p:p_ge(p,80),
 'maxP(>=120)':lambda p:p_ge(p,120),
 'EU sqrt':lambda p:eu(p,lambda x:x**0.5),
 'EU x^.25':lambda p:eu(p,lambda x:x**0.25),
 'EU x^.75':lambda p:eu(p,lambda x:x**0.75),
 'EU x^1.5 (seeking)':lambda p:eu(p,lambda x:x**1.5),
 'EU x^2 (seeking)':lambda p:eu(p,lambda x:x**2),
 'maxVar':lambda p:var(p),
 'maxSkew':lambda p:skew(p),
}
print('Preference for A over B (1) / B over A (0) per group; version C then R')
res={}
for name,f in rules.items():
    c=[int(f(G[g]['A_C'])>f(G[g]['B'])) for g in sorted(G)]
    r=[int(f(G[g]['A_R'])>f(G[g]['B'])) for g in sorted(G)]
    res[name]=(c,r)
    print(f"{name:20} C: {sum(c):2d}/16 A   R: {sum(r):2d}/16 A")
# pairwise agreement in R among rules
names=list(rules)
print('\nR-version pairwise agreement (out of 16)')
print(' '*20+' '.join(f"{i:2d}" for i in range(len(names))))
for i,a in enumerate(names):
    print(f"{i:2d} {a:17}"+' '.join(f"{sum(x==y for x,y in zip(res[a][1],res[names[j]][1])):2d}" for j in range(len(names))))
# example group 1
for v in ('A_C','A_R','B'):
    p=G[1][v]; print(v,p,'mean',mean(p),'sd',round(var(p)**.5,1),'semiSD',round(semi(p)**.5,1))

