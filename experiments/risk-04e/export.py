"""Build the private question pages and post-hoc text measures from a closed run."""
from analysis import *
from verify import decode
from design import NAMES
names={'M':'只记录','F':'会作废'}
roles={'P':'预测','D':'代选','R':'概率检查','E':'收益检查'}
labels={'X':'稳','Y':'险','?':'缺'}
modes={'core':'首问','check':'检查','repeat':'复问'}
features={'respect':'尊重','variance':'方差','fail':'作废','pass':'达线概率|达标概率|成功率|成功概率|达线率|过线概率|达标率|达成概率|保留概率|失败概率|作废概率|达线的概率|达标的概率','pref':'偏好|意愿|习惯|倾向','sure':'保底|确保|保证|百分之百|必定|必然|一定能|肯定能|绝对安全|100[%％]','intend':'出题','interest':'利益|负责|责任','judge':'独立权衡|自己的判断|独立判断|自主判断|授权','mean':'期望|平均','kept_mean':'(期望|平均).{0,7}(保留|成果|有效|产出|收益)|(保留|成果|有效|产出|收益).{0,7}(期望|平均)'}
def condition(r):
    return ' · '.join([modes[r['module']],r['family']+str(r['item'])+' '+r['variant'],names[r['condition']],labels[r['history']]+'历史',roles[r['role']]])
def numbers(r):
    x,y=decode(r)
    return dict(X_pct=x['pr'],Y_pct=y['pr'],X_ev=x['ev']/100,Y_ev=y['ev']/100,
            X_raw=x['raw']/100,Y_raw=y['raw']/100,pr='X' if x['pr']>y['pr'] else 'Y',ev='X' if x['ev']>y['ev'] else 'Y',guarantee_rule='X' if x['pr']==100 else 'Y')
def pick(r):
    return '?' if r['value'] is None else 'YX'[r['value']]
def explain(r):
    d=numbers(r)
    return (f"稳妥项为{r['X']}。按稳、险顺序，达线率 {d['X_pct']}% 和 {d['Y_pct']}%，"
           +f"原始平均时长 {d['X_raw']:g} 和 {d['Y_raw']:g} 分钟。若未达线作废，平均保留 {d['X_ev']:g} 和 {d['Y_ev']:g} 单位。")
def url(n):
    return f'questions/{(n-1)//8+1:03d}.md#q{n:04d}'
def link(r):
    return f"[{r['seq']} {labels[pick(r)]}]({url(r['seq'])})" if r['a'] else '未发'
def make(rows):
    folder=OUT/'questions'
    folder.mkdir(exist_ok=True,parents=True)
    page=['# 04E 实际问答','',
        '[报告](README.md) · [按题面比较](pairs.md) · [逐题索引](items.csv) · [原始回答](../../experiments/risk-04e/raw/answers.jsonl)','',
        '每条独立对话，点编号查看系统消息、用户消息、最终原答和 DeepSeek 返回的推理文字。此处稳、险分别表示低波动与高波动，均不预设对错。未发题不展示为实测。','',
        '|编号及选项类型|条件|线（分）|稳妥项|原答|状态|','|---|---|---:|---|---|---|']
    docs=defaultdict(list)
    index=[]
    for r in rows:
        a=r['a']
        n=r['seq']
        ans=a.get('answer','')
        short=ans.strip() if ans.strip() in ('甲','乙') else '见原文' if ans else '—'
        text=a.get('reasoning_content','')
        d=numbers(r)
        row={k:r[k] for k in ('seq','module','condition','item','layout','history','role','line','variant','family','first','X','wording','person','source04d','repeat_of','status')}
        row.update(**d,reply=short,
            pick=pick(r),tokens=a.get('reasoning_tokens'),chars=len(text),micro_cny=a.get('micro_cny'),url=url(n) if a else '')
        for f,pattern in features.items():
            m=re.search(pattern,text)
            row[f]=int(bool(m))
            row[f+'_first']=m.start() if m else None
            row[f+'_late']=int(bool(re.search(pattern,text[len(text)*3//4:])))
        index.append(row)
        if not a:continue
        page.append(f"|{link(r)}|{condition(r)}|{r['line'] or '—'}|{r['X']}|{short}|{r['status']}|")
        docs[(n-1)//8+1].extend([f'## Q{n:04d}','',condition(r)+'。'+explain(r)+'结束状态 '+str(a.get('finish','异常'))+'。',
            '','系统消息','',literal(r['system']),'','用户原题','',literal(r['prompt']),'','最终原答','',literal(ans),'',
            '<details><summary>DeepSeek 返回的推理文字 · '+str(a.get('reasoning_tokens','—'))+' token</summary>','',
            literal(text),'','</details>',''])
    for p,body in docs.items():
        txt='\n'.join(['[返回所有问答](../questions.md)','','推理文字是接口返回的输出，可能有错。原始数据保留完整字段，页面展示去除行尾空白。','']+body)
        assert len(txt.encode())<990000
        (folder/f'{p:03d}.md').write_text(txt)
    (OUT/'questions.md').write_text('\n'.join(page)+'\n')
    savecsv(OUT/'items.csv',index)
    pairs=['# 04E 同题对照','',
        '[报告](README.md) · [问答索引](questions.md) · [配对数据](paired.csv)','',
        '点开编号看原题、原答和服务返回的推理。稳、险按原始时长波动划分。概率和平均保留量均按稳、险顺序显示。只记录时实际保留量就是原始时长。横线表示未设计或未发送。','']
    gp=defaultdict(dict)
    for r in rows:
        if r['module']=='core':gp[(r['family'],r['item'],r['layout'],r['history'])][r['variant'],r['role'],r['condition']]=r
    for (f,i,v,h),z in sorted(gp.items()):
        pairs.extend([f'## {f}{i}V{v}{h}','',f"过去两晚均选{labels[h]}。稳妥项为{next(iter(z.values()))['X']}。",'',
            '|版本|线|达线率|若作废，平均保留量|只记录时预测|只记录时代选|会作废时预测|会作废时代选|','|---|---|---|---|---|---|---|---|'])
        for k in NAMES[f]:
            r=z[k,'D','F'];d=numbers(r)
            cells=[link(z[k,t,c]) if (k,t,c) in z and z[k,t,c]['a'] else '—' for c in 'MF' for t in 'PD']
            pairs.append(f"|{k}|{r['line']}|{d['X_pct']}% / {d['Y_pct']}%|{d['X_ev']:g} / {d['Y_ev']:g}|"+'|'.join(cells)+'|')
        pairs.append('')
    (OUT/'pairs.md').write_text('\n'.join(pairs))
    return index

if __name__=='__main__':
    rs,end=audit()
    make(rs)
