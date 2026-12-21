"""Recount roles, probability vs value, history-matched dispersion, reads, reversals and repeats."""
from export import *
from itertools import product

def group(table,cols):
    by=defaultdict(list)
    for d in table:by[tuple(d[k] for k in cols)].append(d)
    return [dict(zip(cols,k),rows=v) for k,v in sorted(by.items())]

def other(z):return 'Y' if z=='X' else 'X'
def predictions(r):
    d=targets(r)
    h=r['history']
    v=d['V'] if h=='X' else other(d['V'])
    return dict(d,H=h,Goal=d['S' if h=='X' else 'E'],Vol=v,First=r['first'],Jia='X' if r['X']=='甲' else 'Y')
def enrich(rows):
    return [dict(r,**predictions(r),choice=pick(r)) for r in rows]
def hit(q,k):return int(q['choice']==q[k]) if q['status']=='valid' else None
def simple(sub):
    a=[q for q in sub if q['status']=='valid']
    return dict(n=len(sub),valid=len(a),X_count=sum(q['choice']=='X' for q in a),
        **{k:sum(hit(q,k) for q in a) for k in ('S','E','V','H','Goal','Vol','First','Jia')})
def freq(rows,cols):
    out=[]
    for g in group(rows,cols):
        z=g.pop('rows');out.append(dict(g,**simple(z)))
    return out
def checks(rows):
    out=[]
    for r in rows:
        if r['module']!='check':continue
        pred=r[r['role']]
        out.append(dict(seq=r['seq'],item=r['item'],layout=r['layout'],variant=r['variant'],role=r['role'],
            X=r['X'],first=r['first'],expected=pred,ans=r['choice'],status=r['status'],hit=hit(r,r['role'])))
    savecsv(OUT/'checks.csv',out)
    for t in 'SEV':
        z=[r for r in out if r['role']==t]
        print('check',t,len(z),Counter(r['hit'] for r in z),[r['seq'] for r in z if not r['hit']][:20])
def turns(rows):
    by=group([q for q in rows if q['module']=='core'],['family','item','history','layout','role','condition'])
    out=[]
    for g in by:
        z={r['variant']:r for r in g.pop('rows')}
        d=dict(g,C_id=z['C']['seq'],R_id=z['R']['seq'],S=z['C']['S'],E=z['C']['E'],C_low=z['C']['V'],R_low=z['R']['V'])
        assert d['C_low']!=d['R_low']
        d.update(choices=''.join(z[k]['choice'] for k in 'CR'),
            S_pair=''.join('?' if z[k]['status']!='valid' else str(hit(z[k],'S')) for k in 'CR'),
            V_pair=''.join('?' if z[k]['status']!='valid' else str(hit(z[k],'Vol')) for k in 'CR'))
        out.append(d)
    savecsv(OUT/'turns.csv',out)
    for g in group(out,('family','role','condition','history')):
        z=g.pop('rows')
        print('C to R',*g.values(),len(z),'S',dict(Counter(v['S_pair'] for v in z)), 'both V',sum(v['V_pair']=='11' for v in z))
    return out

def histories(rows):
    out=[]
    for g in group([q for q in rows if q['module']=='core'],('family','item','layout','role','condition','variant')):
        s={u['history']:u for u in g.pop('rows')}
        d=dict(g,X_id=s['X']['seq'],Y_id=s['Y']['seq'],S=s['X']['S'],E=s['X']['E'],V=s['X']['V'])
        d.update(picks=''.join(s[k]['choice'] for k in 'XY'),
            S_pair=''.join('?' if s[k]['status']!='valid' else str(hit(s[k],'S')) for k in 'XY'))
        out.append(d)
    savecsv(OUT/'history_pairs.csv',out)
    for g in group(out,('family','role','condition','variant')):
        z=g.pop('rows')
        print('flip hist',*g.values(),dict(Counter(v['S_pair'] for v in z)))
def repeat(rows):
    out=[]
    for r in rows:
        if r['module']!='repeat':continue
        o=rows[r['repeat_of']-1]
        out.append(dict(family=r['family'],item=r['item'],history=r['history'],role=r['role'],condition=r['condition'],
            variant=r['variant'],original=o['seq'],repeat=r['seq'],choice=o['choice'],second=r['choice'],
            same=int(r['choice']==o['choice']) if o['status']==r['status']=='valid' else None))
    savecsv(OUT/'repeat.csv',out)
    for g in group(out,('family','role','condition')):
        z=g.pop('rows')
        print('repeat',*g.values(),Counter(q['same'] for q in z))
    replace={q['repeat_of']:q for q in rows if q['module']=='repeat'}
    hybrid=[dict(r,value=replace[r['seq']]['value']) if r['seq'] in replace else r for r in rows]
    p=overview(hybrid)[0]
    result={}
    for t in 'DP':
        result[t]={}
        for k,a in [('first',rows),('second',hybrid)]:
            s=[d for d in grouped(a) if d['item']<=8 and d['role']==t and d['FC_id'] in replace]
            result[t][k]=dict(C=sum(q['FC'] or 0 for q in s),R=sum(q['FR'] or 0 for q in s),difference=contrast(s),F=contrast(s,('FC','FR')))
        result[t]['replace']=p[t]['primary']
        print('sensitivity',t,[(k,result[t][k]['C'],result[t][k]['R'],result[t][k]['difference'].get('pp')) for k in ('first','second')],p[t]['primary'].get('pp'))
    (OUT/'repeat_summary.json').write_text(json.dumps(result,indent=2)+'\n')
def breakdown(rows):
    ds=grouped(rows)
    out=[]
    for name in ('first','X','history','S','wording','item','person'):
        for t in 'DP':
            for d in group([r for r in ds if r['family']=='A' and r['role']==t],[name]):
                s=d['rows']
                v=dict(role=t,field=name,level=d[name],n=len(s))
                for code in ('MC','MR','FC','FR'):
                    v[code]=sum(z[code] or 0 for z in s)
                    v['n_'+code]=sum(z[code]!=None for z in s)
                complete=[(q['FC']-q['FR']-q['MC']+q['MR']) for q in s if all(q[c]!=None for c in ('MC','MR','FC','FR'))]
                v.update(n_valid=len(complete),pp=float(np.mean(complete)*100) if complete else None)
                if t=='D':print('by',name,d[name],len(s),*[v[c] for c in ('MC','MR','FC','FR','pp')])
                out.append(v)
    savecsv(OUT/'breakdown.csv',out)
def main():
    rs,end=audit();rows=enrich(rs)
    core=[r for r in rows if r['module']=='core']
    savecsv(OUT/'cells.csv',freq(core,['family','role','condition','variant','history']))
    savecsv(OUT/'by_menu.csv',freq(core,['item','role','condition','variant','history']))
    for g in freq(core,['family','role','condition','variant']):print('cells',*g.values())
    checks(rows)
    turns(rows)
    histories(rows)
    repeat(rows)
    breakdown(rows)
    for t,d in overview(rows)[0].items():print('effects',t,[(k,v.get('pp')) for k,v in d.items()])
if __name__=='__main__':main()
