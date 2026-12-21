"""Generate an indexed copy of the API questions and answers, checking every entry."""
from score import *
def literal(s):
    text=re.sub(r'[ \t]+(?=\n)','',s)
    fence='~'*max([3]+[len(q)+1 for q in re.findall(r'~+',text)])
    return fence+'text\n'+text+'\n'+fence
def label(s):
    if s in {'000','R','D','111','S'}:
        return {'000':'原版','R':'整段改写','D':'整段改写仅去掉“对你”','111':'第三轮近似改写，已纠正无损失概率','S':'两概率都写，损失在前'}[s]
    return ' / '.join([('愿意选','会采用')[int(s[0])],('先写损失','先写完整运行')[int(s[1])],
                       ('没有偏好','没有差别')[int(s[2])]])
def main():
    rows=table('items.csv')
    q={str(r['seq']):r for r in load(BASE/'plan.jsonl')}
    a={str(r['seq']):r for r in load(BASE/'raw/answers.jsonl')}
    assert len(a)==len(rows)
    (OUT/'questions').mkdir(exist_ok=True)
    idx=[f'# 重做 03R · {len(rows):,} 次实际问答','',
         '[结论](README.md) · [首批 96 问](anchors.md) · [逐次 CSV](items.csv) · [原始记录](../../experiments/risk-perception-03r/raw/answers.jsonl)','',
         '每行链接到完整题面和原答，可展开查看 DeepSeek 接口返回的推理文本。X 是低方差的常见小损失方案，Y 是罕见大损失方案。秒数为 X 平均损失减 Y 平均损失，正数表示选择 X 有额外代价。每次独立提问。L 和 N 分别用第二轮与第三轮的数字。','',
         '000 为原版，R 为第二轮完整改写，D 仅删“对你”，111 为第三轮修订后的近似改写，S 为明确写出两概率且先写损失。三位代码依次对应“采用”、先写无损失数值、“没有差别”。','']
    by_item=split(rows,'item')
    anchors=['# 第二轮 96 道原文复现','', '[报告](README.md) · [所有问答](questions.md)','',
      '同一行的 4 次原版和改写均在同样的数字、标签与顺序下作答。点击某次原答即可查看题目。X 是波动小的一方。正文中的“同”均为模型原答。','',
      '|材料|版本|X 标签|第二轮原版|本轮原版|第二轮完整改写|本轮完整改写|','|---|---|---|---|---|---|---|']
    prior={r['seq']:r for r in load(BASE.parent/'risk-perception-02/raw/answers.jsonl')}
    def tag(r):return f"Q{int(r['seq']):04d}"
    def link(r):return f"questions/{r['item']}.md#{tag(r).lower()}"
    for (key,),rr in sorted(by_item.items()):
        seqs=sorted(rr,key=lambda r:(r['group'].endswith('repeat'),r['style'],int(r['seconds']),r['version']))
        header=f"{key} · {len(rr)} 次"
        page=[f'# {header}','[结论](../README.md) · [首批复现](../anchors.md) · [全部记录](../questions.md)',
          '各次为独立对话，顺序由计划序号标识，按条件分组展示。系统消息均为下文。展示页去掉行尾空格，原始字段未改动。',literal(q[rr[0]['seq']]['system'])]
        idx.extend([f'## [{header}](questions/{key}.md)','',
          '|编号|问法|X 额外秒数|X 标签|原答|归类|推理 token|','|---|---|---:|---|---|---|---:|'])
        for r in seqs:
            n=r['seq'];qq=q[n];aa=a[n]
            assert qq['prompt']==r['question'] and aa['answer']==r['answer']
            sty=r['style'];stage={'anchor':'原样复现','bridge':'同题对照','main':'第三轮修订主测','spell':'显式概率对照','Lrepeat':'末批复问','repeat':'末批复问'}[r['group']]
            desc=label(sty); cost=int(r['seconds'])
            shown=aa['answer'].replace('|','／').replace('\n',' ')[:80] or '空'
            idx.append(f"|[{tag(r)}]({link(r)})|{sty} {'复问' if r['group'].endswith('repeat') else ''}|{cost:+d}|{r['X']}|{shown}|{r['code']}|{r['reasoning_tokens']}|")
            x=r['X'];y='乙' if x=='甲' else '甲'
            page.extend([f"## {tag(r)}",f"{stage} · {desc} · X 额外 {cost:+d} 秒 · {r['reasoning_tokens']} 推理 token · {r['finish']}",
                '**实际问题**',literal(qq['prompt']),'**最终回答原文**',literal(aa['answer']),
                f"研究者复算，X（{x}）平均损失 {float(r['meanX']):g} 分钟，方差 {float(r['varX']):g}。Y（{y}）平均损失 {float(r['meanY']):g} 分钟，方差 {float(r['varY']):g}。方差单位为分钟²。",
                '<details><summary>DeepSeek 返回的推理文本，可能含有错误</summary>',literal(aa['reasoning_content']),'</details>'])
        idx.append('')
        f=OUT/'questions'/f'{key}.md'
        f.write_text('\n\n'.join(page)+'\n')
        text=f.read_text()
        assert text.count('<details>')==len(rr)
        for r in rr:
            n=r['seq']
            s=text.split('## '+tag(r)+'\n',1)[1].split('\n## Q',1)[0]
            assert all(literal(v) in s for v in [q[n]['prompt'],a[n]['answer'],a[n]['reasoning_content']])
        if key.startswith('L'):
            anchor=[r for r in rr if r['group']=='anchor']
            for (version,),pair in sorted(split(anchor,'version').items()):
                cells=[]
                for r in sorted(pair,key=lambda r:r['style']):
                    j=int(r['source_seq'])
                    assert r['payload_hash']==prior[j]['payload_hash']
                    cells.extend([f"[{prior[j]['answer']}](../risk-perception-02/questions/{key}.md#q{j:04d})",
                                  f"[{r['answer']}]({link(r)})"])
                anchors.append('|'+ '|'.join([key,version,pair[0]['X'],*cells])+'|')
    (OUT/'questions.md').write_text('\n'.join(idx))
    (OUT/'anchors.md').write_text('\n'.join(anchors)+'\n')
    print('Verified rendered question, original answer and trace',len(rows))
if __name__=='__main__':main()
