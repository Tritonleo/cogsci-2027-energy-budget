"""Condition on the full rewrite +6 s. No answer fields are passed into the feature encoders."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from source import *

def clean(t):
    t=re.sub(r'\s+','',t)
    t=re.sub('[甲乙同]','□',t)
    return re.sub('[0-9０-９]','#',t)
def auc(labels,scores):
    # Include both ranks in ties with weight 1/2.
    return float(roc_auc_score(labels,scores))
def fit(data,feature):
    if feature in ('chars','tokens','runtime_first'):
        return lambda rows:np.array([len(r['redacted']) if feature=='chars' else int(r['reasoning_tokens']) if feature=='tokens' else float(r['runtime_first']) for r in rows])
    w=int(feature.split('_')[1])
    transform={'opening':lambda t:t[:w],'ending':lambda t:t[-w:],
        'preend':lambda t:t[-2*w:-w]}[feature.split('_')[0]]
    render=lambda r:transform(r['redacted'])
    enc=TfidfVectorizer(analyzer='char',ngram_range=(2,4),min_df=2,sublinear_tf=True,norm='l2',lowercase=False)
    A=enc.fit_transform([render(r) for r in data])
    model=LogisticRegression(C=1,class_weight='balanced',solver='liblinear',random_state=20261220,max_iter=1000)
    model.fit(A,[r['x'] for r in data])
    return lambda rows:model.decision_function(enc.transform([render(r) for r in rows]))
def main():
    d,p=get()
    f={int(r['seq']):r for r in table(OUT/'features.csv')}
    for r in d.values():
        r['redacted']=clean(r['t'])
        r['runtime_first']=f[r['n']]['first']=='runtime'
    data=[r for r in d.values() if r['style']=='R' and r['seconds']=='6' and not r['repeat']]
    assert len(data)==96 and sum(r['x'] for r in data)==31
    changes=switched(d,p)
    result=[];scores=[];pairscores=[]
    def run(train,test,tag,task):
        assert not set(r['item'] for r in train)&set(r['item'] for r in test)
        score=fit(train,task)
        s=score(test)
        for r,v in zip(test,s):scores.append(dict(test=tag,feature=task,seq=r['seq'],item=r['item'],actual=r['code'],score=float(v)))
        labels=np.array([r['x'] for r in test])
        rng=np.random.default_rng(20261220)
        ids=sorted(set(r['item'] for r in test))
        idx={i:np.array([j for j,r in enumerate(test) if r['item']==i]) for i in ids}
        # Compute a cluster bootstrap from positive-vs-negative comparisons per pair of items.
        wins=np.zeros((len(ids),len(ids)));cnt=wins.copy()
        for i,a in enumerate(ids):
            sa=s[idx[a]][labels[idx[a]]==1]
            for j,b in enumerate(ids):
                sb=s[idx[b]][labels[idx[b]]==0]
                dif=sa[:,None]-sb[None,:]
                cnt[i,j]=dif.size;wins[i,j]=(dif>0).sum()+0.5*(dif==0).sum()
        weights=rng.multinomial(len(ids),[1/len(ids)]*len(ids),size=5000)
        total=((weights@cnt)*weights).sum(axis=1)
        ok=total>0
        draws=((weights@wins)*weights).sum(axis=1)[ok]/total[ok]
        est=auc(labels,s)
        assert abs(est-wins.sum()/cnt.sum())<1e-9
        spread=np.quantile(draws,[.025,.975])
        result.append(dict(test=tag,feature=task,n_train=len(train),n_test=len(test),n_X=int(sum(labels)),auc=round(est,4),
                         lower=round(spread[0],4),upper=round(spread[1],4)))
        if tag=='N_to_L':
            flat=[d[z] for pair in changes for z in pair]
            assert all(r['bank']=='L' for r in flat)
            pred=score(flat)
            good=[]
            for j,(a,b) in enumerate(changes):
                hi,lo=(a,b) if d[a]['x'] else (b,a)
                u,v=(pred[2*j],pred[2*j+1]) if a==hi else (pred[2*j+1],pred[2*j])
                verdict=int(u>v)-int(u<v)
                good.append(verdict)
                pairscores.append(dict(feature=task,X_seq=hi,tie_seq=lo,X_score=u,tie_score=v,rank=verdict))
            print('matched transfer',task,Counter(good))
    for origin in ['L','N']:
        train=[r for r in data if r['bank']==origin]
        test=[r for r in data if r['bank']!=origin]
        assert min(len(z['redacted']) for z in data)>=160
        for feature in ['runtime_first','chars','tokens','opening_80','ending_80','preend_80']:
            run(train,test,origin+'_to_'+test[0]['bank'],feature)
        for w in [160,300]:
            tr=[r for r in train if len(r['redacted'])>=2*w]
            te=[r for r in test if len(r['redacted'])>=2*w]
            for feature in ['chars','opening_'+str(w),'ending_'+str(w)]:
                run(tr,te,origin+'_to_'+test[0]['bank']+'_min'+str(2*w),feature)
    write('prediction.csv',result);write('scores.csv',scores);write('transfer.csv',pairscores)
    for r in result:print(*r.values())
if __name__=='__main__':main()
