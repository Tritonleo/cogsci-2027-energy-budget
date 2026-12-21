"""Read only locally archived public API fields and the fixed plan. No network."""
import csv,re,statistics,random
from collections import Counter, defaultdict
from audit import verify
from verify_plan import reconstruct
from design import BASE,ROOT,load
OUT=ROOT/'reports/risk-perception-03r'
TERMS={'mean_word':r'期望|平均|预期|均值|expected (?:value|loss)|expectation',
       'spread':r'方差|标准差|波动|离散|variance|standard deviation',
       'utility':r'效用','averse':r'风险厌恶|厌恶风险|风险规避|规避风险|风险回避|避险'}
def write(file,rows):
    assert rows
    with (OUT/file).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def table(file):
    with (OUT/file).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def split(rows,*keys):
    d=defaultdict(list)
    for r in rows:d[tuple(r[k] for k in keys)].append(r)
    return d
def one(q,r):
    x,y,a,b=reconstruct(q)
    t=r['answer'].strip()
    code={x:'X',y:'Y','同':'tie'}.get(t,'invalid') if r['finish']=='stop' else 'invalid'
    cost=6*q['cost10']
    ref='X' if cost<0 else 'Y' if cost>0 else 'tie'
    return dict(seq=q['seq'],bank=q['item'][0],item=q['item'],style=q['style'],seconds=cost,
          version=q['version'],block=q['block'],group=q['group'],X=x,first=q['first'],
          meanX=float(a[0]),meanY=float(b[0]),varX=float(a[1]),varY=float(b[1]),
          answer=r['answer'],code=code,mean_prediction=ref,match=int(code==ref),
          source_seq=q.get('source_seq',''),source_exact=q.get('source_exact',''),
          **{k:r[k] for k in ('finish','model','prompt_tokens','completion_tokens','reasoning_tokens',
                             'cache_hit_tokens','micro_cny','elapsed_ms','payload_hash')},
          **{k:int(bool(re.search(p,r['reasoning_content'],re.I))) for k,p in TERMS.items()},
          system=q['system'],question=q['prompt'])
def summarize(rr):
    ct=Counter(r['code'] for r in rr)
    out=dict(n=len(rr),**{s:ct[s] for s in ('X','tie','Y','invalid')},mean_match=sum(r['match'] for r in rr),
        median_tokens=statistics.median(r['reasoning_tokens'] for r in rr),**{s:sum(r[s] for r in rr) for s in TERMS})
    return out
def tests(rows):
    units=[];cells=[]
    for (bank,sty,sec),g in sorted(split(rows,'bank','style','seconds').items()):
        d=dict(bank=bank,style=sty,seconds=sec)
        vote=Counter()
        for (item,),gg in sorted(split(g,'item').items()):
            v=summarize(gg)
            assert v['n']<=4
            winner=next((x for x in ['X','tie','Y'] if v[x]>=3),'mixed') if v['n']==4 else 'partial'
            vote[winner]+=1
            units.append(dict(**d,item=item,**v,winner=winner))
        v=summarize(g)
        cells.append(dict(**d,**v,**{'items_'+k:vote[k] for k in ['X','tie','Y','mixed','partial']}))
        if sec in (0,6,60) and sty in ('R','000','D','111','S'):
            print(bank,sty,sec, [v[s] for s in ['X','tie','Y','median_tokens','spread','utility','averse']],vote['X'])
    write('cells.csv',cells);write('by_item.csv',units)
    return cells
def contrasts(rows):
    # Bootstrap the 12 paired item-level effects. Include the four display versions as a unit.
    rng=random.Random(2026122004)
    indices=[[rng.randrange(12) for _ in range(12)] for _ in range(20000)]
    keys=split(rows,'bank','style','seconds')
    summaries=[];detail=[]
    for bank in ['L','N']:
        for style,sec in [('000',i) for i in [0,6,60,-6,-60]]+[('D',0),('111',0)]:
            def material(sty):
                return {(r['item'],r['version']):r for r in keys[bank,sty,sec]}
            a,b=material('R'),material(style)
            if set(a)!=set(b) or len(a)!=48 or any(r['code']=='invalid' for r in [*a.values(),*b.values()]):continue
            itemdiff=Counter()
            for k in sorted(a):
                x,y=a[k],b[k]
                delta=int(x['code']=='X')-int(y['code']=='X')
                itemdiff[k[0]]+=delta
                detail.append(dict(bank=bank,comparison='R-'+style,seconds=sec,item=k[0],version=k[1],
                    R_seq=x['seq'],other_seq=y['seq'],R_code=x['code'],other_code=y['code'],delta=delta))
            d=list(itemdiff.values())
            assert len(d)==12
            boot=sorted(sum(d[j] for j in idx)*100/48 for idx in indices)
            s=dict(bank=bank,comparison='R-'+style,seconds=sec,diff_pp=round(sum(d)*100/48,3),
                  lo_pp=round(boot[499],3),hi_pp=round(boot[19499],3),increase=sum(x>0 for x in d),
                  equal=sum(x==0 for x in d),decrease=sum(x<0 for x in d))
            summaries.append(s)
            if sec in (0,6,60):print('comparison',*s.values())
    if summaries:write('contrasts.csv',summaries);write('matched.csv',detail)
def repeated(rows):
    archive={};pairs=[]
    for r in rows:
        key=r['payload_hash']
        if r['group'].endswith('repeat'):
            p=archive[key]
            pairs.append(dict(bank=r['bank'],style=r['style'],item=r['item'],version=r['version'],seconds=r['seconds'],
                      seq0=p['seq'],seq1=r['seq'],code0=p['code'],code1=r['code'],
                      same=int(p['code']==r['code'] and r['code']!='invalid')))
        else:
            assert key not in archive
            archive[key]=r
    if pairs:
        write('repeat_pairs.csv',pairs)
        for k,rr in split(pairs,'bank','style').items():
            print('repeat',k,len(rr),sum(r['same'] for r in rr),Counter(r['code1'] for r in rr))
    return list(archive.values())
def history(rows):
    hist={}
    for bank,n in zip('LN',['02','03']):
        d=BASE.parent/('risk-perception-'+n)
        hist[bank]={r['seq']:r for r in load(d/'raw/answers.jsonl')}
    out=[]
    for r in rows:
        if not r['source_exact']:continue
        a=hist[r['bank']][r['source_seq']]
        assert a['payload_hash']==r['payload_hash']
        c='tie' if a['answer'].strip()=='同' else ('X' if a['answer'].strip()==r['X'] else 'Y')
        out.append(dict(bank=r['bank'],item=r['item'],version=r['version'],style=r['style'],seconds=r['seconds'],
            prior_seq=r['source_seq'],prior_code=c,seq=r['seq'],code=r['code'],same=int(r['code']==c)))
    write('prior_pairs.csv',out)
    for k,s in split([r for r in out if r['bank']=='L'],'style').items():
        print('02 matched',k,Counter((r['prior_code'],r['code']) for r in s))
def main():
    qs,answers=verify()
    rows=[one(q,answers[q['seq']]) for q in qs if q['seq'] in answers]
    OUT.mkdir(parents=True,exist_ok=True)
    write('items.csv',rows)
    print('valid',len(rows),Counter(r['code'] for r in rows))
    core=repeated(rows)
    tests(core);contrasts(core);history(core)
    main=[r for r in core if r['group']=='main']
    for k,rr in sorted(split(main,'seconds').items()):print('03R',k,Counter(r['code'] for r in rr))
    print('mean rule',sum(r['match'] for r in main),len(main))
if __name__=='__main__':main()
