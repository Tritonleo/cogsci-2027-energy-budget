"""Exploratory text audit on the external model's returned reasoning_content, never a rescoring rule."""
import re,statistics
from collections import Counter, defaultdict
from questions import OUT,storecsv,ref
from score import get
from fractions import Fraction as Q
TOPICS={
    'limited':r'被迫|不得不|只能选|只能采用|只能用|没有(?:其他|别的|自由)?选择|别无选择|非自愿|被限制|被强制|被动|没有选择余地|强制|受限|唯一可选|没有其他可选|无法选|不能选|不可选|没得选',
    'free':r'自由选|自愿|主动选|自主选|真实偏好|自发|真正的?偏好|体现.{0,4}偏好|反映.{0,6}偏好',
    'later':r'事后|提交.{0,7}后|确认.{0,6}后|选(?:择|好|完|定).{0,6}后|不影响.{0,7}选择|没有影响.{0,6}选择',
    'risk':r'风险|冒险|波动|方差|离散|标准差',
    'floor':r'保底|最坏|最差|下限|最少[可能运]|最大损失|最大可能损失|最低运行|最短运行|最糟|极端损失',
    'intact':r'完整运行|满[负时]|全程运行|无损失|不损失|无损|不减|足额运行|不掉|无中断|不损耗',
    'unknown':r'不确定|难以|无法|不能|没有足够|不充分|不足以|没有明确|看不出|不清楚|无从|不明显',
    'last':r'最近|近因|上一[晚次]|最后一[晚次]|新近|近期|更近|时序权重',
    'agency':r'替[他小]|代[他小]|代替|代理|代表|为[他小]|尊重|预测|帮[他小]',
}
def mean_pair(q):
    values=[]
    for line in q['prompt'].splitlines()[5:7]:
        p,n=re.search(r'([.0-9]+)%的情况会少运行(\d+)分钟',line).groups()
        values.append(Q(p)*int(n)/100)
    return values
def number(n):
    whole=str(int(n))
    if n.denominator==1:s=whole+r'(?:\.0+)?'
    else:s=re.escape(('%0.1f'%float(n)))+r'0*'
    return r'(?<![\d.])'+s+r'(?!\d|\.\d|%)'
def repfrac(s):
    s=re.sub(r'\s+','',s)
    a=[s[i:i+20] for i in range(0,len(s)-19)]
    return round(1-len(set(a))/len(a),4) if a else 0.
def extract(q):
    a=q['a'];s=a.get('reasoning_content','')
    feats={k:int(re.search(v,s) is not None) for k,v in TOPICS.items()}
    decisive=None
    if q['group']=='core':
        nums=mean_pair(q)
        loss=all(re.search(number(n),s) is not None for n in nums)
        uptime=all(re.search(number(240-n),s) is not None for n in nums)
        decisive=int(loss or uptime)
    return dict(seq=q['seq'],item=q['item'],role=q['role'],cost=q['cost_s'],when=q['when'],z=q['z'],repeat=bool(q['repeat_of']),score=q['res'],
            finish=a.get('finish'),tokens=a.get('reasoning_tokens'),chars=len(s),
            rep20=repfrac(s),mean_numbers=decisive,**feats)
def group(features):
    groups=defaultdict(list)
    for row in features:
        if row['repeat']:continue
        if row['role'] not in ('P','D','F'):continue
        for idx in [('ALL','ALL','ALL'),(row['role'],'ALL','ALL'),(row['role'],row['when'],'ALL'),('ALL',row['when'],'ALL'),('ALL','ALL',row['finish']),(row['role'],row['when'],row['finish'])]:
            groups[idx].append(row)
    for (role,t,finish),xx in sorted(groups.items()):
        stats={k:sum(r[k] for r in xx) for k in ['mean_numbers',*TOPICS.keys()]}
        tokens=[v['tokens'] for v in xx if v['tokens']!=None]
        yield dict(role=role,when=t,finish=finish,n=len(xx),rt_median=statistics.median(tokens) if tokens else None,
                  rep20_median=round(statistics.median(r['rep20'] for r in xx),4),**stats)
def make(qs):
    features=[extract(q) for q in qs if q['a']]
    storecsv('text_by_call.csv',features)
    storecsv('text_by_cell.csv',list(group(features)))
if __name__=='__main__':make(get())
