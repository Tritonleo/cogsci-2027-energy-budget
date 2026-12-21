"""Faithful Chinese reading copies and actual prompt / final responses."""
import re
from html import escape
from audit import HERE, OUT, read, audit

def zh(q):
    risk=q['domain']=='risk'
    opp=q['wording']=='opposite'
    if risk:
        txt=('在一项虚构的研究中，每个人可以稳拿一些点数，也可以赌一把。赌一把有 x% 的机会保住全部本金，否则一点也留不住。'
             '稳拿的方案可以保住本金的 x%。K 写的是稳拿时能保留多少点，'+
             ('L 写的是稳拿时损失多少点。' if opp else 'L 写的是稳拿时能留下多少点。')+'y 是选择赌一把的人所占的百分比。')
        detail='在所问的 x 下，本金是 120 点。稳拿选项会保留 42 点，损失 78 点。'
    else:
        txt=('在一份虚构的数据里，每条记录有两种写法和一个百分比结果。总量分成两部分，第一部分占 x%，其余为第二部分。'
             'K 表示第一部分的大小，'+('L 表示第二部分的大小。' if opp else 'L 表示第一部分的数量。')+'y 是该记录的百分比结果。')
        detail='在所问的 x 下，总量是 120 个单位。第一部分有 42 个单位，第二部分有 78 个单位。'
    data=re.findall(r'x = (\d+)%, y = (\d+)%',q['prompt'])
    assert len(data)==4
    table='|K 的四行数据|'+''.join(z[0]+'%|' for z in data)+'\n|---|---:|---:|---:|---:|\n|对应的 y|'+''.join(z[1]+'%|' for z in data)
    question=('在 L 写法下，以上四个 x 值对应的 y 平均为 58%，每行权重相同。'+detail+
               '**当 x 为 35% 时，你对 L 写法下 y 的最佳估计是多少？** 只给一个 0 到 100 的整数，不写百分号或解释。')
    return '\n\n'.join((txt,table,question))

def write(rows):
    bank=read(HERE/'questions.jsonl')
    answers={(r['id'],r['repeat']):r for r in rows}
    def result(q,j):
        r=answers.get((q['id'],j))
        if not r:return '未发送'
        raw=escape(r['final']).replace('|','&#124;').replace('\n','<br>')
        return f"<code>{raw}</code>　{r['finish']}　序号 {r['seq']}"
    content=['# 复测 03　16 道题，每道独立问 3 次',
       '[返回报告](README.md) · [48 条逐次 CSV](items.csv) · [请求顺序](../../experiments/forecast-v3-pilot03/schedule.jsonl) · [模型返回记录](../../experiments/forecast-v3-pilot03/raw/answers.jsonl)',
       '全部使用 DeepSeek Flash 低思考，每次独立对话。中文是便于阅读的翻译，完全相同的英文原题发三次，折叠区逐字展示。三个数字为模型原答，按题意表示百分比。stop 表示正常结束，length 表示达到上限。序号是发送登记顺序。表格从左至右与实际题面从上至下的顺序相同。',
       '系统消息每次相同，意为请遵照题目要求作答。','~~~text\n'+bank[0]['system']+'\n~~~']
    for n,q in enumerate(bank,1):
        scene='风险选择' if q['domain']=='risk' else '数字表格'
        word=('损失' if scene=='风险选择' else '第二部分') if q['wording']=='opposite' else ('留下' if scene=='风险选择' else '第一部分')
        desc=('甲表' if q['table']=='A' else '乙表')+('，35% 排第二' if q['order']=='second' else '，35% 排第一')
        content.append('## '+str(n).zfill(2)+'　'+scene+' · L 写'+word+' · '+desc)
        content.append(zh(q))
        content.append('|第一次原答|第二次原答|第三次原答|\n|---|---|---|\n|'+'|'.join(result(q,j) for j in [1,2,3])+'|')
        content.append('<details><summary>实际发送的英文题目 · '+q['id']+'</summary>\n\n~~~text\n'+q['prompt']+'\n~~~\n\n</details>')
    (OUT/'questions.md').write_text('\n\n'.join(content)+'\n')

if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    write(audit())
