"""Rebuild report tables offline. Raw streams are needed only to audit the export."""
import csv, io, json, sys
from collections import Counter
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path
import plan as p
import score as scoring
from collect import verify, check, WORK, pilot, read, require

DEST=p.OUT/'results'
CN=timezone(timedelta(hours=8))
def stamp(s):
    x=datetime.fromisoformat(s)
    require(x.utcoffset()==timedelta(0))
    return x.astimezone(CN)
def yuan(x):
    return f'{Decimal(x)/100000000:.8f}'
def csv_bytes(rows):
    f=io.StringIO()
    csv.writer(f,lineterminator='\n').writerows(rows)
    return f.getvalue().encode('utf-8-sig')
def dump(x):
    return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()

def private(jobs):
    history=set()
    for ident,n in [('rp05-k-v5-pilot-01',64),('rp05-k-v5-limit-01',36)]:
        data=read(WORK.parent/ident/'ledger.jsonl')
        receipts={x['receipt'] for x in data if x['event']=='settle'}
        require(len(receipts)==n and not (receipts&history))
        history.update(receipts)
    events=read(WORK/'ledger.jsonl')
    first,last=events[0],events[-1]
    require((first['event'],first['run'],first['cap'])==('start',p.BASE,p.LIMIT))
    require(last['event']=='end' and last['stop'] in ('complete','unknown'))
    res={}; settled={}; pending=set(); failed=set()
    total=peak=0
    previous=stamp(first['utc'])
    for e in events[1:-1]:
        i=e['index']; j=jobs[i-1]; t=stamp(e['utc'])
        require(t>=previous and 1<=i<=24)
        previous=t
        if e['event']=='reserve':
            require(not failed and i==len(res)+1 and all(e[k]==v for k,v in j.items()))
            require(len(pending)<4 and all((x-1)//4==(i-1)//4 for x in pending))
            pending.add(i)
            res[i]=t
            total+=j['hold_micro']; peak=max(peak,total)
            require(peak<=p.LIMIT)
        else:
            require(i in pending)
            pending.remove(i)
            if e['event']=='unknown':
                failed.add(i)
                continue
            require(e['event']=='settle')
            a=check(WORK/f'{i:02d}.sse.gz',j)
            require(all(e[k]==v for k,v in a.items()) and a['receipt'] not in history)
            history.add(a['receipt'])
            total+=a['micro_cny']-j['hold_micro']
            settled[i]=dict(a,time=t,order=len(settled)+1)
    require(not pending and len(res)==len(settled)+len(failed))
    require((last['upper'],last['peak'],last['issued'],last['settled'])==(total,peak,len(res),len(settled)))
    require((last['stop']=='complete')==(len(settled)==24))
    fields=[]
    for j in jobs:
        i=j['index']
        a=settled.get(i,{})
        status=a.get('finish','unsettled' if i in failed else 'unsent')
        ans=a.get('answer','').strip()
        if status=='stop' and ans not in ('甲','乙'):status='format'
        # Only legal final single-character responses leave the private archive.
        row=dict(index=i,id=j['id'],status=status,answer=ans if status=='stop' else '-')
        if i in res:row['started_cn']=res[i].isoformat()
        if i in settled:
            row.update(ended_cn=a['time'].isoformat(),order=a['order'])
            row.update({k:a[k] for k in ('input','cached','output','thinking')})
        fields.append(row)
    return p.lines(fields)

def analyse(data,jobs):
    require(len(data)==len(jobs)==24)
    s=scoring.score(data)
    amounts=[['序号','轮次','题号','状态','输入','缓存命中','输出含思考','其中思考','预留元','估算元','保守上界含未决元']]
    items=[['序号','轮次','题号','状态','原答','还原为T0的分布','关系方向','平均对数','三种距离','系统提示','用户提示']]
    rules=scoring.read_rules(); q=p.messages()
    energy=upper=0
    tok=Counter()
    events=[]
    for r,j in zip(data,jobs):
        i,k=r['index'],r['id']
        status,ans=r['status'],r['answer']
        require(ans in (('甲','乙') if status=='stop' else ('-',)))
        require(set(r)=={'index','id','status','answer'} |
                ({'started_cn'} if status!='unsent' else set()) |
                ({'ended_cn','order','input','cached','output','thinking'} if status in ('stop','length','format') else set()))
        hold=j['hold_micro'] if status!='unsent' else 0
        high=hold; fee=None
        if hold:
            t=datetime.fromisoformat(r['started_cn'])
            require(t.tzinfo==CN and t.weekday()>=5)
            events.append((t,'reserve',i,hold))
        if status in ('stop','length','format'):
            a,b,c,d=[r[name] for name in ('input','cached','output','thinking')]
            require(0<a<=p.IN and 0<c<=p.MAX and 0<=b<=a and 0<=d<=c)
            end=datetime.fromisoformat(r['ended_cn'])
            require(end>=t and end.tzinfo==CN and end.weekday()>=5)
            high=2*a+8*c
            fee=100*(a-b+4*c)+2*b
            require(0<fee<=100*high<=100*hold)
            energy+=fee
            tok.update({v:r[v] for v in ('input','cached','output','thinking')})
            events.append((end,'settle',i,high-hold))
        upper+=high
        amounts.append([i,j['round'],k,status,*[r.get(v,'') for v in ('input','cached','output','thinking')],
                        yuan(hold*100),yuan(fee) if fee is not None else '',yuan(high*100)])
        phys=ans if k[-1]=='0' else ans.translate(str.maketrans('甲乙','乙甲'))
        items.append([i,j['round'],k,status,ans,phys,*[rules[h][k] for h in ('选择关系','平均对数匹配','原距离')],
                      q[k][0]['content'],q[k][1]['content']])
    current=peak=n=m=0; flying=set()
    for t,kind,i,cost in sorted(events):
        if kind=='reserve':
            n+=1
            require(n==i and all((a-1)//4==(i-1)//4 for a in flying))
            flying.add(i)
        else:
            m+=1
            require(i in flying and data[i-1]['order']==m)
            flying.remove(i)
        current+=cost; peak=max(peak,current)
    require(current==upper and peak<=p.LIMIT and n-m==len(flying))
    s['accounting']=dict(issued=n,settled=m,unresolved=n-m,estimated_cny=yuan(energy),
                         upper_cny=yuan(100*upper),peak_cny=yuan(100*peak),tokens=dict(tok))
    comparators=[['预测规则','逐次吻合','有效回答','多数方向吻合题数']]
    for name,num in s['same_as_rule'].items():
        comparators.append([name,num,s['n_valid'],s.get('majority_matches',{}).get(name,'')])
    return {'items.csv':csv_bytes(items),'costs.csv':csv_bytes(amounts),
            'rules.csv':csv_bytes(comparators),'summary.json':dump(s)}

def main():
    jobs,_=verify()
    path=DEST/'observations.jsonl'
    mode=sys.argv[1:]
    require(mode in ([],['export-private'],['check-private']))
    if mode==['export-private']:
        buf=private(jobs)
        DEST.mkdir(exist_ok=False)
        pilot.save(path,buf)
    if mode==['check-private']:require(private(jobs)==path.read_bytes())
    record=read(path)
    for filename,buf in analyse(record,jobs).items():
        if mode==['export-private']:pilot.save(DEST/filename,buf)
        else:require((DEST/filename).read_bytes()==buf)
    print('PASS: replayed all 24 positions, cost, response scoring and controls offline.')
if __name__=='__main__':main()
