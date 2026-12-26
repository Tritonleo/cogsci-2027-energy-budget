"""Offline archive audit and public fields only. Never sends API requests."""
import csv,io,json,sys
from collections import Counter
from datetime import datetime,timedelta,timezone
from pathlib import Path
from decimal import Decimal
import limit as m
from run import require,read,save

OUT=m.ROOT/'reports/risk-05-k-limit'
OLD=m.ROOT/'reports/risk-05-k-v5-pilot/data'
CST=timezone(timedelta(hours=8))
def ts(iso):
    return datetime.fromisoformat(iso).astimezone(CST).isoformat()
def table(rows):
    f=io.StringIO()
    csv.writer(f,lineterminator='\n').writerows(rows)
    return f.getvalue().encode('utf-8-sig')
def rows(src):
    with src.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def money(v):
    return f'{Decimal(v)/100000000:.8f}'
def display(r):
    return r['answer'] if r['status']=='stop' else {'length':'截断','format':'格式错','unknown':'未决','unsent':'未发'}[r['status']]
def extract():
    jobs,_=m.verify()
    m.pilot.MAX_OUT=65536
    events=read(m.WORK/'ledger.jsonl')
    first,end=events[0],events[-1]
    require(first['event']=='start' and first['run']==m.RUN and first['old']==m.OLD and first['cap']==m.CAP)
    require(end['event']=='end' and end['stop'] in ('complete','unknown'))
    reserve={};settled={};failed=set()
    hist={e['receipt'] for e in read(m.pilot.WORK/'ledger.jsonl') if e['event']=='settle'}
    require(len(hist)==64)
    receipts=set(hist)
    lines=[['index','group','id','arm','cap','status','answer','reserved_cn','settled_cn','input','output','cached','thinking','settle_order']]
    peak=cost=0
    for e in events[1:-1]:
        i=e['num']; j=jobs[i-1]
        require(i==j['num'])
        if e['event']=='reserve':
            require(not failed and i==len(reserve)+1 and all(e[k]==v for k,v in j.items()))
            require(len(settled)>=(j['group']-1)*12)
            reserve[i]=ts(e['utc'])
            cost+=j['hold']; peak=max(cost,peak)
            require(peak+m.OLD<=m.CAP)
        elif e['event']=='settle':
            require(i in reserve and i not in settled and i not in failed)
            a=m.recover(m.WORK/('%02d.sse.gz'%i),j)
            require(all(e[k]==v for k,v in a.items()) and a['receipt'] not in receipts)
            receipts.add(a['receipt'])
            cost+=a['micro_cny']-j['hold']
            a['time']=ts(e['utc'])
            a['order']=len(settled)+1
            settled[i]=a
        else:
            require(e['event']=='unknown' and i in reserve and i not in settled and i not in failed)
            failed.add(i)
    require(len(reserve)==len(settled)+len(failed) and end['issued']==len(reserve) and end['archived']==len(settled))
    require(end['upper']==cost and end['peak']==peak)
    require((end['stop']=='complete')==(len(settled)==36))
    for j in jobs:
        i,k=j['num'],j['id']
        a=settled.get(i,{})
        status=a.get('finish','unknown' if i in failed else 'unsent')
        ans=a.get('answer','').strip()
        if status=='stop' and ans not in list('甲乙丙' if k.startswith('W') else '甲乙'):
            status='format'
        lines.append([i,j['group'],k,j['arm'],j['cap'],status,ans if status=='stop' else '-',
                      reserve.get(i,''),*[a.get(c,'') for c in ('time','input','output','cached','thinking','order')]])
    return table(lines)

