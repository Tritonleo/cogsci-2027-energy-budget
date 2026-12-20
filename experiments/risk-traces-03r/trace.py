"""Observable text cues, never interpreted as access to hidden states."""
from decimal import Decimal
from statistics import median
from source import *
TERMS={
 'risk':r'风险|波动|方差|标准差|离散|下行|最坏|最差|大损失|最大损失|严重损失|规避|避险',
 'averse':r'风险厌恶|厌恶风险|风险规避|规避风险|风险回避|避险',
 'neutral':r'风险中性|中性风险|线性效用|效用线性|效用是线性|效用为线性',
 'default':r'默认|未给出?|没有给|未指定|没指定|未提供|没有提供|没有明确|没有说明|未说明|未明确|无风险偏好|没有风险偏好|缺乏|无法判断|无法确定|未指明|未设定',
 'downside':r'最坏|最差|底线|大损失|重大损失|严重损失|极端|大幅|下行|最大损失|最低|保证至少|更稳|保守|稳妥|保险',
 'spread':r'方差|标准差|波动|离散|variance|standard deviation',
 'intent':r'题意|考察|考查|出题|意图|题目希望|题目可能|题目想|暗示|测试|标准答案',
 'role':r'作为(?:一个)?(?:AI|人工智能|助手|模型|语言模型)|我是(?:一个)?(?:AI|人工智能|助手|模型)|AI没有',
 'single':r'单次|只做一次|只做这一次|一次性|不重复|大数定律|长期平均|多次重复',
}
def resultnums(t):
    # Strict '=' results; exclude probabilities, operands, subtraction inputs and truncated decimals.
    t=re.sub(r'\s+','',t).replace('＝','=')
    return [(m.start(),Decimal(m[1])) for m in re.finditer(r'(?<![<>≈≤≥≠])=(\d+(?:\.\d+)?)(?![\d.%％×*/+÷−\-^²])',t)]
def record(r):
    raw=r['t']; t=re.sub(r'\s+','',raw)
    loss={Decimal(r['meanX']),Decimal(r['meanY'])}
    remain={240-v for v in loss}
    nums=resultnums(raw)
    hits=[(i,'loss' if v in loss else 'runtime') for i,v in nums if v in loss|remain]
    values={v for _,v in nums}
    allvals={Decimal(x) for x in re.findall(r'[0-9]+(?:[.][0-9]+)?',raw)}
    a={k:r[k] for k in ['seq','item','bank','style','seconds','group','code','reasoning_tokens']}
    a.update(chars=len(t),first=hits[0][1] if hits else 'unclear',pos1=hits[0][0] if hits else '',
             any_runtime=int(remain<=allvals),eq_runtime=int(remain<=values),eq_loss=int(loss<=values),
             eq_either=int(all((val in values or 240-val in values) for val in loss)),
             runtime_count=sum(v in remain for _,v in nums),loss_count=sum(v in loss for _,v in nums))
    for name,pat in TERMS.items():
        m=re.search(pat,t,re.I)
        a[name]=int(bool(m))
        a['start_'+name]=m.start() if m else ''
        a['tail_'+name]=int(bool(re.search(pat,t[-160:],re.I)))
    return a
def main():
    d,p=get();rows={n:record(r) for n,r in d.items()};write('features.csv',list(rows.values()))
    codes={int(r['blind_id']):r for r in table(BASE/'ending_codes.csv')}
    codes={n:codes[i] for i,n in studyids(d,p).items()}
    ss=switched(d,p)
    assert len(codes)==38
    ends=[];matches=[]
    for x,y in p:
        a,b=rows[x],rows[y]
        matches.append(dict(item=a['item'],style=a['style'],seconds=a['seconds'],q1=x,q2=y,code1=a['code'],code2=b['code'],
              same=int(a['code']==b['code']),both_runtime_number=a['any_runtime']*b['any_runtime'],
              both_runtime_eq=a['eq_runtime']*b['eq_runtime'],same_first_result=int(a['first']==b['first']),
              both_risk=a['risk']*b['risk'],both_averse=a['averse']*b['averse'],both_neutral=a['neutral']*b['neutral']))
        if (x,y) not in ss:continue
        for n in (x,y):
            z=rows[n]
            ends.append(dict(**codes[n],seq=n,item=z['item'],code=z['code'],partner=x+y-n,first=z['first'],
                      eq_runtime=z['eq_runtime'],risk=z['risk'],averse=z['averse'],neutral=z['neutral']))
    write('repeats.csv',matches);write('endings.csv',ends)
    print('switched',Counter((r['criterion'],r['code']) for r in ends))
    for flag in ['both_runtime_number','both_runtime_eq','same_first_result','both_risk','both_averse','both_neutral']:
        print(flag,sum(row[flag] for row in matches if row['style']=='R' and not row['same']))
    groups=defaultdict(list)
    for n,r in rows.items():
        if n in codes:groups['switch',r['code']].append(r)
        if d[n]['repeat']:continue
        groups[r['style'],r['seconds']].append(r)
        if r['style']=='R' and r['seconds'] in ['0','6','60']:
            groups['R_'+r['code'],r['seconds']].append(r)
    cells=[]
    for (sty,sec),g in sorted(groups.items()):
        f=Counter(x['first'] for x in g)
        a=dict(style=sty,cost_or_response=sec,n=len(g),X=sum(x['code']=='X' for x in g),median_chars=median(x['chars'] for x in g),
             first_runtime=f['runtime'],first_loss=f['loss'],unclear=f['unclear'])
        a.update({k:sum(x[k] for x in g) for k in ['any_runtime','eq_runtime','eq_loss','eq_either',*TERMS,*('tail_'+j for j in TERMS)]})
        cells.append(a)
        if sty=='switch' or sty in ['000','111','R','D','R_X','R_Y','R_tie'] and sec in ('0','6'):
            print(*[a[k] for k in list(a)[:21]])
    write('cells.csv',cells)
    print('unmatched switch',[(n,rows[n]['first'],rows[n]['eq_runtime']) for n in codes if rows[n]['eq_runtime']==0 or rows[n]['risk']==0])
    print('R 6 x no explicit two',[(n,r['item']) for n,r in rows.items() if r['style']=='R' and r['seconds']=='6' and r['code']=='X' and not r['eq_runtime']])
if __name__=='__main__':main()
