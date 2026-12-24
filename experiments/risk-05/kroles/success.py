"""Post hoc. Score changing away from higher completion and audit the rival conditional-mean ordering."""
from report import *
def opposite(m):
    success=max(m,key=lambda v:m[v][0][0])
    conditional=max(m,key=lambda v:m[v][0][1]/m[v][0][0])
    assert len(set(m[v][0][1]/m[v][0][0] for v in m))==2
    return success!=conditional
def run(out):
    rows=readcsv(out/'items.csv')
    groups=sorted({r['group'] for r in rows})
    draws=np.random.default_rng(512353).integers(16,size=(50000,16))
    idx={(x['group'],x['source'],x['role'],x['history']):x for x in rows}
    records=[]
    res={}
    for k,s,r in product(KEYS,SOURCES,'DP'):
        vs=[]
        for g in groups:
            a,b=[idx[g,s,r,h] for h in 'LH']
            lead=a['higher_success']
            assert lead==b['higher_success']
            l,h=a[k],b[k]
            kind='missing' if not l or not h else ''.join('S' if v==lead else 'O' for v in (l,h))
            lo=int(l==lead)-int(not h or h==lead)
            hi=int(not l or l==lead)-int(h==lead)
            vs.append([lo,hi])
            records.append(dict(model=k,source=s,role=r,group=g,low_history=a['original'],high_history=b['original'],
                higher_completion=lead,higher_variance=a['higher_variance'],higher_mean=a['higher_mean'],
                disagreement=lead==a['higher_variance'],L=l,H=h,change=kind))
        tab={}
        for name,bad in [('all',None),('cues_agree',False),('cues_clash',True)]:
            subset=[x for x in records[-16:] if bad is None or bad==x['disagreement']]
            tab[name]=dict(switches=dict(Counter(x['change'] for x in subset)),
                           **{hist:[sum(x[hist]==x['higher_completion'] for x in subset),sum(bool(x[hist]) for x in subset)] for hist in 'LH'})
        tab['W_completion']=bounds(vs,draws)
        res[k+'_'+s+'_'+r]=tab
    writecsv(out/'completion-pairs.csv',records)
    # Keying by group and menu avoids counting multiple histories, roles and repeats as independent menus.
    seen=set()
    dc=Counter()
    chosen={(x['group'],x['cell']) for x in rows}
    for x in wire.read(BASE/'draft.jsonl'):
        if x['module']!='core' or x['condition']!='F':continue
        pair=x['menu'],x['cell']
        if pair in seen:continue
        seen.add(pair)
        clash=opposite(data(x))
        dc['E'+x['menu'][0]+'_opposite_'+str(clash)]+=1
        if pair in chosen:dc['pilot_opposite_'+str(clash)]+=1
    res['higher_completion_vs_higher_conditional_mean']=dict(dc)
    save(out/'completion.json',res)
    for k in ('K_free_D','K_random_D','DS_free_D','Q_free_D'):print(k,res[k])
    print(dc)
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else DEST/'replay')
