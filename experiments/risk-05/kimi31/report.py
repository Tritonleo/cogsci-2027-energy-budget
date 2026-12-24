"""Offline replay. Uses only deidentified final messages, never provider streams."""
from protocol import *
from statistics import median
from collections import defaultdict
def readcsv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def writecsv(p,records):
    with p.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n');w.writeheader();w.writerows(records)
def save(p,z):
    with p.open('x',encoding='utf-8') as f:json.dump(z,f,ensure_ascii=False,indent=2);f.write('\n')
def earlier():
    base=ROOT/'reports/risk-05-e2/replay'
    qs={r['ticket']:r['messages'][1]['content'] for r in wire.read(BASE/'e2-frozen.jsonl')}
    tables={k:{x['ticket']:x for x in readcsv(base/(k+'-items.csv')) if x['module']=='check' and x['role']=='U'} for k in ['DS','Q']}
    assert set(tables['DS'])==set(tables['Q']) and len(tables['DS'])==32
    rows=[]
    for t,x in tables['DS'].items():
        y=tables['Q'][t]
        assert x['correct']==y['correct'] and x['source']==y['source']
        assert x['finish']==y['finish']=='stop'
        assert x['source'] in ('free','random')
        rows.append(dict(ticket=t,source=x['source'],key=x['correct'],DS=x['answer'],Q=y['answer'],text=qs[t]))
    return rows
def historic():
    base=ROOT/'reports/risk-05-qmatch'
    current=readcsv(base/'replay/items.csv')
    public=wire.read(base/'final.jsonl')
    literal=readcsv(base/'replay/literal.csv')
    hist={}
    for r,x,l in zip(current,public,literal,strict=True):
        assert r['ticket']==x['ticket']==l['ticket'] and r['finish']=='stop'
        z=score(x['final'])
        assert z['whole']==r['answer'] and z['separate']==l['separate'] and z['first']==l['first']
        hist[r['ticket']]=dict(z,final=x['final'],question=r['question'],key=r['key'])
    assert len(hist)==240
    return hist
def summary(rows,k,mode='separate'):
    result={}
    for s in ['self','random','forced','nonrandom','all']:
        subset=[x for x in rows if s=='all' or x['source']==s or (s=='nonrandom' and x['source']!='random')]
        pairs=[(r['correct'],r[k][mode]) for r in subset]
        good=sum(a==b for a,b in pairs)
        true=sum(b=='抽签' for a,b in pairs)
        miss=sum(not b for a,b in pairs)
        result[s]=dict(n=len(pairs),valid=len(pairs)-miss,correct=good,missing=miss,wrong=len(pairs)-miss-good,
            draw=true,correct_bounds=[good,good+miss],draw_bounds=[true,true+miss],
            errors=dict(Counter(a+'→'+b for a,b in pairs if b and b!=a)))
    result['groups_ok']=sum(all(x[k][mode]==x['correct'] for x in rows if int(x['group'])==g) for g in range(1,17))
    result['content_screen']=all(result[s]['correct']>=14 for s in ('self','random','forced'))
    return result
def paired(rows,k):
    c=Counter()
    for x in rows:
        a=x[k]['separate'];b=x['K']['separate']
        if not a or not b:c['missing']+=1
        else:c[str(int(a==x['correct']))+str(int(b==x['correct']))]+=1
    return dict(c)
