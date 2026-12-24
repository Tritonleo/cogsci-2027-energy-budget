"""Sensitivity of historical E2 results to the 16 groups and the single menu variant."""
from report import *
def calc(xs):
    assert len(xs)%2==0
    ok=[x for x in xs if x['answer']]
    delta=sum((1 if x['history']=='H' else -1) for x in ok if x['answer']==x['variance_leader'])
    m=len(xs)//2
    a,b=[sum(x['history']==h and not x['answer'] for x in xs) for h in 'LH']
    return dict(groups=len(set(x['group'] for x in xs)),n=len(xs),valid=len(ok),mean=sum(x['answer']==x['mean_leader'] for x in ok),
                W_min=(delta-a)*100/m,W_max=(delta+b)*100/m)
def run(out):
    sel=wire.read(DRAFT/'unsent.jsonl')
    pilot={q['group'] for q in sel}
    tickets={q['ticket'] for q in sel}
    res=[]
    for key in KEYS[1:]:
        xs=[x for x in readcsv(ROOT/f'reports/risk-05-e2/replay/{key}-items.csv') if x['module']=='core']
        full={x['group'] for x in xs if x['source']=='random'}
        assert len(full)==32 and pilot<full
        for name,groups in [('pilot',pilot),('pilot_other_cells',pilot),('pilot_all_cells',pilot),('other_16',full-pilot),('all_32',full)]:
            for s,r in product(SOURCES,ROLES):
                part=[x for x in xs if (x['source'],x['role'])==(s,r) and x['group'] in groups]
                if name=='pilot':part=[x for x in part if x['ticket'] in tickets]
                if name=='pilot_other_cells':part=[x for x in part if x['ticket'] not in tickets]
                assert len(part)=={'pilot':32,'pilot_other_cells':96,'all_32':256}.get(name,128)
                res.append(dict(model=key,set=name,source=s,role=r,**calc(part)))
    writecsv(out/'historical.csv',res)
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else DEST/'replay')
