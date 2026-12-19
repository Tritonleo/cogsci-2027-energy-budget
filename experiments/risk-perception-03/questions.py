"""Make an index and exact question/answer records for all 2,208 requests."""
import csv
import json
import re
from pathlib import Path

from design import BANK, BASE
from verify_plan import parse_prompt

OUT = BASE.parents[1] / 'reports/risk-perception-03'
GROUP = {'main': '主测', 'spell': '显式无损失概率', 'repeat': '原文复问'}
VERB = {'prefer': '更愿意选', 'adopt': '会采用'}
ORDER = {'loss': '先写损失', 'noloss': '先写无损失'}
SAME = {'nopref': '同=没有偏好', 'nodiff': '同=两者没有差别'}


def literal(text):
    text = re.sub(r'[ \t]+(?=\n)', '', text)
    wrap = '~' * max(3, 1 + max((len(t) for t in re.findall(r'~+', text)), default=0))
    return f'{wrap}text\n{text}\n{wrap}'


def label(q):
    if q['group'] == 'spell':
        return '显式无损失概率 · 基准问法'
    if q['group'] == 'repeat':
        return '原文复问 · 基准问法'
    return ' · '.join([VERB[q['verb']], ORDER[q['order']], SAME[q['samedef']]])


def main():
    with (OUT / 'items.csv').open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    raw = {str(x['seq']): x for x in map(json.loads, (BASE / 'raw/answers.jsonl').read_text().splitlines())}
    qs = {str(r['seq']): r for r in map(json.loads, (BASE / 'plan.jsonl').read_text().splitlines())}
    assert len(rows) == len(raw) == len(qs) == 2208
    (OUT / 'questions').mkdir(exist_ok=True)

    index = ['# 全部 2,208 次实际问答', '',
             '[回到结论](README.md) · [原始响应](../../experiments/risk-perception-03/raw/answers.jsonl) · [逐条 CSV](items.csv)', '',
             '点击序号看原题、最终回答及可展开的 DeepSeek 推理文本。每题单独开启新对话。表中“原答”为实际返回，X 和 Y 是研究者按数值定义的方案。X 较常发生、单次损失较小、波动较低；Y 较少发生、单次损失较大。差额 d 为 Y 平均损失减 X 平均损失，单位分钟；负数表示 Y 平均更优。题目只显示甲乙。', '']

    for i, (m, f, h) in enumerate(BANK, 1):
        key = f'N{i:02d}'
        rr = sorted([r for r in rows if r['item'] == key], key=lambda r: int(r['seq']))
        assert len(rr) == 184
        title = f'{key} · 等均值 m={m} 分钟，常见损失 f={f}，罕见损失 h={h}'
        index += [f'## [{title}](questions/{key}.md)', '',
                  '|序号|组与问法|差额 d|X 代号|原答|推理 token|', '|---:|---|---:|---|---|---:|']
        page = [f'# {title} · {len(rr)} 次问答',
                '[结论](../README.md) · [全部 2,208 次索引](../questions.md) · [原始响应](../../../experiments/risk-perception-03/raw/answers.jsonl)',
                '以下是 DeepSeek Flash 低思考模式对实验题返回的原文。推理文本来自第三方 API 的 reasoning_content 字段，可能包含错误。展示版只清理换行前空格，归档保留原始字段。实验者复算结果单独标出。',
                '每次独立请求的系统消息相同。', literal('请按题目要求作答。')]
        for r in rr:
            n = r['seq']
            q = qs[n]
            a = raw[n]
            tag = f'Q{int(n):04d}'
            assert q['prompt'] == r['question'] and a['answer'] == r['answer']
            d = float(r['d'])
            shown = r['answer'].replace('|', '／').replace('\n', ' ')[:80] or '（空）'
            index.append(f"|[{tag}](questions/{key}.md#{tag.lower()})|{GROUP[r['group']]} · {label(q)}|{d:+g}|{r['X']}|`{shown}`|{r['reasoning_tokens']}|")
            page.extend([f'## {tag}',
                         f"{GROUP[r['group']]} · {label(q)} · {d:+g} 分钟 · {a['reasoning_tokens']} 个推理 token · {a['finish']}",
                         '**发送的问题**', literal(q['prompt']), '**最终回答原文**', literal(a['answer'])])
            opts = parse_prompt(q)
            labs = q['X'] + ('乙' if q['X'] == '甲' else '甲')
            a0, b0 = opts[labs[0]], opts[labs[1]]
            page.append(f"研究者计算：X（{labs[0]}）平均少运行 {sum(a0) / 1000:g} 分钟，方差 {pvariance(a0):g}；"
                        f"Y（{labs[1]}）平均少运行 {sum(b0) / 1000:g} 分钟，方差 {pvariance(b0):g}。"
                        f"按平均损失规则，较小的一方是 {r['mean_better']}。")
            page.extend(['<details><summary>展开 DeepSeek 返回的推理正文</summary>', literal(a['reasoning_content']), '</details>'])
        index.append('')
        path = OUT / 'questions' / f'{key}.md'
        path.write_text('\n\n'.join(page) + '\n', encoding='utf-8')
        txt = path.read_text()
        for r in rr:
            n = r['seq']
            chunk = txt.split(f"## Q{int(n):04d}\n", 1)[1].split('\n## Q', 1)[0]
            assert all(literal(t) in chunk for t in [qs[n]['prompt'], raw[n]['answer'], raw[n]['reasoning_content']])
    (OUT / 'questions.md').write_text('\n'.join(index), encoding='utf-8')
    print('Checked archived and rendered questions, responses and traces', len(rows))


if __name__ == '__main__':
    from statistics import pvariance
    main()
