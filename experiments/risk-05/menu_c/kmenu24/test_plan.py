"""No observed responses. Exhaustive cell-count checks and synthetic failure cases."""
from itertools import product
from math import comb
from plan import build,KEYS,ORDER,OUT
from score import read_rules,score
def sample(rule):
    return [dict(index=i,id=k,status='stop',answer=rule[k]) for i,k in enumerate(ORDER,1)]
def flip(a):
    return '乙' if a=='甲' else '甲'
def test():
    for n,x in build().items():assert (OUT/'data'/n).read_bytes()==x
    rules=read_rules()
    target=rules['选择关系']
    for name,r in rules.items():
        s=score(sample(r))
        assert s['majority_matches'][name]==8
        assert (s['decision']=='方向与重复性均达标')==(name in ('选择关系','核对两端','前两次中位数再匹配最低项'))
    assert score(sample(rules['固定甲']))['label_36']==36
    assert score(sample(rules['直接选较高保底']))['menu_36']==0
    assert score(sample(rules['平均对数匹配']))['menu_36']==18
    assert score(sample(rules['原距离']))['menu_36']==18
    for state in ('length','unsent','unsettled','format','stop'):
        data=sample(target)
        data[5].update(status=state,answer='甲。' if state=='stop' else '甲')
        result=score(data)
        assert result['n_valid']==23 and result['raw'][ORDER[5]][0]=='-' and 'majority' not in result
    r=sample(target)
    r[1]=r[0]
    try:score(r)
    except ValueError:pass
    else:raise ValueError('Duplicate should be rejected')
    for fails in [[0,1],[0,1,2],[0,ORDER.index(ORDER[0],1)]]:
        r=sample(target)
        for i in fails:r[i]['answer']=flip(r[i]['answer'])
        assert score(r)['decision']=={(0,1):'方向与重复性均达标',(0,1,2):'方向吻合，重复性不足'}.get(tuple(fails),'未重现完整方向')
    # Exhaust the 4^8 counts, weighting by the number of sequences for each cell.
    counts=accepted=0
    for agree in product(range(4),repeat=8):
        if min(agree)<2 or sum(x==3 for x in agree)<6:continue
        q=dict(zip(KEYS,agree))
        data=sample(target)
        for i,r in enumerate(data):
            if i//8>=q[r['id']]:r['answer']=flip(r['answer'])
        s=score(data)
        assert s['decision']=='方向与重复性均达标'
        counts+=1;accepted+=3**agree.count(2)
    assert counts==37 and accepted==1+24+comb(8,2)*9==277
    print('PASS: 8 exact prompts, 24 scheduled slots, label, menu, missingness, rule equivalences and 37 qualifying count patterns. No calls.')
if __name__=='__main__':test()
