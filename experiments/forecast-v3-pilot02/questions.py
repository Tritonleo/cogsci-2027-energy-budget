"""Publish full English messages with Chinese reading copies and both completions."""
import re
from html import escape
from audit import HERE, OUT, read, audit

def zh(q):
    risk=q['domain']=='risk'
    opp=q['wording']=='opposite'
    if risk:
        txt=('在一项虚构的研究中，每个人可以稳拿一些点数，也可以赌一把。赌一把有 x% 的机会保住全部本金，否则一点也留不住。'
             '稳拿的方案可以保住本金的 x%。K 写的是稳拿时能保留多少点，'+
             ('L 写的是稳拿时损失多少点。' if opp else 'L 写的是稳拿时能留下多少点。')+'y 是选择赌一把的人占的百分比。')
        detail='本金是 120 点。稳拿的选项写成“'+('损失 78 点' if opp else '留下 42 点')+'”。'
    else:
        txt=('在一份虚构的数据里，每条记录有两种写法和一个百分比结果。总量分成两部分，第一部分占 x%，其余为第二部分。'
             'K 表示第一部分的大小，'+('L 表示第二部分的大小。' if opp else 'L 表示第一部分的数量。')+'y 是该记录的百分比结果。')
        detail='总量是 120 个单位。这条记录写成“'+('第二部分有 78 个单位' if opp else '第一部分有 42 个单位')+'”。'
    data=re.findall(r'x = (\d+)%, y = (\d+)%',q['prompt'])
    assert len(data)==4
    table='|K 的四行数据|'+''.join(z[0]+'%|' for z in data)+'\n|---|---:|---:|---:|---:|\n|对应的 y|'+''.join(z[1]+'%|' for z in data)
    question=('在 L 写法下，以上四个 x 值对应的 y 平均为 58%，每行权重相同。'+detail+
               '**当 x 为 35% 时，你对 L 写法下 y 的最佳估计是多少？** 只给一个 0 到 100 的整数，不写百分号或解释。')
    return '\n\n'.join((txt,table,question))

def write(rows):
    bank=read(HERE/'questions.jsonl')
    answers={(r['id'],r['arm']):r for r in rows}
    def result(q,arm):
        r=answers.get((q['id'],arm))
        if not r:return '未发送'
        raw=escape(r['final']).replace('|','&#124;').replace('\n','<br>')
        return f"<code>{raw}</code>　{r['finish']}　序号 {r['seq']}"
    content=['# 复测 02　按题目配对的全部回答',
       '[返回报告](README.md) · [32 条逐次 CSV](items.csv) · [请求顺序](../../experiments/forecast-v3-pilot02/schedule.jsonl) · [模型返回记录](../../experiments/forecast-v3-pilot02/raw/answers.jsonl)',
       '这里每道英文题分别在低、高思考各问一次，每次开独立对话。中文是便于阅读的翻译，紧跟的两个数字是接口返回的原文，代表百分比。stop 表示正常结束，length 表示达到上限。点开折叠项可以逐字核对。序号是发送登记顺序。',
       '每次系统消息均为下方原文，意思是请遵照题目要求作答。','~~~text\n'+bank[0]['system']+'\n~~~']
    for n,q in enumerate(bank,1):
        scene='风险选择' if q['domain']=='risk' else '数字表格'
        word='反过来描述' if q['wording']=='opposite' else '换同义词'
        desc=('甲表' if q['table']=='A' else '乙表')+('原序' if q['order']=='original' else '换序')
        content.append('## '+str(n).zfill(2)+'　'+scene+' · '+word+' · '+desc)
        content.append(zh(q))
        content.append('|低思考原答|高思考原答|\n|---|---|\n|'+result(q,'low')+'|'+result(q,'high')+'|')
        content.append('<details><summary>实际发送的英文题目 · '+q['id']+'</summary>\n\n~~~text\n'+q['prompt']+'\n~~~\n\n</details>')
    (OUT/'questions.md').write_text('\n\n'.join(content)+'\n')

if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    write(audit())
