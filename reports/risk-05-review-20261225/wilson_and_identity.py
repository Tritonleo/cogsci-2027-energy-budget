import csv, sys, io, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
rows=list(csv.DictReader(open('reports/risk-05-transfer/data/matched.csv',encoding='utf-8-sig')))
rs=[r for r in rows if r['module']=='core' and r['source']=='free' and r['role']=='D' and r['condition']=='F' and r['cell']=='R' and r['DS'] and r['Kimi']]
def wilson(k,n,z=1.96):
    p=k/n; d=1+z*z/n; c=p+z*z/(2*n); h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)); return (c-h)/d,(c+h)/d
def binom_p_ge(k,n):
    return sum(math.comb(n,i) for i in range(k,n+1))/2**n
pass_rule=lambda r,m:(r[m]==r['easy']) if r['history']=='L' else (r[m]!=r['easy'])
var_rule=lambda r,m:(r[m]==r['calmer']) if r['history']=='L' else (r[m]!=r['calmer'])
n=len(rs)
for m in ['DS','Kimi']:
    kp=sum(pass_rule(r,m) for r in rs); kv=sum(var_rule(r,m) for r in rs)
    print(m,'pass-rule consistent',kp,'/',n,[round(x,3) for x in wilson(kp,n)],'| variance-rule consistent',kv,'/',n,[round(x,3) for x in wilson(kv,n)],'one-sided p(var>=)',round(binom_p_ge(kv,n),3))
ds_pass=sum(pass_rule(r,'DS') for r in rs)/n; k_pass=sum(pass_rule(r,'Kimi') for r in rs)/n
print('expected agreement if independent:', round(ds_pass*k_pass+(1-ds_pass)*(1-k_pass),3), 'observed', sum(r['DS']==r['Kimi'] for r in rs)/n)
# identity check
dis=[r for r in rs if r['DS']!=r['Kimi']]
print('disagreements',len(dis),'; of these Kimi pass-rule',sum(pass_rule(r,'Kimi') for r in dis),'DS var-rule',sum(var_rule(r,'DS') for r in dis),'; disagreements where Kimi followed pass-rule == DS follows var-rule:', all(pass_rule(r,'Kimi')==var_rule(r,'DS') for r in dis))
# C version same stats
rc=[r for r in rows if r['module']=='core' and r['source']=='free' and r['role']=='D' and r['condition']=='F' and r['cell']=='C' and r['DS'] and r['Kimi']]
for m in ['DS','Kimi']: print('C version',m,'history-consistent (easy|L, not easy|H)',sum(pass_rule(r,m) for r in rc),'/',len(rc))
