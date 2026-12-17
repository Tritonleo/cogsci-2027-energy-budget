"""Visual ledger. Background highlights are numerical matches, not correctness."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE=Path(__file__).resolve().parent
DIR=HERE.parents[1]/'reports'/HERE.name
plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(11.8,8.3),facecolor='#f4f7fa')
ax=fig.add_axes([0,0,1,1])
ax.set_xlim(0,11.8)
ax.set_ylim(0,8.3)
ax.axis('off')
ink='#182f49'
grey='#526980'
def label(x,y,s,c=ink,size=12,bold=False,anchor='left'):
    ax.text(x,y,s,fontsize=size,va='center',ha=anchor,weight='bold' if bold else 'normal',color=c)
def rect(x,y,w,h,fc):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.01,rounding_size=0.074',fc=fc,ec='none'))
def data(name):
    with (DIR/name).open(encoding='utf-8-sig') as stream:return list(csv.DictReader(stream))
rep={r['id']:r for r in data('repeats.csv')}
legend=[('#006951','#d9efe8','吻合指定行'),('#235899','#e1ecfc','吻合互补行'),('#995000','#feedd4','吻合固定第二行'),(grey,'#edf1f6','其他回答')]
label(.4,7.88,'同一道题问三次，再把 35% 那一行挪到最前面',size=20,bold=True)
label(.42,7.41,'两种顺序只交换前两行。每个格子是模型的一次原答，按题意表示百分比。',grey,12)
rect(.34,1.28,11.12,5.73,'white')
for x,t in [(.96,'场景'),(2.17,'新写法'),(3.45,'表格'),(5.68,'35% 放第二行'),(9.43,'35% 放第一行')]:
    label(x,6.62,t,ink,13,True,'center')
for x,t in [(5.68,'20 → 35 → 80 → 65'),(9.43,'35 → 20 → 80 → 65')]:
    label(x,6.22,t,grey,11,False,'center')
for i,(scene,word,desc) in enumerate([('risk','opposite','损失'),('risk','same','留下'),
                                      ('number','opposite','第二部分'),('number','same','第一部分')]):
    for j,t in enumerate('AB'):
        y=5.72-1.1*i-.50*j
        if i>0 and not j:ax.plot([.52,11.26],[y+.30,y+.30],lw=.6,color='#dde5eb')
        for x,s in [(.96,{'risk':'风险','number':'数表'}[scene]),(2.17,desc),(3.45,'甲' if t=='A' else '乙')]:
            label(x,y,s,ink,12,False,'center')
        for x,order in [(5.68,'second'),(9.43,'first')]:
            cells=rep['-'.join([t,order,word,scene])]
            for dx,k in zip((-1.04,0,1.04),('first','second','third')):
                v=cells[k] or '—'
                color=0 if v=='54' else 1 if v==('68' if t=='A' else '76') else 2 if order=='first' and v==('36' if t=='A' else '34') else 3
                fg,bg,_=legend[color]
                rect(x+dx-.46,y-.186,.92,.372,bg)
                label(x+dx,y,v,fg,14,True,'center')
for x,(c,b,t) in zip((.43,3.15,5.88,9.1),legend):
    rect(x,.77,.26,.2,b)
    label(x+.36,.87,t,c,11.2,True)
label(.43,.36,'颜色只表示与某个计算结果相同。左侧的 54 也符合固定取第二行，右侧的 68 或 76 也符合取末行。',grey,10.9)
fig.savefig(DIR/'answers.png',dpi=135)
