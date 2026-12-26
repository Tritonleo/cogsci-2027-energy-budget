"""Fabricated records to check public accounting and the missingness gate."""
from datetime import datetime,timedelta
import json
import audit_menu24 as core

def test():
    plan,_=core.verify()
    rows=[dict(index=j['index'],id=j['id'],status='unsent',answer='-') for j in plan]
    def replay():
        return json.loads(core.analyse(rows,plan)['summary.json'])
    assert replay()['accounting']['issued']==0
    for i,row in enumerate(rows):
        t=datetime(2026,12,26,12,i,tzinfo=core.CN)
        row.update(started_cn=t.isoformat(),ended_cn=(t+timedelta(seconds=15)).isoformat(),
                   order=i+1,input=350,output=13000,cached=100,thinking=12998,
                   status='stop',answer='甲')
    r=replay()
    assert r['accounting']['estimated_cny']=='1.25404800' and r['n_valid']==24
    assert r['label_36']==36 and r['within_24']==0 and r['menu_36']==0
    rows[-1].update(status='length',answer='-')
    assert replay()['n_valid']==23 and 'majority' not in replay()
    rows[-1]={k:rows[-1][k] for k in ('index','id','answer','started_cn')}
    rows[-1].update(status='unsettled')
    x=replay()
    assert x['accounting']['unresolved']==1
    assert x['accounting']['upper_cny']=='2.94058000' and x['n_valid']==23
    rows[1]['order']=1
    try:replay()
    except ValueError:pass
    else:raise AssertionError('Duplicate settlement order accepted')
    print('PASS: public accounting with synthetic data, missing, hold and duplicate tests.')
if __name__=='__main__':test()
