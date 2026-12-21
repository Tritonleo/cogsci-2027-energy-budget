"""Make an index and exact question/answer records, with the remote model's text collapsed."""
from pathlib import Path
from score import *
GROUP={'main':'两种不确定方案','certain':'确定性溢价','reserve20':'储备 20','reserve140':'储备 140',
    'reply':'回答','rewrite':'改写','repeat':'原文重复','legacy':'上轮概率题修正','numeric':'数值核验','tail':'方差与最大损失'}
TASK={'risk':'风险更大','choice':'更愿选','prob':'概率','mean':'平均损失'}
def literal(text):
    text=re.sub(r'[ \t]+(?=\n)','',text)
    wrap='~'*max(3,1+max((len(t) for t in re.findall(r'~+',text)),default=0))
    return f'{wrap}text\n{text}\n{wrap}'
def page_key(x):
    if x['group']=='legacy':return 'legacy'
    if x['group']=='tail':return 'tail'
    return x['item']
def main():
    with (OUT/'items.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    raw={str(x['seq']):x for x in load(BASE/'raw/answers.jsonl')}
    qs={str(r['seq']):r for r in load(BASE/'plan.jsonl')}
    (OUT/'questions').mkdir(exist_ok=True)
    lines=['# 全部 1,016 次实际问答','',
        '[回到结论](README.md) · [原始响应](../../experiments/risk-perception-02/raw/answers.jsonl) · [逐条 CSV](items.csv)','',
        '点击序号看原题、最终回答及可展开的 DeepSeek 推理文本。每题单独开启新对话。表格中“原答”为实际返回，X 和 Y 是研究者按数值定义的方案。两种不确定方案中 X 较常发生、单次损失较小，Y 较少发生、单次损失较大。确定性溢价题中 X 是确定方案，Y 是赌局。尾部对照中 X 方差较大，Y 最大损失较大。题目只显示甲乙。','']
    def k(x):return (list(GROUP).index(x['group']),x['item'],float(x['d'] or 0),x['version'],x['task'])
    for key in sorted({page_key(r) for r in rows}):
        rr=sorted([r for r in rows if page_key(r)==key],key=k)
        title=key
        if key.startswith('L'):
            mean,f,h=BANK[int(key[1:])-1]
            title+=f' · 等均值时为 {mean} 分钟，单次损失 {f} 或 {h} 分钟'
        elif key=='tail':title='尾部与波动对照'
        else:title='上轮 24 道概率检查题，更正输出要求'
        lines+=[f'## [{title}](questions/{key}.md)','',
                '|序号|任务|所问|X 代号|甲乙谁先|X 均值|Y 均值|原答|推理 token|',
                '|---:|---|---|---|---|---:|---:|---|---:|']
        page=[f'# {title} · {len(rr)} 次问答','[结论](../README.md) · [全部 1,016 次索引](../questions.md) · [原始响应](../../../experiments/risk-perception-02/raw/answers.jsonl)',
           '以下是 DeepSeek Flash 低思考模式对实验题返回的原文。推理文本来自第三方 API 的 reasoning_content 字段，可能包含错误。展示版只清理换行前空格，归档保留原始字段。实验者复算结果单独标出。',
           '每次独立请求的系统消息相同。',literal(rr[0]['system'])]
        for r in rr:
            n=r['seq']
            q=qs[n]
            a=raw[n]
            tag=f'Q{int(n):04d}'
            assert q['prompt']==r['question'] and a['answer']==r['answer']
            avg=['—','—'] if key=='legacy' else [r['meanX'],r['meanY']]
            shown=r['answer'].replace('|','／').replace('\n',' ')[:80] or '（空）'
            lines.append(f"|[{tag}](questions/{key}.md#{tag.lower()})|{GROUP[r['group']]}|{TASK[r['task']]}|{r['X']}|{r['label_first']}|{avg[0]}|{avg[1]}|`{shown}`|{r['reasoning_tokens']}|")
            page.extend([f'## {tag}',f"{GROUP[r['group']]} · {TASK[r['task']]} · {r['item']} · {a['reasoning_tokens']} 个推理 token · {a['finish']}",
                 '**发送的问题**',literal(q['prompt']),'**最终回答原文**',literal(a['answer'])])
            if q['task'] in ['prob','mean']:
                page.append('研究者复算为 '+r['reference']+'。'+('符合预设要求。' if r['code']=='ok' else '未通过预设检查。'))
            else:
                labels=q['X']+('乙' if q['X']=='甲' else '甲')
                page.append(f"研究者计算的平均损失分别为{labels[0]} {float(r['meanX']):g} 分钟和{labels[1]} {float(r['meanY']):g} 分钟。")
            page.extend(['<details><summary>展开 DeepSeek 返回的推理正文</summary>',literal(a['reasoning_content']),'</details>'])
        lines.append('')
        path=OUT/'questions'/(key+'.md')
        path.write_text('\n\n'.join(page)+'\n',encoding='utf-8')
        txt=path.read_text()
        for r in rr:
            n=r['seq']
            chunk=txt.split(f"## Q{int(n):04d}\n")[1].split('\n## Q')[0]
            assert all(literal(t) in chunk for t in [qs[n]['prompt'],raw[n]['answer'],raw[n]['reasoning_content']])
    (OUT/'questions.md').write_text('\n'.join(lines),encoding='utf-8')
    print('Checked archived and rendered questions, responses and traces',len(rows))
if __name__=='__main__':main()
