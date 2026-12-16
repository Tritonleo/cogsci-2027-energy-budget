"""Plot measured human rates and counterfactual predictions, explicitly separated."""
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from models import OUT,P


def read(file,key):
    with (OUT/file).open() as handle:
        return {r[key]:r for r in csv.DictReader(handle)}


plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'axes.unicode_minus':False,
                     'text.color':'#19334a','axes.labelcolor':'#19334a','xtick.color':'#455a70',
                     'ytick.color':'#455a70','axes.edgecolor':'#dde5ed'})
fig,(left,right)=plt.subplots(1,2,figsize=(12,5.6))
fig.subplots_adjust(left=.068,right=.965,top=.76,bottom=.22,wspace=.29)
navy,teal,red='#143555','#008574','#bc5420'
table=read('fitted.csv','rule')
obs=read('contrasts.csv','measure')
def curve(k):
    return [float(table[k]['p'+str(int(p))]) for p in P]
for ax in (left,right):
    ax.spines[['right','top','left']].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#e7eef3')
    ax.tick_params(length=0,pad=8)
left.plot(P,curve('M2'),lw=2,ls=':',color='#73879b',label='直线')
left.plot(P,curve('cap60_F'),lw=2.6,color=red,label='60% 后封顶')
bounds=[[abs(float(obs[f'p{int(p)}'][k])-v) for p,v in zip(P,curve('observed'))] for k in ('lower','upper')]
left.errorbar(P,curve('observed'),yerr=bounds,fmt='o',capsize=4,color=navy,elinewidth=1.5,
              markeredgecolor='white',markersize=9,label='人类观测')
left.set(xticks=P,xlim=(26,74),ylim=(28,85),yticks=range(30,81,10))
left.set_xlabel('赌局不损失的概率（%）',labelpad=7)
left.legend(loc='upper left',fontsize=10,frameon=False)
key=read('B_key.csv','id')['B-0-risk-0-+1-+1-40']
v=[float(key['source']),float(key['mean'])-.6*10,float(key['mean']),float(key['additive'])]
names=['照搬旧值','线性趋势\n加新均值','只用新均值','保留差异\n加新均值']
bars=right.bar(names,v,color=['#7b91a5',red,'#426986',teal],width=.63)
right.bar_label(bars,fmt='%.0f%%',padding=4,fontsize=12,fontweight='bold')
right.set(ylim=(0,80),yticks=[0,20,40,60,80])
for ax,title,sub in [(left,'人类数据  |  两条曲线很接近','实际冒险率（%）  ·  27 人，5,098 次有效选择'),
                      (right,'新题示例  |  同一题有四种预言','预测冒险率（%）  ·  虚构材料，尚未发送给模型')]:
    ax.text(0,1.19,title,transform=ax.transAxes,size=15,weight='bold')
    ax.text(0,1.07,sub,transform=ax.transAxes,size=10.5,color='#506479')
fig.text(.068,.046,'误差线为按人重抽的 95% 区间。拟合线使用全样本。',size=10,color='#506479')
fig.text(.575,.046,'原题为 57%，总体均值从 55% 变为 65%。',size=10,color='#506479')
fig.savefig(OUT/'comparison.png',dpi=125)