def analyse(data):
    jobs,raw=m.verify()
    design=m.pilot.design
    materials={q['id']:q for q in read(m.pilot.DATA/'messages.jsonl')}
    old={r['id']:r for r in rows(OLD/'observations.csv') if r['provider']=='DS'}
    oldfee=json.loads((OLD/'summary.json').read_text())['money']['total']['estimated_1e8']
    amounts=[['序号','题号','上限','状态','输入','缓存读','思考','输出含思考','预留元','估算元','保守上界含未决元']]
    upper=actual=0
    obs={};timeline=[];order=[];durations=[]
    counts=Counter()
    require(len(data)==len(jobs)==36)
    for r,j in zip(data,jobs):
        i,k,arm,cap,status=j['num'],j['id'],j['arm'],j['cap'],r['status']
        require((int(r['index']),int(r['group']),r['id'],r['arm'],int(r['cap']))==(i,j['group'],k,arm,cap))
        require(status in ('stop','format','length','unknown','unsent'))
        require(r['answer'] in (list('甲乙丙' if k[0]=='W' else '甲乙') if status=='stop' else ['-']))
        require((arm,k) not in obs)
        counts[status]+=1
        obs[arm,k]=r
        est=None
        c=hold=j['hold'] if status!='unsent' else 0
        if hold:
            require(i==len(durations)+1)
            start=datetime.fromisoformat(r['reserved_cn'])
            require(start.utcoffset()==timedelta(hours=8) and start.weekday()>=5)
            durations.append(start)
            timeline.append((start,0,hold))
        if status in ('stop','length','format'):
            a,b,h,t=map(int,[r['input'],r['output'],r['cached'],r['thinking']])
            require(0<a<=4096 and 0<b<=cap and 0<=h<=a and 0<=t<=b)
            est=100*(a-h+4*b)+2*h
            c=a*2+b*8
            require(0<est<=c*100<=hold*100)
            actual+=est
            end=datetime.fromisoformat(r['settled_cn'])
            require(start<=end and end.date()==start.date())
            timeline.append((end,1,c-hold))
            order.append((end,int(r['settle_order'])))
        else:
            require(not any(r[f] for f in ('input','output','cached','thinking','settled_cn','settle_order')))
        upper+=c
        amounts.append([i,k,cap,display(r),r['input'],r['cached'],r['thinking'],r['output'],money(hold*100),
                        '' if est is None else money(est),money(100*c)])
    require(sorted(durations)==durations and [i for _,i in sorted(order)]==list(range(1,len(order)+1)))
    peak=running=0
    for _,_,change in sorted(timeline):
        running+=change
        peak=max(peak,running)
    require(running==upper and m.OLD+peak<=m.CAP)
    P=[k for k in design.KEY if k.startswith('P')]
    W=['WE00','WF00','WE10','WF10']; R=['RPC01','RPC11']
    rules=[design.KEY,design.LOCAL_KEY,design.LOG_KEY]
    records=[['题号','关系','距离','对数','旧批','旧输出','短版','短输出','长版','长输出','系统消息','用户消息']]
    for k in P+R+W:
        q=materials[k]
        records.append([k,*[rule[k.lstrip('R')] for rule in rules],display(old[k]),old[k]['output_tokens'],
                        *[v for arm in 'SL' for v in (display(obs[arm,k]),obs[arm,k]['output'])],q['system'],q['prompt']])
    def ok(a,k):
        return obs[a,k]['status']=='stop'
    def match(a,k):
        return obs[a,k]['answer']
    def ov(k):
        return ok('L',k) and int(obs['L',k]['output'])>16384
    both=[k for k in P if ok('L',k) and ok('S',k)]
    long=[k for k in P if ok('L',k) and not ok('S',k)]
    short=[k for k in P if ok('S',k) and not ok('L',k)]
    none=[k for k in P if not (ok('S',k) or ok('L',k))]
    gained=[k for k in long if ov(k)]
    complete=counts['unknown']==counts['unsent']==0
    result=dict(complete=complete,counts=counts,estimated=money(actual),conservative=money(100*upper),
                peak=money(100*peak),both_batches_estimated=money(actual+oldfee),
                both_batches_upper=money(100*(upper+m.OLD)),
                both=both,only_long=long,only_short=short,neither=none,only_long_over=gained,
                long_over=[k for k in P if ov(k)],net=len(long)-len(short),
                improved=complete and len(both)+len(long)>=10 and len(long)-len(short)>=4 and len(gained)>=2,
                both_changed=[k for k in both if match('S',k)!=match('L',k)])
    for arm in 'SL':
        pairs=[(a,b) for a,b in design.PAIRS if a[0]=='P']
        intact=[(a,b) for a,b in pairs if ok(arm,a) and ok(arm,b)]
        v=[k for k in P if ok(arm,k)]
        rep=[k for k in R if ok(arm,k) and ok(arm,k[1:]) and match(arm,k)==match(arm,k[1:])]
        result[arm]=dict(valid=len(v),labels=Counter(match(arm,k) for k in v),
                         state=Counter(obs[arm,k]['status'] for k in P),
                         matches=[sum(match(arm,k)==rule[k] for k in P) for rule in rules],
                         available_pairs=len(intact),flips=sum(match(arm,a)!=match(arm,b) for a,b in intact),
                         relation_pairs=sum(all(match(arm,k)==rules[0][k] for k in pair) for pair in intact),
                         repeated=rep,endpoint=[match(arm,k) for k in W])
    result['candidate']=complete and result['L']['valid']==12 and len(result['L']['repeated'])==2
    result['pattern']=complete and all(result[a]['endpoint']==list('甲丙乙乙') for a in 'SL')
    return {'costs.csv':table(amounts),'items.csv':table(records),
            'summary.json':(json.dumps(result,indent=2,ensure_ascii=False)+'\n').encode()}
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    if sys.argv[1:]==['export-once']:
        buf=extract()
        data=list(csv.DictReader(io.StringIO(buf.decode('utf-8-sig'))))
        outputs=analyse(data)
        (OUT/'data').mkdir(exist_ok=False)
        save(OUT/'data/observations.csv',buf)
        for fn,b in outputs.items():save(OUT/'data'/fn,b)
    elif sys.argv[1:]==['verify-private']:
        require((OUT/'data/observations.csv').read_bytes()==extract())
    elif sys.argv[1:]:raise SystemExit('Unknown option')
    for fn,b in analyse(rows(OUT/'data/observations.csv')).items():
        require((OUT/'data'/fn).read_bytes()==b)
    print('PASS: frozen requests, all 36 observations, costs, paired evidence and both result gates.')
