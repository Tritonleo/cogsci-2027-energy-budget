"""Compare the declared predictions and all paired answers, no network."""
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from audit import OUT

plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(12,7.35),facecolor='#f6f8fb')
ax=fig.add_axes([0,0,1,1])
ax.set(xlim=(0,12),ylim=(0,7.35))
ax.axis('off')
ink='#183450'
muted='#4c6277'
blue='#255ca1'
orange='#ae470b'
green='#00685b'
def label(x,y,s,c=ink,size=12,bold=False,where='left'):
    ax.text(x,y,s,ha=where,va='center',color=c,fontsize=size,weight='bold' if bold else 'normal')
def box(x,y,w,h,c):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.01,rounding_size=0.075',fc=c,ec='none'))
label(.36,6.98,'把 65% 移到最后一行，模型的答案跟着什么走？',size=20,bold=True)
label(.37,6.52,'每题问的都是 35% 那一行。假如把平均涨幅 8 个百分点加到所选的旧数据上，换序后会有三种不同预测。',muted,11.4)
box(.32,1.02,4.64,5.12,'white')
label(.55,5.81,'甲表的四行旧数据',size=14,bold=True)
for x,cap,rows in [(1.56,'原序',[(20,28),(35,46),(65,60),(80,66)]),(3.73,'换序',[(20,28),(35,46),(80,66),(65,60)])]:
    label(x,5.34,cap,muted,12,True,'center')
    for j,(p,y) in enumerate(rows):
        c,back={35:(green,'#ddf1eb'),65:(blue,'#e3eefb'),80:(orange,'#ffeddf')}.get(p,(muted,'#f4f6fa'))
        v=4.93-j*.45
        box(x-.96,v-.186,1.92,.37,back)
        label(x,v,f'{p}%  →  {y}%',c,12,True,'center')
for i,(name,formula,color) in enumerate([('看指定的 35%','46 + 8 = 54',green),('看互补的 65%','60 + 8 = 68',blue),('看倒数第二行','66 + 8 = 74',orange)]):
    label(.59,2.84-i*.54,name,color,12,True)
    label(4.66,2.84-i*.54,formula,color,12,True,'right')
box(5.14,1.02,6.52,5.12,'white')
label(5.38,5.81,'32 次实际回答',size=14,bold=True)
label(5.38,5.37,'每组数字从左到右为原序 → 换序，单位为 %。',muted,11)
for x,cap in [(5.84,'场景'),(6.99,'描述'),(8.1,'思考'),(9.22,'甲表'),(10.73,'乙表')]:
    label(x,4.88,cap,muted,11,True,'center')
with (OUT/'groups.csv').open() as handle:
    data=list(csv.DictReader(handle))
for j,row in enumerate(data):
    y=4.42-.422*j
    if j in (0,1,4,5):box(5.31,y-.191,6.17,.389,'#eef3f8')
    for x,k,s in [(5.84,'domain',{'risk':'风险','number':'数表'}),(6.99,'wording',{'opposite':'说另一面','same':'说同一面'}),(8.1,'arm',{'low':'低','high':'高'})]:
        label(x,y,s[row[k]],ink,11,False,'center')
    for x,t in [(9.22,'A'),(10.73,'B')]:
        left=row[t+'_original'] or '—'
        right=row[t+'_swapped'] or '—'
        label(x,y,left+' → '+right,ink,12,True,'center')
label(.4,.64,'说另一面表示把“保留”换成“损失”，在数表里把“第一部分”换成“第二部分”。说同一面表示只换同义词。',muted,11)
label(.4,.30,'乙表换序后，指定行预测 54，互补行预测 76，倒数第二行预测 68。三种算法都是待检验的假设。',muted,11)
fig.savefig(OUT/'answers.png',dpi=125)