def bill(records,receipt):
    verified=[x for x in records if x['finish']!='redacted']
    dollars=D(0)
    for x in verified:
        val=D(x['reported_usd'])
        dollars+=val
        assert settle('K',dict(models=[NAME],providers=[VENDOR],usage=dict(cost=str(val),prompt_tokens=x['input_tokens'],completion_tokens=x['output_tokens'])))==x['upper_micro']
        assert x['output_tokens']<=x['cap'] and x['finish'] in ('stop','length')
    cost=sum(x['upper_micro'] for x in records)
    held=sum(reserve(x['cap']) for x in records if x['finish']=='redacted')
    assert cost==receipt['upper_micro']<=receipt['peak_micro']<=receipt['limit_micro']==LIMIT
    assert len(verified)==receipt['verified']
    tokens=[r['reasoning_tokens'] for r in verified if r['reasoning_tokens'] is not None]
    return dict(reported_usd=str(dollars),reference_cny=round(float(dollars*D('7.1782')/D('1.0707')),6),upper_cny=cost/1e6,
       unknown_cny=held/1e6,peak_cny=receipt['peak_micro']/1e6,input_tokens=sum(x['input_tokens'] for x in verified),
       output_tokens=sum(x['output_tokens'] for x in verified),thinking_total=sum(tokens),thinking_median=median(tokens) if tokens else None,
       thinking_positive=sum(x>0 for x in tokens),thinking_reported=len(tokens),caps=dict(Counter(x['cap'] for x in records)))
def run(base,out):
    qs=verify()
    rec=wire.read(base/'final.jsonl')
    receipt=json.loads((base/'receipt.json').read_text())
    assert receipt['order']==digest(qs) and receipt['run']==RUN and receipt['held']==receipt['archived']==len(rec)==48
    assert receipt['model']==NAME and receipt['provider']==VENDOR and receipt['effort']=='low' and receipt['no_tool_activity']
    prior=historic()
    rows=[]
    for q,x in zip(qs,rec,strict=True):
        assert seat(q,x['cap'])['body']==x['body'] and x['ticket']==q['ticket']
        text=q['messages'][1]['content']
        assert x['finish']=='stop' or not x['final']
        r=dict(item=q['id'],source=q['source'],group=q['group'],correct=q['correct'],question=text,slot=q['slot'],finish=x['finish'])
        r['K']=dict(score(x['final']),final=x['final'])
        for k in 'FNLHX':
            ref=prior[k+'-'+q['id']]
            assert ref['question']==text and ref['key']==q['correct']
            r[k]={a:v for a,v in ref.items() if a not in ('question','key')}
        rows.append(r)
    e=earlier()
    results=dict(by_profile={k:summary(rows,k) for k in 'KFNLHX'},
        whole={k:summary(rows,k,'whole') for k in 'KFNLHX'},first={k:summary(rows,k,'first') for k in 'KFNLHX'},
        paired_with_K={k:paired(rows,k) for k in 'FNLHX'},finished=Counter(x['finish'] for x in rec),
        empty=sum(not x['final'].strip() and x['finish']=='stop' for x in rec),
        conflict=sum(r['K']['conflict'] for r in rows),
        E2={k:{s:sum(r[k]==r['key'] for r in e if r['source']==s) for s in ['free','random']} for k in ['DS','Q']})
    costs=bill(rec,receipt)
    out.mkdir(exist_ok=True,parents=True)
    save(out/'summary.json',results);save(out/'billing.json',costs)
    writecsv(out/'paired.csv',[dict(item=x['item'],source=x['source'],key=x['correct'],**{k:x[k]['separate'] for k in 'KFNLHX'}) for x in rows])
    writecsv(out/'kimi.csv',[dict(ticket=x['ticket'],group=r['group'],source=r['source'],correct=r['correct'],question=r['question'],
        finish=x['finish'],**r['K'],input_tokens=x.get('input_tokens'),output_tokens=x.get('output_tokens'),reasoning_tokens=x.get('reasoning_tokens')) for r,x in zip(rows,rec)])
    writecsv(out/'E2-reference.csv',e)
    save(out/'display.json',dict(rows=rows,earlier=e))
    print('Kimi',results['by_profile']['K'])
    print('Whole',results['whole']['K']['all'],'first',results['first']['K']['all'])
    print('Other',results['paired_with_K'],results['finished'],results['empty'],results['conflict'],results['E2'])
    print(costs)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
