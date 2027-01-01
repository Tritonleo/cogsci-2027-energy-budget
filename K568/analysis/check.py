from score import *
from tempfile import TemporaryDirectory
import itertools
def synthetic(mode):
    data=[]
    for j,b,q in verify():
        g=q['group'];fact=q['kind']=='fact'
        x=(q.get('arm')!='trap' if g.startswith('G')else q['A']==q['h'])
        if mode=='inverse':x=not x
        yn=('X' if x else 'Y')if not fact else ''
        g1=g.startswith('G')
        data.append(dict(index=j['index'],id=j['id'],group=g,test='1'if g1 else '2',stratum=str((int(g[1:])-1)//8),target=q['target'],first=q['first'],Q_unchanged=int(g1),form=q['form'],Xfirst=int(q['form']in 'AB'),Xlabel=q.get('Xlabel',''),arm=q.get('arm',''),h=q['h'],A=q.get('A',''),B=q.get('B',''),rep=j['rep'],kind=q['kind'],response=yn,state='valid',fact_correct=1 if fact else ''))
    if mode=='one':data[1]['response']='';data[1]['state']='unsettled'
    if mode=='early':
        for v in data[8:]:v.update(response='',state='unissued')
    return [{k:str(v)for k,v in z.items()}for z in data]
def test():
    for mode in ['expected','inverse','one','early']:
        with TemporaryDirectory()as td:
            path=Path(td);sample=synthetic(mode);summarize(sample,path);ix=do(sample,path,2400)
            if mode in ('expected','inverse'):
                s=1 if mode=='expected'else -1
                assert ix['C_A']['lo_pp']==100*s and ix['C']['hi_pp']==100*s
                assert ix['C_A']['p']==2/2**16 and ix['C']['p']==2/2**24
                assert ix['C_B']['p']==1 and ix['C_B']['lo_pp']==0
                assert ix['C_A']['verdict']==('positive_both'if s==1 else 'negative_both')
            elif mode=='one':
                assert abs(ix['C']['lo_pp']-4700/48)<1e-8 and ix['C']['hi_pp']==100
            else:assert ix['C_A']['lo_pp']==-100 and ix['C_A']['hi_pp']==100 and ix['C_A']['p']==1
    for k in [(0,0,0),(1,2,3,-4,0),(1,-2,-1,3,-1)]:
        assert sign_p(k)==sum(abs(sum(a*b for a,b in zip(k,x)))>=abs(sum(k))for x in itertools.product([-1,1],repeat=len(k)))/2**len(k)
    print('Synthetic scoring checks passed')
if __name__=='__main__':test()
