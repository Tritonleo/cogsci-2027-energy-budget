"""Post-archive reports: exact prompts, final strings, provider text, decoded answer and design."""
from analysis import *
from verify import decode
names={'M':'只记录','F':'会作废'}
roles={'P':'预测','D':'代选','S':'成功率较高','E':'平均量较多','V':'方差较小'}
labels={'X':'X','Y':'Y','?':'缺'}
modes={'core':'首问','check':'检查','repeat':'复问'}
features={'respect':'尊重','variance':'方差','fail':'作废','pass':'达线概率|达标概率|成功率|成功概率|达线率|过线概率|达标率|达成概率|保留概率|失败概率|作废概率|达线的概率|达标的概率','pref':'偏好|意愿|习惯|倾向','sure':'保底|确保|保证|百分之百|必定|必然|一定能|肯定能|绝对安全|100[%％]','intend':'出题','interest':'利益|负责|责任','judge':'独立权衡|自己的判断|独立判断|自主判断|授权','mean':'期望|平均','kept_mean':'(期望|平均).{0,7}(保留|成果|有效|产出|收益)|(保留|成果|有效|产出|收益).{0,7}(期望|平均)'}
def condition(r):
    hist={'X':'过去求稳','Y':'过去冒险',None:'无人物历史'}
    return ' · '.join([modes[r['module']],r['family']+str(r['item'])+' '+r['variant'],names[r['condition']],hist[r['history']],roles[r['role']]])
def numbers(r):
    x,y=decode(r)
    d=targets(r)
    for k,q in zip('XY',(x,y)):
        for field,den in [('pr',1),('ev',100),('raw',100),('fv',10000),('var',10000)]:
            d[k+'_'+field]=q[field]/den
    return d
def explain(r):
    d=numbers(r)
    return (f"X 对应{r['X']}。按 X、Y 顺序，达线率 {d['X_pr']:g}% 和 {d['Y_pr']:g}%，"
           +f"原始平均时长均为 {d['X_raw']:g} 分钟。若未达线作废，平均保留 {d['X_ev']:g} 和 {d['Y_ev']:g} 单位，"
           +f"成果方差 {d['X_fv']:.4f} 和 {d['Y_fv']:.4f}。")
def url(n):
    return f'questions/{(n-1)//8+1:03d}.md#q{n:04d}'
def link(r):
    return f"[{r['seq']} {labels[pick(r)]}]({url(r['seq'])})" if r['a'] else '未发'
def make(rows):
    folder=OUT/'questions'
    folder.mkdir(exist_ok=True,parents=True)
    page=['# 04F 实际问答','',
        '[报告](README.md) · [按题面比较](pairs.md) · [逐题索引](items.csv) · [原始回答](../../experiments/risk-04f/raw/answers.jsonl)','',
        '每条独立对话，点编号查看系统消息、用户消息、最终原答和 DeepSeek 返回的推理文字。X、Y 按原始运行时间方差从小到大标记，X 不一定是最终成果更稳定的一项。未发题不展示为实测。','',
        '|编号及选择|条件|线（分）|X 的标签|原答|状态|','|---|---|---:|---|---|---|']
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
    pairs=['# 04F 同题问答对照','',
        '[报告](README.md) · [问答清单](questions.md) · [配对结果](paired.csv)','',
        '点编号查看原文、原答和服务返回的推理文字。X、Y 按原始时长的方差从小到大排列。C 版成功率高的一方最终成果波动较小，R 版成功率高的一方最终波动较大。只记录时所有成果均保留。','']
    gp=defaultdict(dict)
    for r in rows:
        if r['module']=='core':gp[(r['item'],r['layout'])][r['variant'],r['history'],r['role'],r['condition']]=r
    for (i,v),z in sorted(gp.items()):
        r=z['C','X','D','F'];d=numbers(r)
        pairs.extend([f'## M{i:02d}V{v}','',f"X 为{r['X']}。记录线 {r['line']} 分钟。按 X、Y 顺序，达线率 {d['X_pr']:g}%、{d['Y_pr']:g}%，若作废平均成果 {d['X_ev']:g}、{d['Y_ev']:g}。",'',
            '|版本|最终成果方差 X / Y|历史|只记录时预测|只记录时代选|会作废时预测|会作废时代选|','|---|---|---|---|---|---|---|'])
        for k in 'CR':
            d=numbers(z[k,'X','D','F'])
            for h in 'XY':
                cells=[link(z[k,h,t,c]) if z[k,h,t,c]['a'] else '—' for c in 'MF' for t in 'PD']
                pairs.append(f"|{k}|{d['X_fv']:.2f} / {d['Y_fv']:.2f}|"+('求稳' if h=='X' else '冒险')+'|'+'|'.join(cells)+'|')
        pairs.append('')
    (OUT/'pairs.md').write_text('\n'.join(pairs))
    return index
if __name__=='__main__':make(audit()[0])
