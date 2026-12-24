"""Draw the two prespecified Q1 comparisons from the offline score tables."""
import csv, json, sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt, font_manager as fm
import numpy as np
root=Path(sys.argv[1])
font=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
if len(sys.argv)>2:
    font=Path(sys.argv[2])
fm.fontManager.addfont(font)
plt.rcParams.update({'font.family': fm.FontProperties(fname=font).get_name(),
                     'axes.unicode_minus':False, 'font.size':11})
ink='#173646'
blue='#1463A0'
green='#007567'
muted='#45616D'
forms=['00','01','10','11']
labels=['样品 · 第一套','样品 · 第二套','入库 · 第一套','入库 · 第二套']
fig,ax=plt.subplots(figsize=(10.6,6.25))
fig.subplots_adjust(left=.185,right=.81,top=.74,bottom=.23)
fig.patch.set_facecolor('white')
rows=list(csv.DictReader((root/'replay/items.csv').open(encoding='utf-8-sig')))
sc=json.loads((root/'replay/scores.json').read_text())['intervals']
fig.text(.04,.94,'研究 05     /     Q1 预实验      ·      Qwen3.7 Flash      /      Alibaba',color=green,fontsize=11)
fig.text(.04,.864,'四种题面下，代选都更常选平均收获较高的方案',weight='bold',fontsize=19,color=ink)
fig.text(.04,.805,'只看历史波动方向与高均值相冲突的题。横轴为选择高均值的比例。',color=muted)
fig.text(.825,.756,'代选减预测',color=ink,weight='bold')
for j,(f,label) in enumerate(zip(forms,labels)):
    y=3-j
    ax.text(-.035,y,label,ha='right',va='center',color=ink)
    rates=[]
    for role,colour,sign in [('P',blue,-1),('D',green,1)]:
        subset=[r for r in rows if r['conflict']=='1' and r['form']==f
                and r['role']==role and r['valid']=='1']
        a,b=sum(r['high_mean']=='1' for r in subset),len(subset)
        val=a/b
        rates.append(val)
        ax.scatter(val,y,s=132,color=colour,zorder=4,edgecolors='white',lw=1.2)
        ax.text(val-.027,y,f'{a}/{b}',color=colour,ha='right',va='center',weight='bold',
                bbox={'facecolor':'white','edgecolor':'none','pad':1.5})
    ax.plot(rates,[y]*2,color='#ABC5CC',linewidth=3,zorder=1)
    met=sc[f]['D_minus_P_conflict']
    lo,hi=met['sensitivity_interval']
    gap=' 至 '.join(dict.fromkeys(f'{a*100:.1f}' for a in met['mean_bounds']))
    ax.text(1.035,y+.105, gap+' 点',color=ink,weight='bold',va='center',fontsize=11)
    ax.text(1.035,y-.17, f'[{lo*100:.1f}, {hi*100:.1f}]',color=muted,fontsize=9.5,va='center')
ax.set(xlim=(0,1.015),ylim=(-.45,3.45),yticks=[])
ax.set_xticks(np.linspace(0,1,6),['0%','20%','40%','60%','80%','100%'])
ax.tick_params(axis='x',length=0,colors=muted)
ax.grid(axis='x',color='#DFE8EA',lw=.9)
for s in ax.spines.values(): s.set_visible(False)
fig.text(.19,.124,'●   预测本人',color=blue,weight='bold',fontsize=12)
fig.text(.39,.124,'●   替人决定',color=green,weight='bold',fontsize=12)
fig.text(.04,.058,'点旁为有效回答数之比。右列按 16 组等权计百分点，范围含缺失的两种取值，方括号为 97.5% 保守区间。',color=muted,fontsize=10)
fig.savefig(root/'roles.png',dpi=150)
