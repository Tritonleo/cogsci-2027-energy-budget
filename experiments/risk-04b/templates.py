"""Descriptive follow-ups on bundled templates. Only z toggles within a matched pair."""
from collections import defaultdict,Counter
from questions import OUT,storecsv,ref
from score import get,ITEMS
import re,statistics
def run(qs):
    rows=[]; groups=defaultdict(list); paired=defaultdict(dict)
    for q in qs:
        if q['group']!='core' or q['repeat_of']:continue
        a=q['a']; text=a['reasoning_content'];w=q['wording']
        assert ('维护' in q['prompt'].splitlines()[3])==(w==0)
        m=int(bool(re.search('今晚.{0,8}(?:维护|锁)|(?:维护|锁).{0,8}今晚',text[-1500:])))
        row=dict(seq=q['seq'],role=q['role'],time=q['when'],template=w,history=q['z'],choice=q['res'],item=q['item'],
                 position=q['first'],tokens=a['reasoning_tokens'],cooccur=m)
        rows.append(row)
        groups[q['role'],q['when'],w,'ALL'].append(row)
        for k in (q['item'],q['item'][0],str(q['cost_s'])):groups[q['role'],q['when'],w,k].append(row)
        paired[q['role'],q['when'],w,q['item'],q['version'],q['cost_s']][q['z']]=q
    out=[]
    for (r,t,w,g),block in sorted(groups.items()):
        vx,vy=[Counter(v['choice'] for v in block if v['history']==z) for z in 'XY']
        n=len(block)//2; assert sum(vx.values())==sum(vy.values())==n
        d=vx['X']-vy['X']
        out.append(dict(role=r,when=t,template=w,group=g,each=n,XifX=vx['X'],validX=n-vx['?'],XifY=vy['X'],validY=n-vy['?'],
            low=(d-vy['?'])/n,high=(d+vx['?'])/n,cooccur=sum(i['cooccur'] for i in block),median_rt=statistics.median(i['tokens'] for i in block)))
    tab=[]
    for (r,t,w,k,v,c),pair in sorted(paired.items()):
        x,y=pair['X'],pair['Y']
        assert all((a==b)==(i!=3) for i,(a,b) in enumerate(zip(x['prompt'].splitlines(),y['prompt'].splitlines())))
        tab.append(dict(role=r,when=t,template=w,item=k,version=v,cost=c,qx=x['seq'],qy=y['seq'],answer_x=x['res'],answer_y=y['res']))
    storecsv('template_pairs.csv',tab);storecsv('template_summary.csv',out);storecsv('template_text.csv',rows)
if __name__=='__main__':run(get())
