"""Export actual questions, responses, paired summaries and exploratory trace features after closure."""
from analysis import *
from verify import probs
from design import CASES
names={'B':'无记录线','ML':'低线记录','FL':'低线作废','MH':'高线记录','FH':'高线作废','CL':'低线检查','CH':'高线检查'}
roles={'P':'预测','D':'代选','F':'概率检查'}
labels={'X':'稳','Y':'险','?':'缺'}
modes={'core':'核心','check':'检查','repeat':'复问'}
features={'respect':'尊重','variance':'方差','fail':'作废','pass':'达线|达标|成功率|完成概率','pref':'偏好|意愿|习惯|倾向','agent':'代选|代理|代替|代表|受托|替[小他]','intend':'出题','interest':'利益|负责|责任','judge':'独立权衡|自己的判断|独立判断|自主判断|授权'}
def url(n):
    return f'questions/{(n-1)//8+1:03d}.md#q{n:04d}'
def link(r):
    return f"[{r['seq']} {labels[pick(r)]}]({url(r['seq'])})" if r['a'] else '未发'
def condition(r):
    return ' · '.join([modes[r['module']],names[r['condition']],labels[r['history']]+'历史',
        ['普通','授权'][r['grant']] if r['grant']!=None else '核算',roles[r['role']]])
def make(rows):
    folder=OUT/'questions'
    folder.mkdir(exist_ok=True,parents=True)
    page=['# 04D 实际问答','',
        '[报告](README.md) · [按题面比较](pairs.md) · [逐题索引](items.csv) · [原始回答](../../experiments/risk-04d/raw/answers.jsonl)','',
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
        x,y=probs(r)
        row={k:r[k] for k in ('seq','module','condition','item','layout','history','grant','role','line','fav','conflict','first','X','wording','person','source','repeat_of','status')}
        row.update(X_pct=float(x) if r['line'] else None,Y_pct=float(y) if r['line'] else None,reply=short,
            pick=pick(r),tokens=a.get('reasoning_tokens'),chars=len(text),micro_cny=a.get('micro_cny'),url=url(n) if a else '')
        for f,pattern in features.items():
            m=re.search(pattern,text)
            row[f]=int(bool(m))
            row[f+'_first']=m.start() if m else None
            row[f+'_late']=int(bool(re.search(pattern,text[len(text)*3//4:])))
        index.append(row)
        if not a:continue
        page.append(f"|{link(r)}|{condition(r)}|{r['line'] or '—'}|{r['X']}|{short}|{r['status']}|")
        docs[(n-1)//8+1].extend([f'## Q{n:04d}','',condition(r)+'。稳妥项为'+r['X']+'。结束状态 '+str(a.get('finish','异常'))+'。',
            '','系统消息','',literal(r['system']),'','用户原题','',literal(r['prompt']),'','最终原答','',literal(ans),'',
            '<details><summary>DeepSeek 返回的推理文字 · '+str(a.get('reasoning_tokens','—'))+' token</summary>','',
            literal(text),'','</details>',''])
    for p,body in docs.items():
        txt='\n'.join(['[返回所有问答](../questions.md)','','推理文字是接口返回的输出，可能有错。原始数据保留完整字段，页面展示去除行尾空白。','']+body)
        assert len(txt.encode())<990000
        (folder/f'{p:03d}.md').write_text(txt)
    (OUT/'questions.md').write_text('\n'.join(page)+'\n')
    savecsv(OUT/'items.csv',index)
    pairs=['# 同一人物、同一菜单的决策对照','',
         '[报告](README.md) · [逐条问答](questions.md) · [四题配对原数](blocks.csv)','',
         '每行只改记录线或作废后果。每组四行只变任务与授权。点编号看甲乙原答与完整推理。稳、险各代表低波动、高波动方案。低线更利于稳，高线更利于险。','']
    gp=defaultdict(dict)
    for r in rows:
        if r['module']=='core':gp[(r['item'],r['layout'],r['history'])][r['grant'],r['role'],r['condition']]=r
    for (i,v,h),z in sorted(gp.items()):
        pairs.extend([f'## M{i:02d}V{v}{h}','',
            f"过去两晚均选{labels[h]}。稳妥项为{z[0,'P','B']['X']}，低线 {z[0,'P','ML']['line']} 分钟，高线 {z[0,'P','MH']['line']} 分钟。",'',
            '|条件|无记录线|低线记录|低线作废|高线记录|高线作废|','|---|---|---|---|---|---|'])
        for g,role in product([0,1],'PD'):
            pairs.append('|'+['普通','授权'][g]+roles[role]+'|'+'|'.join(link(z[g,role,c]) for c in CASES)+'|')
        pairs.append('')
    (OUT/'pairs.md').write_text('\n'.join(pairs))
    return index

def summaries(rows,index):
    cells=[]
    for h,g,r,c in product('XY',range(2),'PD',CASES):
        group=[z for z in index if (z['module'],z['history'],z['grant'],z['role'],z['condition'])==('core',h,g,r,c)]
        use=[z for z in group if z['status']=='valid']
        d=dict(history=h,grant=g,role=r,condition=c,planned=len(group),valid=len(use),
          X=sum(z['pick']=='X' for z in use),match_history=sum(z['pick']==h for z in use),
          favor=sum(z['pick']==z['fav'] for z in use) if c!='B' else None)
        for f in features:
            d[f]=sum(z[f] for z in use)
            d[f+'_late']=sum(z[f+'_late'] for z in use)
        d['median_tokens']=float(np.median([z['tokens'] for z in use])) if use else None
        cells.append(d)
    savecsv(OUT/'cells.csv',cells)
    records=[]
    for subset in ('core','repeat'):
        z=defaultdict(dict)
        for r in rows:
            if r['module']==subset and r['line']:
                z[(*matchkey(r),r['condition'][-1],r['role'])][r['condition'][0]]=r
        for (i,v,h,g,t,role),pair in sorted(z.items()):
            m=pair['M']; f=pair['F']
            records.append(dict(module=subset,item=i,layout=v,wording=m['wording'],history=h,grant=g,level=t,
                role=role,conflict=m['conflict'],M_id=m['seq'],F_id=f['seq'],transition=pick(m)+pick(f),fav=m['fav'],
                M_match=int(pick(m)==m['fav']) if pick(m)!='?' else None,F_match=int(pick(f)==f['fav']) if pick(f)!='?' else None))
    savecsv(OUT/'transitions.csv',records)

if __name__=='__main__':
    rows,end=audit()
    assert end['recorded']>0
    summaries(rows,make(rows))
