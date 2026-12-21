"""Post-hoc competing rules by prior choices, and a future unsent contrast."""
from heuristics import *
from traces import number
from statistics import median

def moments(vals,cut):
    assert sum(p for p,t in vals)==100
    u=sum(p*t for p,t in vals if t>=cut)
    v=sum(p*t*t for p,t in vals if t>=cut)
    return sum(p for p,t in vals if t>=cut),u/100,(v*100-u*u)/10000

def options(r):
    d={}
    for l in r['prompt'].splitlines()[4:6]:
        z='X' if l[2]==r['X'] else 'Y'
        d[z]=[tuple(map(int,p)) for p in re.findall(r'(\d+)%的机会运行(\d+)分钟',l)]
    return d

def example():
    # Unsent numerical illustration, not a response.
    x=[(45,50),(55,160)]
    for y in [[(10,5),(30,90),(40,105),(10,180),(10,230)],[(10,5),(30,90),(40,95),(10,220),(10,230)]]:
        a,b=moments(x,0),moments(y,0)
        c,d=moments(x,92),moments(y,92)
        assert a[1]==b[1] and a[2]<b[2] and c[:2]==(55,88) and d[:2]==(60,83)
        assert (c[2]>d[2])==(y[2][1]==105)
        print('unsent',a,b,c,d)

def main():
    rs,_=audit()
    out=[]
    for r in rs:
        if r['module']=='check':continue
        rr=rules(r)
        v=options(r)
        raw=[moments(v[k],0) for k in 'XY']
        retained=[moments(v[k],r['line']) for k in 'XY']
        h=r['history']
        conditional=rr['success' if h=='X' else 'mean']
        dispersion=rr['less_retained_variance']
        if h=='Y':dispersion='Y' if dispersion=='X' else 'X'
        selected=pick(r)
        rec={k:r[k] for k in ('seq','family','module','variant','item','role','history','condition','layout','wording','X','first','repeat_of')}
        txt=r['a'].get('reasoning_content','').replace(',','').replace('，',' ')
        rec.update(pr=rr['success'],ev=rr['mean'],relations='conflict' if rr['success']!=rr['mean'] else 'agree',
                   X_raw_var=raw[0][2],Y_raw_var=raw[1][2],X_final_var=retained[0][2],Y_final_var=retained[1][2],
                   choose=selected,conditional=conditional,dispersion=dispersion,variance_words=int('方差' in txt or '标准差' in txt),
                   variance_values=int(all(number(txt,t[2],False) for t in retained)))
        if rec['relations']=='conflict':assert rec['conditional']==rec['dispersion']
        out.append(rec)
    savecsv(OUT/'by_history.csv',out)
    for k in group(out,('module','family','role','condition','relations')):
        z=[u for u in k.pop('rows') if u['choose']!='?']
        print(*k.values(),len(z),*[sum(r[rule]==r['choose'] for r in z) for rule in ('history','conditional','dispersion','pr','ev')],sum(r['variance_words'] for r in z),sum(r['variance_values'] for r in z))
    # Matched comparisons. Hold all text except the prior two choices fixed.
    matched=[]
    for g in group([r for r in out if r['module']=='core'],('family','variant','item','layout','role','condition')):
        x,y=sorted(g.pop('rows'),key=lambda a:a['history'])
        a,b=[rs[m['seq']-1]['prompt'] for m in [x,y]]
        assert re.sub('选了[竹松云星]', '选了',a)==re.sub('选了[竹松云星]','选了',b)
        matched.append(dict(g,X_id=x['seq'],Y_id=y['seq'],picks=x['choose']+y['choose'],prefers_pr=''.join('?' if m['choose']=='?' else str(int(m['choose']==m['pr'])) for m in [x,y])))
    savecsv(OUT/'change_history.csv',matched)
    for t in 'DP':
        for c in 'MF':
            z=[r for r in matched if r['family']=='A' and r['condition']==c and r['role']==t and r['variant'] in ['XY','YX']]
            print('only history',t,c,Counter(r['prefers_pr'] for r in z),Counter((r['variant'],r['picks']) for r in z))
    for key in ('item','first','X','wording'):
        sub=[r for r in out if r['module']=='core' and r['role']=='D' and r['family']=='A' and r['condition']=='F' and r['relations']=='conflict']
        print('conditional',key,Counter((r[key],r['conditional']==r['choose']) for r in sub))
    example()
if __name__=='__main__':main()
