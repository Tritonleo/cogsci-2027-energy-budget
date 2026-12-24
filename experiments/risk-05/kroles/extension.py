"""Offline material audit. No dispatcher, account, new prompt or paid experiment."""
from protocol import *
DIGESTS={'1':'178704fb3693570ffe349928fbc2fbacbd78087284c314919df53d2abb2c7839',
         '2':'24cbf06630b13fb2e9b69fd542a25246339749a7ca890726e3da85280155cba1'}
def audit():
    rows=wire.read(BASE/'draft.jsonl')
    q=verify()
    seen={x['messages_sha256'] for x in q}
    pilot={x['group'] for x in q}
    fact={wire.sha(wire.encode(x['messages'])) for x in wire.read(BASE/'kimi-proposal/prompts.jsonl')}
    assert len(fact)==48
    metadata=[]
    counts={}
    for n in ('1','2'):
        data=[x for x in rows if x['menu'].split('.')[0]==n]
        tickets=[]
        for i,x in enumerate(data,1):
            msg=[{'role':'system','content':x['system']},{'role':'user','content':x['prompt']}]
            h=wire.sha(wire.encode(msg))
            assert h not in fact
            new='E'+n+'-%04d'%i
            tickets.append(dict(ticket=new,messages=msg,sha256=h))
            pack=json.loads(payload(msg,32768))
            assert pack['messages']==msg and pack['tool_choice']=='none' and not pack['plugins']
            match=h in seen
            g=x['menu']
            assert not match or g in pilot
            metadata.append(dict(study='E'+n,original=new,group=g,kind=x['module'],source=x['source'],role=x['role'],
                  literal_pilot=match,group_pilot=g in pilot,message_sha256=h))
        assert wire.sha(''.join(x['sha256'] for x in tickets).encode())==DIGESTS[n]
        if n=='2':assert tickets==wire.read(BASE/'e2-frozen.jsonl')
        sub=[x for x in metadata if x['study']=='E'+n]
        def count(xs):
            return dict(slots=len(xs),unique=len(set(x['message_sha256'] for x in xs)),
               core_groups=len(set(x['group'] for x in xs if x['kind']=='core')),
               random_groups=len(set(x['group'] for x in xs if x['kind']=='core' and x['source']=='random')),
               kinds=dict(Counter(x['kind'] for x in xs)),literal_match=dict(Counter(x['kind'] for x in xs if x['literal_pilot'])),
               check_types=dict(Counter(x['role'] for x in xs if x['kind']=='check')))
        counts['E'+n]=dict(full=count(sub),without_pilot_groups=count([x for x in sub if not x['group_pilot']]),
                           pilot_groups=count([x for x in sub if x['group_pilot']]),digest=DIGESTS[n])
    assert len(metadata)==4288
    return metadata,counts
def run(out):
    metadata,counts=audit()
    records=wire.read(ROOT/'reports/risk-05-kroles/final.jsonl')
    assert len(records)==128 and all('reported_usd' in x for x in records)
    def projection(rs,n):
        usd=sum(D(x['reported_usd']) for x in rs)*n/len(rs)
        return dict(n=n,reference_cny=round(float(usd*D('7.1782')/D('1.0707')),2),
               list_cny=round(sum(x['upper_micro'] for x in rs)*n/len(rs)/1e6,2),
               double_output_cny=round(sum(micro(price(x['input_tokens'],2*x['output_tokens'])) for x in rs)*n/len(rs)/1e6,2))
    qs=verify()
    costs={str(n):projection(records,n) for n in (1280,3008,4288)}
    for r in 'PD':
        costs['per_100_'+r]=projection([a for a,q in zip(records,qs,strict=True) if q['role']==r],100)
    out.mkdir(exist_ok=False,parents=True)
    with (out/'overlap.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=metadata[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(metadata)
    (out/'feasibility.json').write_text(json.dumps(dict(material=counts,cost_scenarios=costs,dispatches=0),indent=2)+'\n')
    print(costs)
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'reports/risk-05-kroles/extension')
