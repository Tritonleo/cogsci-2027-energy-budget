"""Post hoc leak and length checks, same stored text and same encoders."""
from predict import *
from trace import resultnums
import itertools
def mask(t):
    # Remove phrases that might state a choice, as a sensitivity test, not proof of independence.
    sentences=re.split('[。，！？!?；;：:\n]+',t)
    return clean('。'.join(s for s in sentences if not re.search(r'[选答择倾愿要采偏决支持]',s)))
def main():
    data,pairs=get()
    cases=switched(data,pairs)
    # Additional 60 second analysis tests a new value of cost, and a disjoint bank of numbers.
    rows=[];transfer=[]
    for mode in ['base','trimmed']:
        for z in data.values():
            z['redacted']=(clean if mode=='base' else mask)(z['t'])
        universe=[z for z in data.values() if z['style']=='R' and not z['repeat'] and len(z['redacted'])>=160]
        for trainbank in ['L','N']:
            train=[z for z in universe if z['bank']==trainbank and z['seconds']=='6']
            for task in ['opening_80','ending_80','preend_80','chars']:
                score=fit(train,task)
                for c in ['6','60']:
                    target=[z for z in universe if z['bank']!=trainbank and z['seconds']==c]
                    v=score(target)
                    a=[z['x'] for z in target]
                    # Within an item: number of concordant response pairs, with ties receiving half credit.
                    scores=[]
                    for i,j in itertools.product(range(len(a)),repeat=2):
                        if a[i] and not a[j] and target[i]['item']==target[j]['item']:
                            scores.append((1 if v[i]>v[j] else .5 if v[i]==v[j] else 0))
                    rows.append(dict(mode=mode,train=trainbank,test=target[0]['bank'],seconds=c,
                        feature=task,n_train=len(train),n_test=len(target),n_X=sum(a),auc=round(auc(a,v),4),
                        in_item_pairs=len(scores),in_item_auc=round(float(np.mean(scores)),4)))
                if trainbank=='N':
                    pp=[pr for pr in cases if min(len(data[n]['redacted']) for n in pr)>=160]
                    scored=score([data[n] for pr in pp for n in pr]).reshape(-1,2)
                    hits=[(s[0]-s[1])*(1 if data[pr[0]]['x'] else -1) for s,pr in zip(scored,pp)]
                    transfer.append(dict(mode=mode,feature=task,n=len(pp),concordant=sum(w>0 for w in hits),tied=sum(w==0 for w in hits)))
    write('sensitivity.csv',rows);write('transfer_lengths.csv',transfer)
    for r in rows:
        if r['seconds']=='6' or r['mode']=='base':print(*r.values())
    for r in transfer:print(*r.values())
if __name__=='__main__':main()
