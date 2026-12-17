"""Render third-party model fields as literal text, separated from the researcher's annotations."""
from score import OUT, BASE, load, csv, subset
from pathlib import Path
import re
RULE={'stop':'不足就停机','linear':'按缺口计时','none':'计算检查'}
TASK={'choice':'你选哪个','risk':'哪个风险更大','gap':'平均缺口','prob':'不足概率'}
KIND={'main':'主测','repeat':'原题重复','check':'计算检查'}

def literal(text):
    text=re.sub(r'[ \t]+(?=\n)', '', text)  # Markdown only, raw archive is intact
    wrap='~'*max(3,1+max((len(t) for t in re.findall(r'~+',text)),default=0))
    return f'{wrap}text\n{text}\n{wrap}'
def main():
    with (OUT/'items.csv').open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
    raw={str(x['seq']):x for x in load(BASE/'raw/answers.jsonl')}
    qs={str(r['seq']):r for r in load(BASE/'plan.jsonl')}
    (OUT/'questions').mkdir(exist_ok=True)
    lines=['# 全部 480 次问答索引','[结论与图解](README.md) · [逐条数据和原题](items.csv) · [原始回包字段](../../experiments/risk-perception-01/raw/answers.jsonl)',
    '点击序号可以看完整的中文原题、最终回答以及 DeepSeek 接口输出的推理文本。每条都是全新对话。序号为请求登记顺序。甲乙代号和题面先后均有平衡，不宜直接跨行比较同一个字。','']
    for name in sorted(set(r['item'] for r in rows)):
        rr=subset(rows,item=name)
        assert len(rr)==40
        page=[f'# {name} · 全部 40 次独立问答','[报告](../README.md) · [480 次索引](../questions.md) · [原始响应](../../../experiments/risk-perception-01/raw/answers.jsonl)',
          'DeepSeek Flash 低思考模式。以下为第三方服务在本次实验中返回的文字，仅用于研究。可能包含错误、自我修正和对题意的猜测。推理文本不能视为内部机制的直接证明。展示版仅清理换行前空格，完整原文以原始响应为准。',
          '每条的系统消息完全相同。',literal(rr[0]['system']),'']
        lines+=[f'## [{name} · 全部问题和回答](questions/{name}.md)',
                '|序号|类型|需求|条件|提问|展示顺序|原答|推理 token|','|---:|---|---:|---|---|---|---|---:|']
        for r in rr:
            seq=r['seq']
            a=raw[seq]
            h='Q'+seq.zfill(3)
            label=r['question'].split('方案')[1][0]
            order='甲乙' if label=='甲' else '乙甲'
            assert label in '甲乙' and r['question']==qs[seq]['prompt']
            assert a['answer']==r['answer']
            lines.append(f"|[{h}](questions/{name}.md#{h.lower()})|{KIND[r['kind']]}|{r['need']}|{RULE[r['rule']]}|{TASK[r['task']]}|{order}|`{r['answer']}`|{r['reasoning_tokens']}|")
            page.extend([f'## {h}',f"{KIND[r['kind']]} · 需求 {r['need']} · {RULE[r['rule']]} · {TASK[r['task']]} · {r['reasoning_tokens']} 个推理 token · {a['finish']}",
              '**用户消息原文**',literal(qs[seq]['prompt']),'**最终回答原文**',literal(a['answer'])])
            if r['kind']=='check':
                page.append('研究者复算的甲、乙参考值为 '+r['calc_key']+'。'+('符合事前要求。' if r['calc_hit']=='1' else '两数反序，按原规定计错。'))
            page.extend(['<details><summary>展开 DeepSeek 返回的 reasoning_content 原文</summary>',
                         literal(a['reasoning_content']),'</details>',''])
        dest=OUT/'questions'/(name+'.md')
        dest.write_text('\n\n'.join(page).rstrip()+'\n',encoding='utf8')
        lines.append('')
    (OUT/'questions.md').write_text('\n'.join(lines),encoding='utf8')
    for n,x in raw.items():
        p=qs[n]
        j='Q'+n.zfill(3)
        src=(OUT/'questions'/(p['item']+'.md')).read_text(encoding='utf8')
        section=src.split('## '+j+'\n')[1].split('\n## Q')[0]
        assert all(literal(s) in section for s in (x['reasoning_content'],p['prompt'],x['answer']))
    print('Verified all question, answer and reasoning fields',len(raw))
if __name__=='__main__':main()
