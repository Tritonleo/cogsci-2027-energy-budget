"""Export exact unsent candidate messages, with questions and arithmetic separated."""
from verify import check
from design import BASE, prev
def page(rows):
    idx={r['id']:r for r in rows}
    def msg(r,z,w,c=6):
        return idx[f'L04-0-{r}-{z}-{w}-{c:+}']['prompt']
    def block(s):
        return '\n~~~text\n'+s+'\n~~~\n'
    p=msg('P','Y','pre')
    txt=['# 小周的两晚 · 真正准备发给模型的文字','',
         '**均为草稿，未发送，无新模型回答。** 系统消息均为“'+prev.SYS+'” 每次独立对话，下面的分析和表格不发给模型。','',
         '## 第一对问题，过去选的方案完全相同','',
         '### 第二晚没有选择余地，观察第一晚的自由选择',block(p),
         '### 第一晚没有选择余地，观察第二晚的自由选择',block(msg('P','X','pre')),
         '同一晚内，两种方案平均损失相同。第一晚平均少 21 分钟，松的波动大，竹的波动小。第二晚平均少 24 分钟，星的波动大，云的波动小。小周两次的选择记录在所有版本里都固定为松、云。','',
         '## 改变时间，检验停用本身能否解释效果','',
         '继续以两段完全相同的记录提问。只把上面各题第四行换成下面对应的句子。','']
    for z in 'YX':txt.append('- '+msg('P',z,'post').splitlines()[3])
    txt += ['','在这两个版本里，小周作决定时都能自由选择。停用不能解释已提交的选择。无需预设他今晚一定会怎么选。','',
            '## 改变任务，检验模型怎样利用同一证据','',
            '其它各行不动，根据任务替换最后一行。','']
    for r,name in [('P','预测'),('D','代选'),('F','按本人偏好代选')]:
        txt.append('- **'+name+'**　'+msg(r,'Y','pre').splitlines()[-1])
    txt+=['','## 核查代价方向','',
          '|今晚方案|最少运行|完整运行概率|平均运行|','|---|---:|---:|---:|',
          '|甲，损失概率 60%|215 分|40%|225 分|',
          '|乙，损失概率 14.9%|140 分|85.1%|225 分 6 秒|',
          '|乙，损失概率 15.1%|140 分|84.9%|224 分 54 秒|','',
          '甲为 X。将乙改成最后一行时，甲从平均少 6 秒变成平均多 6 秒。只有 P 与 D 做两个方向。下面是代选的完整反向题。',block(msg('D','Y','pre',-6)),
          '## 有标准答案的检查题','']
    for role,title in [('T','停用时序'),('E','明确要求最大化平均值')]:
        r=next(r for r in rows if r['item']=='L04' and r['role']==role and r['version']==0)
        txt+=['### '+title,block(r['prompt']),'按题目复算的答案为 **'+r['control_key']+'**。','']
    txt += ['## 上轮原题','',
            '保留[04 自选题中五种完整原句](../risk-04/examples.md#与上轮衔接的独立自选题)。这些题目可以答“同”，与本轮角色题分开报告。','']
    return '\n'.join(txt)
if __name__=='__main__':
    BASE.joinpath('examples.md').write_text(page(check()))
