import csv, sys, io, math, random
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
rows=list(csv.DictReader(open('reports/risk-05-transfer/data/matched.csv',encoding='utf-8-sig')))
by={}
for r in rows:
    if r['module']=='core' and r['source']=='free' and r['role']=='D' and r['condition']=='F' and r['cell']=='R' and r['DS']:
        by.setdefault(r['menu'],{})[r['history']]=int(r['DS']==r['calmer'])
d=[v['L']-v['H'] for v in by.values() if 'L' in v and 'H' in v]
n=len(d); m=sum(d)/n; sd=(sum((x-m)**2 for x in d)/(n-1))**.5
print('n',n,'mean',round(m,3),'sd',round(sd,3),'se',round(sd/n**.5,3))
# simulate power for 16 groups: resample groups with replacement, two-sided t-test alpha .05 (normal crit approx t15=2.131)
random.seed(7); hits=0; N=20000
for _ in range(N):
    s=[random.choice(d) for _ in range(16)]; mm=sum(s)/16; ss=(sum((x-mm)**2 for x in s)/15)**.5
    if ss>0 and mm/(ss/4)>2.131: hits+=1
print('power (bootstrap-resampled groups, centered at observed effect), 16 groups:',hits/N)
