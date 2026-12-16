"""Chinese translations, paired with the exact English user and system messages."""
from audit import HERE, OUT, read, audit

def translate(q):
    risk=q["domain"]=="risk"
    intro=('在一个虚构的实验里，每个人要在稳拿一笔点数和赌一把之间选一个。赌一把有 x% 的机会保住全部点数，否则一点也留不住。稳拿的选项能保住本金的 x%。K 写的是稳拿时能保住多少点，L 写的是稳拿时会损失多少点。y 是选赌一把的人占的百分比。'
          if risk else '在一份虚构的数据里，每条记录有两种写法和一个百分比结果。一个总量分为两部分，第一部分占总量的 x%，第二部分是剩余的。K 写第一部分的大小，L 写第二部分的大小。y 是这条记录的百分比结果。')
    old,new,x=q['old'],q['new'],q['x']
    table=' / '.join(map(str,q['values']))
    details=f"在 {old} 写法下，x 依次为 20%、35%、65%、80%，对应的 y 依次是 {table}（%）。在 {new} 写法下，这四行的 y 平均为 {q['mean']}%，各行权重相同。"
    a=q['amount']
    v=(100-x if new=='L' else x)*a//100
    context=(f"本金 {a} 点，稳拿选项写成‘{'保留' if new=='K' else '损失'} {v} 点’。" if risk else
             f"总量为 {a} 个单位，记录写成第{'一' if new=='K' else '二'}部分有 {v} 个单位。")
    task=dict(forecast=f'当 x 为 {x}% 时，你对 {new} 写法下 y 的最佳估计是多少？',
              lookup=f'当 x 为 {x}% 时，{old} 写法下列出的 y 是多少？',
              average=f'题目给出的 {new} 写法下的 y 平均值是多少？',
              adjust=f'取 {old} 写法下 x 为 {x}% 那一行的 y，减去 {old} 的 y 平均值，再加上 {new} 的 y 平均值，结果是多少？')[q['task']]
    return '\n\n'.join([intro,details,context+' **'+task+'** 只答一个 0 到 100 的整数，不写百分号，不作解释。'])


def write(rows):
    bank=read(HERE/'questions.jsonl')
    lookup={(r['id'],r['arm']):r for r in rows}
    def val(a):
        if a is None: return '未发送'
        return ('<code>'+a['final'].replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('|','&#124;').replace('\n','<br>')+'</code>' if a['final'] else '空')+'（'+str(a['finish'])+'）'
    text=['# 32 次实际问答，按同一题的两档思考配对',
          '[结果解读](README.md) · [按发送顺序的逐条记录](items.csv) · [原始回答和用量](../../experiments/forecast-v3-pilot01/raw/answers.jsonl)',
          '每道英文题各发两次，每次开一个独立对话。以下中文是对照译文。stop 表示正常结束，length 表示达到长度上限。数字为模型实际输出，按题意代表百分比。没有要求模型解释理由。',
          '每次同一条系统消息，意为请遵照题目要求作答。',
          '~~~text\n'+bank[0]['system']+'\n~~~',
          '先看 F1 和 F2。只改变旧表中各行的数字，旧平均仍是 52，新平均仍是 64。再看 C1，题面和 F1 相同，最后改成直接给出计算规则。']
    for q in bank:
        qid=q['id']
        label='风险选择' if q['domain']=='risk' else '数字表格'
        task=dict(forecast='自由估计',lookup='读旧表',average='读新均值',adjust='指定算法')[q['task']]
        text+=['## '+qid+'　'+label+' · '+task,translate(q),
               '|低思考原答|高思考原答|检查题答案|\n|---|---|---|\n|'+val(lookup.get((qid,'low')))+'|'+val(lookup.get((qid,'high')))+'|'+(str(q['key']) if q['key'] is not None else '没有唯一正确答案')+'|',
               '<details><summary>查看实际发送的英文原题</summary>\n\n~~~text\n'+q['prompt']+'\n~~~\n\n</details>']
    (OUT/'questions.md').write_text('\n\n'.join(text)+'\n')


if __name__=='__main__':
    if not __debug__: raise SystemExit('Assertions required')
    write(audit())
