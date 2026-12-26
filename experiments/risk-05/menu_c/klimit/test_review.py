"""Synthetic score boundary tests. Not observations."""
import csv,io,json
import review as r
from datetime import datetime,timedelta
def synthetic():
    jobs,_=r.m.verify()
    lines=[]
    start=datetime.fromisoformat('2026-12-26T18:00:00+08:00')
    for j in jobs:
        n,k,a=j['num'],j['id'],j['arm']
        t=start+timedelta(seconds=n*2)
        row=dict(index=n,group=j['group'],id=k,arm=a,cap=j['cap'],
                 status='stop',answer=r.m.pilot.design.KEY[k.lstrip('R')],reserved_cn=t.isoformat(),
                 settled_cn=(t+timedelta(seconds=1)).isoformat(),input=350,output=18000 if a=='L' else 2000,
                 cached=128,thinking=1900,settle_order=n)
        lines.append(row)
    return lines
def summary(data):return json.loads(r.analyse(data)['summary.json'])
def missing(x):
    x.update(answer='-',status='length',output=x['cap'],thinking=x['cap'])
def test():
    data=synthetic()
    s=summary(data)
    assert s['candidate'] and s['pattern'] and not s['improved'] and s['L']['relation_pairs']==6
    S=[x for x in data if x['id'][0]=='P' and x['arm']=='S']
    L=[x for x in data if x['id'][0]=='P' and x['arm']=='L']
    for x in S[:6]:missing(x)
    for x in L[:2]:missing(x)
    s=summary(data)
    assert s['improved'] and not s['candidate'] and s['net']==4
    for x in L[2:5]:x.update(output=5000)
    assert not summary(data)['improved']
    for x in L[2:4]:x.update(output=18000)
    data[-1].update(answer='-',status='unknown',output='',input='',cached='',thinking='',settle_order='',settled_cn='')
    assert not summary(data)['complete'] and not summary(data)['improved']
    data=synthetic()
    for x in data:
        if x['id']=='RPC11' and x['arm']=='L':x['answer']='乙'
        if x['id']=='WF10' and x['arm']=='L':x['answer']='丙'
    s=summary(data)
    assert not s['candidate'] and not s['pattern']
    data[0]['output']=90000
    try:summary(data)
    except ValueError:pass
    else:raise AssertionError()
    print('PASS: synthetic complete, practical thresholds, unknown, replication, endpoint and overspend guards')
if __name__=='__main__':test()
