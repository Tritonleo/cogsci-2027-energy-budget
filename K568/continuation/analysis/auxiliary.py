"""Secondary descriptions and planned conditional model-family weights. Not a new primary test."""
from analyse import *
import ast
def cond(folder):
    full=rows(folder/'answers.csv')
    dd={(q['group'],int(q['h']),int(q['A'])):(json.loads(q['X_full']),json.loads(q['Y_full']))for q in rows(I/'audit_braid.csv')if q['B']=='0'}
    forecasts={(q['group'],q['model']):q for q in rows(I/'forward_braid.csv')}
    def coeff(g,h):
        rates={'null':{'A invariant':0.0},'nearest':{},'margin':{}}
        def logit(p):
            p=min(.995,max(.005,p))
            return math.log(p/(1-p))
        def add(name,p,q):
            rates['margin'][name]=min(12,max(-12,logit(q)-logit(p)))
        for q in (.525,.55,.575,.6,.65,.7,.75,.8,.85,.9,.95):
            rates['nearest'][str(q)]=(2*h-1)*2*logit(q)
        for beta in [.01,.025,.05,.075,.10,.15,.2]:
            def p(a):
                x,y=dd[g,h,a]
                L=sum(math.log1p(math.exp(-beta*v))-math.log1p(math.exp(-beta*u))for u,v in zip(x,y))
                return 1/(1+math.exp(-L))
            add(str(beta),p(0),p(1))
        for tag in ('logistic','logistic_lapse'):
            r=forecasts[g,tag];add(tag,float(r[f'H{h}A0']),float(r[f'H{h}A1']))
        return rates
    obs=[q for q in full if q['test']=='2'and q['kind']=='prediction']
    js=sorted({(q['group'],q['h'],q['B']) for q in obs})
    detail=[];ll=Counter();n_valid=n_info=0
    for g,h,b in js:
        v=[q for q in obs if q['group']==g and q['h']==h and q['B']==b and q['state']=='valid']
        if len(v)!=4:continue
        k=sum(q['A']=='1'and q['response']=='X' for q in v);n=sum(q['response']=='X'for q in v)
        n_valid+=1;n_info+=int(0<n<4)
        for family,table in coeff(g,int(h)).items():
            for model,w in table.items():
                def mass(t):return math.comb(2,t)*math.comb(2,n-t)*math.exp(w*t)
                p=mass(k)/sum(mass(t)for t in range(max(0,n-2),min(2,n)+1))
                ll[family,model]+=math.log(p)
    if not n_valid:return
    mx=max(ll.values())
    w={};b=[]
    for f in ('null','nearest','margin'):
        weights=[]
        for (family,model),l in ll.items():
            if family!=f:continue
            weights.append(math.exp(l-mx))
            detail.append(dict(family=f,model=model,log_conditional_likelihood=l))
        w[f]=sum(weights)/len(weights)
    for f,v in w.items():b.append(dict(family=f,weight=v/sum(w.values()),relative_to_null=v/w['null'],valid_blocks=n_valid,informative_blocks=n_info))
    save(folder,'conditional_models',detail);save(folder,'families',b)
def pair_excess(folder):
    # Mean disagreement over four cross-pairs minus average of two within-cell repeat disagreements.
    # For independent Bernoulli responses expectation is the squared response-probability shift.
    rs=rows(folder/'answers.csv');ans=[q for q in rs if q['kind']=='prediction'and q['test']=='2'];effects=[]
    for factor in ['A','B','h']:
        labs=sorted({(q['group'],*[q[k]for k in ('A','B','h') if k!=factor])for q in ans})
        local=[]
        for g,v1,v2 in labs:
            seg=[q for q in ans if q['group']==g and [q[k]for k in ('A','B','h')if k!=factor]==[v1,v2] and q['state']=='valid']
            if len(seg)!=4:continue
            a,b=[[r['response']for r in seg if r[factor]==l] for l in ['0','1']]
            d=sum(x!=y for x,y in product(a,b))/4
            same=(int(a[0]!=a[1])+int(b[0]!=b[1]))/2
            local.append(dict(factor=factor,group=g,template=seg[0]['stratum'],cross=d,same=same,excess=d-same))
        if not local:continue
        for k in ['cross','same','excess']:
            keys=sorted({q['group'] for q in local})
            vec=np.array([np.mean([q[k]for q in local if q['group']==g])for g in keys])
            strata=[next(q['template']for q in local if q['group']==g)for g in keys]
            w=weights(strata,200000)
            ci=interval(w,vec,vec,1)
            effects.append(dict(factor=factor,metric=k,blocks=len(local),groups=len(keys),pct=100*vec.mean(),ci_lo=ci[0],ci_hi=ci[1]))
    if effects:save(folder,'repeat_adjusted',effects)
def summarize_period(folder):
    qq=rows(folder/'answers.csv');out=[]
    for k in ['prediction','baseline']:
        v=[q for q in qq if q['test']=='2'and q['kind']==k]
        pairs=defaultdict(dict)
        for q in v:pairs[q['id']][q['rep']]=q
        for title in ['across','same','resent','same_excl_resent','all']:
            def select(q):
                i=int(q['1']['index'])
                return dict(across=i<=330 and i not in [324,328,329,330],same=i>330 or i in [324,328,329,330],resent=i in [324,328,329,330],same_excl_resent=i>330,all=True)[title]
            data=[q for q in pairs.values() if select(q)and q['1']['response']and q['2']['response']]
            if not data:continue
            n=len(data);x1=sum(q['1']['response']=='X'for q in data);x2=sum(q['2']['response']=='X'for q in data)
            xy=sum(q['1']['response']=='X'and q['2']['response']=='Y'for q in data)
            yx=sum(q['1']['response']=='Y'and q['2']['response']=='X'for q in data)
            out.append(dict(kind=k,period=title,n=n,X1=x1,X2=x2,XY=xy,YX=yx,shift_pp=(x2-x1)*100/n,change_pct=(xy+yx)*100/n))
    if out:save(folder,'time_pairs',out)
def extra(d):
    for sub in ['first_attempt','replacement']:
        p=d/sub;cond(p);pair_excess(p);summarize_period(p)
if __name__=='__main__':extra(C/'data')
