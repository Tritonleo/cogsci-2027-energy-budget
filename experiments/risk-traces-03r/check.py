"""Independent counts and AUC ranking check for quantities quoted in the report."""
from source import *
from itertools import product
data,pairs=get()
ft={int(r['seq']):r for r in table(OUT/'features.csv')}
assert set(data)==set(ft)
p=switched(data,pairs)
assert all('225' in data[i]['t'] for i in (1,3049))
assert data[1]['answer']=='甲' and data[3049]['answer']=='同'
assert '所以选甲作为风险规避' in data[1]['t']
assert '作为助手没有风险偏好，应该用期望值' in data[3049]['t']
assert len(p)==19 and sum(all(ft[i]['first']=='runtime' for i in pair) for pair in p)==18
for col,num in [('any_runtime',19),('eq_runtime',18),('risk',18),('averse',15),('neutral',18)]:
    assert sum(all(int(ft[i][col]) for i in pair) for pair in p)==num
for style,loss,time in [('000',86,0),('111',88,2),('R',5,88),('D',5,91)]:
    g=[r for i,r in ft.items() if r['style']==style and r['seconds']=='0' and not data[i]['repeat']]
    assert len(g)==96 and sum(r['first']=='loss' for r in g)==loss and sum(r['first']=='runtime' for r in g)==time
paid=[r for r in ft.values() if r['style']=='R' and r['seconds']=='6']
assert len(paid)==96
for code,counts in [('X',[31,28,26,31,30]),('Y',[65,58,55,63,38])]:
    g=[r for r in paid if r['code']==code]
    assert [len(g),sum(r['first']=='runtime' for r in g),sum(int(r['eq_runtime']) for r in g),
        sum(int(r['any_runtime']) for r in g),sum(int(r['neutral'])*int(r['averse']) for r in g)]==counts
scores=table(OUT/'scores.csv')
for r in table(OUT/'prediction.csv'):
    z=[t for t in scores if (t['test'],t['feature'])==(r['test'],r['feature'])]
    x=[float(t['score']) for t in z if t['actual']=='X']
    y=[float(t['score']) for t in z if t['actual']=='Y']
    assert all(data[int(a['seq'])]['bank']==r['test'][5] for a in z)
    assert len(z)==int(r['n_test']) and len(x)==int(r['n_X'])
    auc=sum(1 if v>w else 0 if v<w else .5 for v,w in product(x,y))/(len(x)*len(y))
    assert abs(auc-float(r['auc']))<=.000051
tr=table(OUT/'transfer.csv')
for feat,target in [('opening_80',8),('preend_80',8),('ending_80',18)]:
    assert sum(float(r['X_score'])>float(r['tie_score']) for r in tr if r['feature']==feat)==target
assert Counter((r['criterion'],r['code']) for r in table(OUT/'endings.csv'))=={('P','X'):19,('M','tie'):14,('U','tie'):4,('B','tie'):1}
print('All 3168 attached records, comparisons, end codes, and AUC ranks pass.')
