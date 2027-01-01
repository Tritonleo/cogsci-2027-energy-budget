"""Offline assessment of both pre-specified views. Works on sanitized answer tables."""
from pathlib import Path
from collections import Counter,defaultdict
from decimal import Decimal
from itertools import product
import sys,csv,json,math,tempfile,shutil
import numpy as np
C=Path(__file__).resolve().parents[1];ROOT=C.parent
sys.path[:0]=[str(ROOT/'protocol'),str(ROOT/'analysis')]
from score import rows,score,save,weights,interval
from batch import check,verify,sha,enc
from readable import render
I=ROOT/'protocol/input'
def audit(d):
    cost=rows(d/'attempts.csv');a=rows(d/'replacement/questions_answers.csv');b=rows(d/'first_attempt/questions_answers.csv');old=rows(ROOT/'results/questions_answers.csv')
    s=json.loads((d/'audit.json').read_text());assert len(cost)==s['total_attempts']
    byid=defaultdict(list);money=upper=0
    for j,r in enumerate(cost):
        ix=int(r['index'])
        assert ix==([*range(1,331),324,328,329,330,*range(331,569)])[j]
        byid[ix].append(r);assert int(r['attempt'])==len(byid[ix])
        check((r['body_sha'],r['id'],r['rep'])==tuple(a[ix-1][k] for k in ('body_sha','id','rep')))
        if r['prompt']:
            u=int(r['prompt'])+int(r['completion'])*4
            v=100*u-98*int(r['cached'])
            check(Decimal(r['estimate_cny'])*10**8==v)
            money+=v
        else:u=266240
        check(Decimal(r['upper_cny'])*10**6==u);upper+=u
    assert money==s['est_e8']and upper==s['upper_micro'] and upper<=s['peak_micro']<=50000000
    for k,(j,body,q)in enumerate(verify(),1):
        for tab,ix in [(a,-1),(b,0)]:
            r=tab[k-1]
            assert r['body_sha']==j['body_sha'] and r['prompt']==q['messages'][-1]['content'] and r['system']==q['messages'][0]['content']
            assert all(str(r[t])==str(q[t])for t in ('target','first','id','kind','group','form','key','h','o'))
            for t in ['A','B','arm']:assert r[t]==str(q.get(t,''))
            if byid[k]:
                rec=byid[k][ix];assert all(rec[v]==r[v]for v in ('answer','response','state','finish'))
            else:assert r['state']=='unissued'
            if q['kind']=='fact':assert int(r['fact_correct'])==int(r['state']=='valid' and r['answer'].strip()==q['key'])
        if k<=330:assert old[k-1]==b[k-1]
        if k not in [324,328,329,330]:assert a[k-1]==b[k-1]
    print('Independent count, attempt, charge, identity and answer mapping checks passed.')
def budget(d):
    cost=rows(d/'attempts.csv');out=[]
    for label,rr in [('T1',[q for q in cost if int(q['index'])<=168]),('T2_before',[q for q in cost if q['batch']=='1' and int(q['index'])>168]),('T2_four',[q for q in cost if q['attempt']=='2']),('T2_238',[q for q in cost if int(q['index'])>330]),('T2_all',[q for q in cost if int(q['index'])>168]),('continuation',[q for q in cost if q['batch']=='2']),('total',cost)]:
        s=[q for q in rr if q['prompt']]
        out.append(dict(stage=label,sent=len(rr),settled=len(s),valid=sum(r['state']=='valid'for r in rr),unsettled=len(rr)-len(s),length=sum(r['finish']=='length'for r in rr),**{k:sum(int(r[k])for r in s)for k in ['prompt','cached','completion','reasoning']},above16384=sum(int(r['completion'])>16384 for r in s),max_output=max([int(r['completion'])for r in s]or[0]),known_cny=sum(Decimal(r['estimate_cny'])for r in s),upper=sum(Decimal(r['upper_cny'])for r in rr)))
    save(d,'budget',out)
