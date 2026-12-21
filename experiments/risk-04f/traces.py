"""Post-hoc evidence from returned text. Match literal numbers, never infer missing answers."""
from diagnostics import *
from statistics import median
def present(text,x,pct=False):
    n=f'{x:.4f}'.rstrip('0').rstrip('.')
    parts=n.split('.')
    integer=parts[0]
    body=re.escape(integer)
    if len(integer)==4:body=integer[0]+',?'+integer[1:]
    pattern=body+(r'(?:\.0+)?' if len(parts)==1 else r'\.'+parts[1]+'0*')
    return bool(re.search(r'(?<![.\d])'+pattern+(r'\s*[%％]' if pct else r'(?!\d|\.\d|\s*[%％])'),text))
def scan(q):
    d=numbers(q)
    txt=q['a'].get('reasoning_content','')
    info={k:q[k] for k in ('seq','family','module','variant','item','role','condition','history','status','choice')}
    info.update(tokens=q['a'].get('reasoning_tokens'),consistent=hit(q,'Vol') if q['history'] else None)
    for label,string in [('',txt),('_late',txt[len(txt)*3//4:])]:
        for measure in ['pr','ev','var','fv']:
            info['pair_'+measure+label]=int(all(present(string,d[z+'_'+measure],measure=='pr') for z in 'XY'))
        info['all_numbers'+label]=int(all(info['pair_'+name+label] for name in ('pr','ev','fv')))
        for feat,pattern in dict(vol='方差|标准差',prob='成功率|达线率|失败率|达标概率|通过概率|达线概率|达线的概率',mean='期望|平均',
              preference='偏好|习惯|意愿|倾向',guess='出题',cv='变异系数|变化系数|变差系数',utility='效用',higher='偏度|偏态|三阶',mad='平均绝对|绝对偏差|绝对离差').items():
            info[feat+label]=int(bool(re.search(pattern,string)))
    return info

def main():
    rs,end=audit()
    data=[scan(r) for r in enrich(rs)]
    savecsv(OUT/'traces.csv',data)
    out=[]
    for g in group([q for q in data if q['module']!='repeat' and q['status']=='valid'],('module','family','role','condition')):
        d=g.pop('rows')
        for subset in ('all','match','other'):
            z=[v for v in d if subset=='all' or (v['consistent']!=None and v['consistent']==int(subset=='match'))]
            if not z:continue
            rec=dict(g,subset=subset,n=len(z),median_tokens=median(q['tokens'] for q in z))
            for k in list(z[0])[list(z[0]).index('pair_pr'):]:rec[k]=sum(q[k] for q in z)
            out.append(rec)
            if subset=='all' or (rec['family']=='A' and rec['condition']=='F' and rec['role']=='D'):
                print(*g.values(),subset,*[rec[k] for k in ('n','median_tokens','pair_pr','pair_ev','pair_fv','pair_var','all_numbers','vol','guess','cv','mad')])
    savecsv(OUT/'trace_summary.csv',out)
if __name__=='__main__':main()
