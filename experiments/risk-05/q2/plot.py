"""Observed proportions and registered group-level history contrasts."""
from pathlib import Path
import json,sys
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt, font_manager as fm
from matplotlib.lines import Line2D
import numpy as np
root=Path(sys.argv[1])
font=Path(sys.argv[2] if len(sys.argv)>2 else '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
fm.fontManager.addfont(font)
plt.rcParams.update({'font.family': fm.FontProperties(fname=font).get_name(),
                     'axes.unicode_minus':False,'font.size':11})
d=json.loads((root/'replay/description.json').read_text())
stats=json.loads((root/'replay/scores.json').read_text())['results']
ink='#143245'
muted='#4a6471'
lo='#1a628d'
hi='#b34d23'
teal='#007669'
fig,(a,b)=plt.subplots(1,2,figsize=(12.2,5.9),gridspec_kw={'width_ratios':[1,1.04]})
fig.subplots_adjust(left=.152,right=.95,bottom=.22,top=.73,wspace=.26)
fig.text(.038,.919,'过去采用的方案变了，Qwen 对今天的选择会怎么变？',fontsize=19,weight='bold',color=ink)
fig.text(.04,.856,'研究 05   /   Q2 预实验     ·     16 组数字     ·     每种来源、每个角色 64 对首问     ·     单位为百分比或百分点',color=muted,fontsize=11)
for ax in a,b:
    ax.spines[:].set_visible(False)
    ax.set_ylim(-.6,6.6)
    ax.tick_params(colors=muted,length=0,pad=7)
    ax.grid(axis='x',color='#e5ebec',lw=.8)
    ax.axhspan(-.6,2.52,facecolor='#f2f6f7',zorder=-5)
    ax.set_axisbelow(True)
a.set_xlim(-1,101)
a.set_xticks(range(0,101,20),[f'{i}%' for i in range(0,101,20)])
a.set_yticks([6,5,4,2,1,0],['预测  ·  自愿','抽签','设备受限','代选  ·  自愿','抽签','设备受限'])
a.set_title('选较高波动方案的比例',loc='left',pad=13,color=ink,fontsize=13,weight='bold')
b.set_title('高波动记录减低波动记录的差值',loc='left',pad=13,color=ink,fontsize=13,weight='bold')
b.set_yticks([])
b.axvline(0,color='#94a9af',lw=1.1)
lows,highs=[-20],[60]
for i,r in enumerate('PD'):
    origin=6-4*i
    base=d[r]['none']['all']
    ref=100*base['high_var']/base['valid']
    a.vlines(ref,origin-2.35,origin+.35,color=muted,lw=1,ls='--')
    for j,s in enumerate(['self','random','forced']):
        y=origin-j
        f=d[r][s]
        v=[100*f[h]['high_var']/f[h]['valid'] for h in 'LH']
        a.plot(v,[y+.07,y-.07],color='#98abb8',lw=2,zorder=1)
        a.scatter(*[v,[y+.07,y-.07]],c=[lo,hi],s=76,edgecolor='white',linewidth=.8,zorder=3)
        x=stats[r+'_'+s]
        l,u=[z*100 for z in x['sensitivity_interval']]
        t0,t1=[z*100 for z in x['mean_bounds']]
        lows.append(l-2)
        highs.append(u+28)
        b.hlines(y,l,u,color=teal,lw=1.8)
        b.vlines([l,u],y-.08,y+.08,color=teal,lw=1.8)
        b.plot([t0,t1],[y,y],color=teal,lw=6,solid_capstyle='round')
        b.scatter([(t0+t1)/2],[y],color=teal,s=46,zorder=4)
        label=f'{t0:+.1f}' if abs(t1-t0)<.001 else f'{t0:+.1f} 至 {t1:+.1f}'
        b.text(u+2,y,label,va='center',color=ink,fontsize=10)
b.set_xlim(min(lows),max(highs))
a.legend(handles=[Line2D([],[],lw=0,marker='o',color=c,label=n) for n,c in [('过去较稳',lo),('过去较波动',hi)]]+
    [Line2D([],[],lw=1,ls='--',color=muted,label='无历史')],frameon=False,loc='upper left',ncols=3,
    bbox_to_anchor=(-.03,-.135),fontsize=10,handlelength=1.4,columnspacing=1.4)
fig.text(.55,.118,'横线为组级 97.5% 保守区间，数字含缺失上下界。',fontsize=10,color=muted)
fig.text(.04,.04,'左图仅计有效回答。右图以数字组等权，按每个缺失位置的所有可能答案计算。理解题与复问均不参与。',fontsize=10,color=muted)
assert not (root/'history.png').exists()
fig.savefig(root/'history.png',dpi=155,facecolor='white')
