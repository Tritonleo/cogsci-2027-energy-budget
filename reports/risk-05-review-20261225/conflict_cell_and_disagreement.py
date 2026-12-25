import csv, sys, io, math, random, collections
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
rows = list(csv.DictReader(open('reports/risk-05-transfer/data/matched.csv', encoding='utf-8-sig')))
core=[r for r in rows if r['module']=='core']
def sel(**kw): return [r for r in core if all(r[k]==v for k,v in kw.items())]
def valid(rs,m): return [r for r in rs if r[m]]
# group id from menu e.g. '1.04' -> group '1'? check
print(collections.Counter(r['menu'].split('.')[0] for r in core).most_common(5), len(set(r['menu'] for r in core)))
# paired by menu (group x format): R free D F  L vs H
def paired(model, src, role, cond, cell, attr):
    out=[]
    by=collections.defaultdict(dict)
    for r in sel(source=src,role=role,condition=cond,cell=cell):
        if r[model]: by[r['menu']][r['history']]=int(r[model]==r[attr])
    return by
for model in ['DS','Kimi']:
    for src in ['free','random']:
        by=paired(model,src,'D','F','R','calmer')
        both=[(v['L'],v['H']) for v in by.values() if 'L' in v and 'H' in v]
        LL=sum(a for a,b in both); HH=sum(b for a,b in both)
        # sign test over groups: calmer under L but not H (variance-matching) vs reverse
        vm=sum(1 for a,b in both if a==1 and b==0); rv=sum(1 for a,b in both if a==0 and b==1)
        same_c=sum(1 for a,b in both if a==b==1); same_e=sum(1 for a,b in both if a==b==0)
        print(f"{model:5} {src:6} R/F/D calmer: L {LL}/{len(both)} H {HH}/{len(both)}; groups var-matching(L calm,H not)={vm}, reverse={rv}, always-calm={same_c}, always-easy={same_e}")
# bootstrap CI of calmer(L)-calmer(H) DS and Kimi (groups as unit)
random.seed(1)
def boot(model,src):
    by=paired(model,src,'D','F','R','calmer')
    both=[(v['L'],v['H']) for v in by.values() if 'L' in v and 'H' in v]
    d=[a-b for a,b in both]
    est=sum(d)/len(d)
    bs=sorted(sum(random.choice(d) for _ in d)/len(d) for _ in range(5000))
    return est,bs[125],bs[4875],len(d)
for m in ['DS','Kimi']:
    print(m,'R/F/D variance-match effect (calmer|L - calmer|H):', [round(x,3) if isinstance(x,float) else x for x in boot(m,'free')])
# C version effect for comparison
for m in ['DS','Kimi']:
    by=paired(m,'free','D','F','C','calmer')
    both=[(v['L'],v['H']) for v in by.values() if 'L' in v and 'H' in v]
    print(m,'C/F/D calmer|L - calmer|H', sum(a-b for a,b in both)/len(both), len(both))
# Mechanical 32/34 argument: in R/F/D disagreements; show Kimi follows pass rule
rs=[r for r in sel(source='free',role='D',condition='F',cell='R') if r['DS'] and r['Kimi']]
dis=[r for r in rs if r['DS']!=r['Kimi']]
print('R/F/D valid pairs',len(rs),'disagree',len(dis))
kim_pass_rule=lambda r:(r['Kimi']==r['easy']) if r['history']=='L' else (r['Kimi']!=r['easy'])
print('Kimi follows pass-matching rule (L->easy,H->not easy):', sum(kim_pass_rule(r) for r in rs),'/',len(rs))
print('among disagreements, Kimi follows it:',sum(kim_pass_rule(r) for r in dis),'/',len(dis))
vm=lambda r,m:(r[m]==r['calmer']) if r['history']=='L' else (r[m]!=r['calmer'])
print('among disagreements DS variance-matching:',sum(vm(r,'DS') for r in dis),'/',len(dis))
# permutation null: DS choices shuffled across history labels (history-blind DS): expected # of disagreements 'DS var-matching'
random.seed(2)
ds=[r['DS'] for r in rs]
cnt=[]
for _ in range(5000):
    sh=ds[:]; random.shuffle(sh)
    c=0;t=0
    for r,d in zip(rs,sh):
        if d!=r['Kimi']:
            t+=1
            rr=dict(r); rr['DS']=d
            c+=vm(rr,'DS')
    cnt.append((c,t))
print('null (DS choices permuted over items): mean var-matching share among disagreements', sum(c for c,t in cnt)/sum(t for c,t in cnt))
# overall DS marginal in R/F/D
print('DS calmer rate overall R/F/D', sum(r['DS']==r['calmer'] for r in rs)/len(rs))