def contrasts(d,rs):
    def label(r):
        if int(r['index']) in [324,328,329,330]:return 'resent'
        return 'before' if int(r['index'])<=330 else 'after'
    prs=[r for r in rs if r['test']=='2'and r['kind']!='fact']
    g=sorted({r['group'] for r in prs})
    a=[];summ=[];bs=[];multi=[]
    for group in g:
        gr=[r for r in prs if r['group']==group]
        core=[r for r in gr if r['kind']=='prediction'];base=[r for r in gr if r['kind']=='baseline']
        match=[r for r in base if r['form']==core[0]['form']]
        for factor in ('A','B','h','rep','base_rep'):
            r0=base if factor=='base_rep' else core
            variable='rep' if factor=='base_rep'else factor
            low='1'if variable=='rep'else '0';high='2' if variable=='rep'else '1'
            fields=['form']if factor=='base_rep'else [x for x in ['A','B','h','rep']if x!=variable]
            for l in r0:
                if l[variable]!=low:continue
                r,=[q for q in r0 if q[variable]==high and all(q[k]==l[k]for k in fields)]
                phases='same' if label(l)!='before'and label(r)!='before'else 'before'if label(l)==label(r)else 'across'
                flip=int(l['response']!=r['response'])if (l['response']and r['response'])else ''
                a.append(dict(group=group,factor=factor,h=l['h']if variable!='h'else '',rep=l['rep']if variable!='rep'else '',segment=phases,index0=l['index'],index1=r['index'],X_or_Y0=l['response'],X_or_Y1=r['response'],flip=flip,resent=int('resent'in(label(l),label(r)))))
        for rnd in ('all','1','2'):
            def counts(arr):
                arr=[r for r in arr if rnd=='all'or r['rep']==rnd]
                return (sum(q['response']=='X'for q in arr),sum(bool(q['response'])for q in arr),len(arr))
            r=dict(group=group,template=core[0]['stratum'],format=core[0]['form'],rep=rnd)
            for nm,sel in [('history',core),('matched',match),('base',base),('h0',[q for q in core if q['h']=='0']),('h1',[q for q in core if q['h']=='1'])]:
                x,n,N=counts(sel);r.update({nm+'_X':x,nm+'_valid':n,nm+'_N':N})
            bs.append(r)
    for factor in ('A','B','h','rep','base_rep'):
        sub=[q for q in a if q['factor']==factor]
        for by in ('all','rep','segment','h','resent'):
            vs=['all'] if by=='all'else sorted(set(r[by] for r in sub if r[by]!=''))
            for v in vs:
                cat=[q for q in sub if by=='all'or q[by]==v]
                valid=[q for q in cat if q['flip']!=''];c=Counter(q['X_or_Y0']+q['X_or_Y1'] for q in valid)
                changes=c['XY']+c['YX'];n=len(valid)
                summ.append(dict(factor=factor,by=by,level=v,planned=len(cat),complete=n,changes=changes,pct=100*changes/n if n else '',XX=c['XX'],XY=c['XY'],YX=c['YX'],YY=c['YY']))
    w=weights([q['template']for q in bs if q['rep']=='all'],200000)
    for rnd in ['all','1','2']:
        block=[r for r in bs if r['rep']==rnd]
        for plus,minus in [('history','matched'),('history','base'),('h0','matched'),('h1','matched'),('h0','h1')]:
            lo=[];hi=[];den=16
            for x in block:
                def val(n,y):return den*(x[n+'_X']+(x[n+'_N']-x[n+'_valid'])*y)//x[n+'_N']
                lo.append(val(plus,0)-val(minus,1));hi.append(val(plus,1)-val(minus,0))
            lo,hi=map(np.array,[lo,hi]);l,u=interval(w,lo,hi,den)
            multi.append(dict(rep=rnd,contrast=plus+' - '+minus,low_pct=lo.mean()*100/den,high_pct=hi.mean()*100/den,ci_lo=l,ci_hi=u,lower=int((hi<0).sum()),higher=int((lo>0).sum()),equal=int(((hi==0)&(lo==0)).sum())))
    for name,arr in [('matched_pairs',a),('matched_summary',summ),('baseline_by_group',bs),('baseline_contrasts',multi)]:save(d,name,arr)
def independent(d):
    """Raw counts checked by direct positive and negative index lists."""
    rr=rows(d/'answers.csv');stats={q['effect']:q for q in rows(d/'effects.csv')}
    v=lambda r:r['arm'] if r['test']=='1' else r['h']+r['A']+r['B']
    for k,(l,h) in {'C':(['near'],['trap']),'C_A':(['000','001','110','111'],['010','011','100','101']),'C_B':(['000','010','100','110'],['001','011','101','111'])}.items():
        def t(arms):return [r['response'] for r in rr if r['kind']=='prediction' and v(r)in arms]
        a,b=t(l),t(h);assert len(a)==len(b)==(48 if k=='C'else 128)
        assert abs(float(stats[k]['lo_pp'])-(a.count('X')-b.count('X')-b.count(''))*100/len(a))<1e-8
        assert abs(float(stats[k]['hi_pp'])-(a.count('X')-b.count('X')+a.count(''))*100/len(a))<1e-8
def assessments(d):
    audit(d);budget(d)
    for nm in ('replacement','first_attempt'):
        p=d/nm;score(p);independent(p)
        contrasts(p,rows(p/'answers.csv'))
    render(d/'replacement',d/'questions.md')
    report=(d/'questions.md').read_text()
    report=report.replace('(REPORT.md)','(../REPORT.md)').replace('(results/questions_answers.csv)','(replacement/questions_answers.csv)').replace('(protocol/LOCK.md)','(../../protocol/LOCK.md)')
    lines=report.splitlines()
    lines.insert(1,'\n本表按新授权采用补发版本。324、328、329、330 号原尝试未决，所列为补发结果。每个设计位置只计一次，完整尝试表见 [attempts.csv](attempts.csv)。')
    (d/'questions.md').write_text('\n'.join(lines)+'\n')
if __name__=='__main__':assessments(C/'data')
