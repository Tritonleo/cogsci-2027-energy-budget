"""Additional descriptions. The order split, heterogeneity and repeat contrasts are exploratory."""
from analyse import *
def diagnostics(d):
    p=d/'replacement'
    q=rows(p/'answers.csv');v=rows(p/'pairs.csv')
    first=rows(p/'baseline_by_group.csv');g=[r for r in first if r['rep']=='all']
    if any(int(r['history_valid'])!=16 or int(r['base_valid'])!=8 for r in g):return
    bs=[];dd=[]
    for z in g:
        code=z['group'];f=z['format'];m='甲乙'if f in 'AD' else '乙甲'
        reps=[r for r in v if r['group']==code]
        core=[r for r in reps if r['kind']=='prediction']
        bas=[r for r in reps if r['kind']=='baseline']
        def flips(rr):return sum(int(r['flip'])for r in rr)
        h=int(z['history_X']);x=int(z['base_X']);match=int(z['matched_X'])
        xm=int(next(r['flip'] for r in bas if r['form']==f))
        b=dict(group=code,template=z['template'],form=f,order=m,core_x=h,match_x=match,base_x=x,matched_pp=100*(h/16-match/2),allforms_pp=100*(h/16-x/8),flip_core=flips(core),flip_matched=xm,flip_base=flips(bas),flip_matched_pp=100*(flips(core)/8-xm),flip_allforms_pp=100*(flips(core)/8-flips(bas)/4))
        bs.append(b)
    for attr,vals in [('all',['all']),('order',['甲乙','乙甲']),('template',['N02','N04'])]:
        for val in vals:
            s=[x for x in bs if attr=='all'or x[attr]==val]
            w=weights([t['template']for t in s],200000)
            for nm in ['matched_pp','allforms_pp','flip_matched_pp','flip_allforms_pp']:
                vec=np.array([x[nm] for x in s])
                ci=np.quantile((w@vec)/len(vec),[.025,.975])
                dd.append(dict(split=attr,value=val,contrast=nm,n=len(s),mean_pp=vec.mean(),ci_lo=ci[0],ci_hi=ci[1],lower=sum(vec<0),same=sum(vec==0),higher=sum(vec>0)))
    save(p,'diagnostic_groups',bs);save(p,'diagnostic_summary',dd)
    br=[]
    for name,arm in [('T1','1'),('T2','2')]:
        vv=[r for r in q if r['test']==arm and r['kind']=='prediction']
        if arm=='1':
            ind={(r['group'],r['arm']):r for r in rows(I/'t1_validation.csv')}
            models={'always X':lambda r:'X','path':lambda r:'X','threshold':lambda r:ind[r['group'],r['arm']]['threshold'],'L1':lambda r:ind[r['group'],r['arm']]['nearest'],'logL1':lambda r:ind[r['group'],r['arm']]['log_nearest']}
        else:
            ct={(r['group'],r['h'],r['A'],r['B']):r for r in rows(I/'audit_braid.csv')}
            def cx(r):return ct[r['group'],r['h'],r['A'],r['B']]
            models={'always X':lambda r:'X','always Y':lambda r:'Y','two_type_sign':lambda r:'X'if r['h']=='0'else 'Y','threshold':lambda r:'Y'if int(cx(r)['cross'])else 'X','L1':lambda r:'X'if float(cx(r)['raw_X'])<float(cx(r)['raw_Y'])else 'Y','logL1':lambda r:'X'if float(cx(r)['log_X'])<float(cx(r)['log_Y'])else 'Y'}
        for nm,fn in models.items():
            y=[fn(r)for r in vv]
            br.append(dict(test=name,model=nm,n=len(y),Xpred=y.count('X'),agreement=sum(fn(r)==r['response']for r in vv)))
    save(p,'reference_agreement',br)
if __name__=='__main__':diagnostics(C/'data')
