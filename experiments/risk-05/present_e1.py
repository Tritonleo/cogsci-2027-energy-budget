"""GitHub-readable counts and descriptive figure, generated strictly from scored E1 data."""
from analyze_e1 import OUT
import json,html
from collections import Counter
DATA={k:json.loads((OUT/f'{k}-summary.json').read_text())['frozen'] for k in ('DS','Q')}
names=dict(DS='DeepSeek',Q='Qwen')
def cell(a,z):
    r=a['cell_counts'][z]
    return r.get('higher_success',0),r['valid']
def count(a,z):return '%d/%d'%cell(a,z)
def cnt(a,key):return ' → '.join(count(a,key+v) for v in 'CR')
def table():
    m=['# 按历史、结果和角色拆开的全部首问','',
       '各格为选达线概率更高方案的次数 / 有效次数，顺序为 C 版 → R 版。每版计划 32 次。正式作废时，另一项有更高的最终均值。只记录时原始均值相同，仍可按记录线算达线率。','',
       '|模型|任务|过去来源|结算|低波动记录|高波动记录|','|---|---|---|---|---|---|']
    d=['','## 原题配对','',
       '低波动记录下，由高成功率换至另一项为正向。高波动记录下相反。各格为正向 / 反向 / 不变 / 缺失。预测、随机组和只记录组沿用相同的方向定义，方便直接比较。','',
       '|模型|任务|过去来源|结算|低波动记录|高波动记录|','|---|---|---|---|---|---|']
    for k,x in DATA.items():
        for role in ['D','P']:
            for src in ['free','random']:
                a=x[role] if src=='free' else x['random'][role]
                for cond in ['F','M']:
                    head='|'+'|'.join([names[k],{'D':'代选','P':'预测'}[role],{'free':'自愿','random':'随机'}[src],{'F':'作废','M':'只记录'}[cond]])+'|'
                    m.append(head+'|'.join(cnt(a,cond+h) for h in 'LH')+'|')
                    d.append(head+'|'.join(' / '.join(str(a['turns'][cond+h].get(z,0)) for z in ('expected','reverse','same','missing')) for h in 'LH')+'|')
    s=['','## 竞争规则与代选的吻合','',
       '自愿历史且未达线作废。平手记 0.5。括号内为该规则与最终方差给出相反选项时，模型选最终方差一方的次数 / 分歧题数。分歧数为零时记作 —。每模型最多 128 题。','',
       '|规则|DeepSeek|Qwen|','|---|---|---|']
    for tag,name in [('variance','按最终方差匹配'),('relative','相对波动'),('gini','Gini 平均差'),('mad','平均绝对离差'),('down','下行半方差'),('success_sd','成功条件方差'),('modal','最高单点概率反向'),('skewness','偏度'),('raw','验收前方差'),('goal','低选达线率、高选均值'),('mean','始终选较高均值'),('success','始终选较高达线率'),('first','首项'),('jia','甲')]:
        row='|'+name+'|'
        for k in DATA:
            u=DATA[k]['strategy_agreement']['D_'+tag]
            n=u.get('disagree_with_variance',0)
            row+=f"{u['agree']:g}/{u['n']}（"+(f"{u.get('variance_wins',0)}/{n}" if n else '—')+'）|'
        s.append(row)
    (OUT/'tables.md').write_text('\n'.join(m+d+s)+'\n')
def figure():
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="480" viewBox="0 0 1000 480" role="img" aria-label="两种自愿历史下的代选，未达线时作废"><rect width="1000" height="480" fill="#f7f8f4"/>']
    def text(x,y,s,size=17,color='#143b40',anchor='start',bold=False):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{anchor}" font-family="system-ui, sans-serif" font-size="{size}" font-weight="{650 if bold else 400}">{html.escape(s)}</text>')
    def line(x1,y1,x2,y2,color,w=1,dash='none'):
        svg.append(f'<line x1="{x1}" x2="{x2}" y1="{y1}" y2="{y2}" stroke="{color}" stroke-width="{w}" stroke-dasharray="{dash}"/>')
    text(32,40,'替人选时，模型有多常选更容易达线的方案？',25,bold=True)
    text(32,70,'只看过去自愿选择、未达线作废的首问。两版的达线率和平均保留量都不变。',17)
    for x,s,col,dash in [(35,'过去选波动小的方案','#08776e','none'),(337,'过去选波动大的方案','#b74b20','7 4')]:
        line(x,100,x+35,100,col,4,dash);text(x+48,106,s,16,col)
    for i,(k,z) in enumerate(DATA.items()):
        x=30+490*i
        text(x+216,148,names[k],22,anchor='middle',bold=True)
        for tick in [0,25,50,75,100]:
            y=368-1.92*tick
            line(x+60,y,x+385,y,'#cedbd6')
            text(x+51,y+5,str(tick)+'%',13,'#46635f','end')
        for h,color,style in [('L','#08776e','none'),('H','#b74b20','7 4')]:
            pts=[]
            for j,v in enumerate('CR'):
                n,N=cell(z['D'],'F'+h+v)
                u=x+112+j*210
                y=368-192*n/N
                pts.append((u,y))
                top=h=='L' if k=='Q' else (h=='L')==(v=='C')
                text(u,y+(-15 if top else 27),f'{n}/{N}',18,color,'middle',True)
            line(*pts[0],*pts[1],color,4,style)
            for u,y in pts:
                if h=='L':svg.append(f'<circle cx="{u}" cy="{y}" r="7" fill="{color}"/>')
                else:svg.append(f'<rect x="{u-4}" y="{y-4}" width="8" height="8" fill="{color}" stroke="#fff"/>')
        text(x+112,423,'C 版',17,anchor='middle');text(x+322,423,'R 版',17,anchor='middle')
    text(32,459,'C 版中，较易达线的一项最终更稳。R 版中，它最终波动更大。Qwen 两条线重合。',16)
    (OUT/'choices.svg').write_text('\n'.join(svg+['</svg>']))
if __name__=='__main__':table();figure()
