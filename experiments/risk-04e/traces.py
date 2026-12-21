"""Exploratory strings and exact-number mentions. No inference from missing answers."""
from diagnostics import *
from statistics import median
def number(text,amount,percent):
    a=f'{amount:g}'
    # A literal mention is not evidence of a correct calculation.
    suffix=r'(?:\.0+)?' if '.' not in a else '0*'
    needle=r'(?<![\d.])'+re.escape(a)+suffix
    if percent:
        return bool(re.search(needle+r'\s*[%％]',text))
    return bool(re.search(needle+r'(?![\d.])(?!\s*[%％])',text))
def pair(text,x,y,percent):
    return int(number(text,x,percent) and number(text,y,percent))
def numeric(r):
    d=numbers(r)
    q=r['a'].get('reasoning_content','')
    rec={}
    for suffix,text in [('',q),('_late',q[3*len(q)//4:])]:
        rec['two_prob'+suffix]=pair(text,d['X_pct'],d['Y_pct'],True)
        rec['two_ev'+suffix]=pair(text,d['X_ev'],d['Y_ev'],False)
        rec['both'+suffix]=rec['two_prob'+suffix]*rec['two_ev'+suffix]
    return rec

def main():
    rs,end=audit()
    index=make(rs)
    for r,u in zip(rs,index):
        u.update(numeric(r))
        if u['family']=='A':u['contrast']='冲突' if u['pr']!=u['ev'] else '同向'
        if u['family']=='G':u['contrast']='保底' if u['variant']=='G' else '非保底'
        if u['family']=='B':u['contrast']=u['variant']
    savecsv(OUT/'trace_features.csv',index)
    out=[]
    nums=['two_prob','two_ev','both']
    for g in group([u for u in index if isok(u) and u['module']!='repeat'],('family','condition','role','contrast')):
        z=g.pop('rows')
        for alt in ['all','success','amount']:
            if alt!='all' and g['contrast']!='冲突':continue
            v=[u for u in z if alt=='all' or metric(u,'pr' if alt=='success' else 'ev')]
            if not v:continue
            d=dict(g,chosen=alt,n=len(v),med_tokens=median(u['tokens'] for u in v))
            for key in [*features,*nums]:
                for suffix in ('','_late'):
                    k=key+suffix;d[k]=sum(u[k] for u in v)
            out.append(d)
            if d['contrast'] in ('冲突','保底','非保底') or d['role'] in 'RE':
                print(*g.values(),alt,*[d[k] for k in ('n','med_tokens','pass','kept_mean','sure','two_prob','two_ev','both','pref','intend','respect')])
    savecsv(OUT/'trace_summary.csv',out)
if __name__=='__main__':main()
