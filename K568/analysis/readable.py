from score import *
def render(folder,path):
    rs=rows(folder/'questions_answers.csv');q=defaultdict(list)
    for z in rs:q[z['id']].append(z)
    check(len(q)==304)
    s=['# 568 个位置的完整中文题面及终答','题面按组汇集。编号指派发计划中的全局顺序。原样复问共用同一个题面。计划但未发的位置也列出。系统指令统一为“请按题目要求作答。”','[研究报告](REPORT.md) · [全部 568 行原顺序表格](results/questions_answers.csv) · [预注册](protocol/LOCK.md)','## 组别索引']
    for letter,n in [('G',24),('K',16)]:s.append(' ｜ '.join(f'[{letter}{i:02}](#{letter.lower()}{i:02})'for i in range(1,n+1)))
    last=''
    for name,v in sorted(q.items()):
        z=v[0]
        if z['group']!=last:
            last=z['group'];s.append('## '+last)
        s.append('### '+name)
        s.append(z['prompt'].replace('\n','  \n'))
        assert len(set(x['prompt']for x in v))==1
        line=[]
        for x in sorted(v,key=lambda a:a['rep']):
            if x['state']=='valid':
                tail=('核查正确'if x['fact_correct']=='1'else '核查错误')if x['kind']=='fact'else x['response']
                a='“'+x['answer'].strip()+'” （'+tail+'，正常结束）'
            elif x['state']=='unsettled':a='HTTP 503，未决' if x['index']=='330'else '流中断，未获终答及用量'
            else:a='未派发'
            line.append('第 '+x['index']+' 号　'+a)
        s.append('**实答及状态**　'+' ｜ '.join(line))
    path.write_text('\n\n'.join(s)+'\n')
if __name__=='__main__':render(HOME/'results',HOME/'questions.md')
