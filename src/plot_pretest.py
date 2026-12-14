"""Regenerate the two static study figures from scored CSV tables."""
import csv
import os
from design import ROOT
os.environ.setdefault('MPLCONFIGDIR',str(ROOT.parent/'work/mplconfig'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

INK='#162F43'
GRAY='#4B6173'
TEAL='#007969'
ORANGE='#B84A25'
BLUE='#2A66A0'
MUTED='#91A2AC'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':INK,
                     'axes.labelcolor':GRAY,'xtick.color':GRAY,'ytick.color':GRAY,
                     'axes.spines.top':False,'axes.spines.right':False,
                     'axes.spines.left':False,'axes.spines.bottom':False,
                     'xtick.major.size':0,'ytick.major.size':0})

def read(p):
    with p.open(encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))

def setup(title,subtitle):
    fig,axs=plt.subplots(1,2,figsize=(12,5.1),dpi=170)
    fig.subplots_adjust(left=.079,right=.961,top=.71,bottom=.23,wspace=.30)
    fig.text(.041,.901,title,fontsize=18,weight='bold')
    fig.text(.041,.834,subtitle,fontsize=11,color=GRAY)
    for ax in axs:
        ax.set_axisbelow(True)
        ax.grid(axis='y',color='#DFE6EB',lw=.8)
        ax.tick_params(pad=6)
    return fig,axs

def save(fig,path,foot):
    fig.text(.041,.045,foot,fontsize=9.6,color=GRAY)
    fig.savefig(path,facecolor='white',metadata={'Software':'Matplotlib'})
    plt.close(fig)

def power():
    out=ROOT/'reports/power-v1.3'
    data=read(out/'balanced.csv')
    fig,(a,b)=setup('Detecting a change in variable choices',
            'Planning simulations   /   Balanced baseline   /   10,000 datasets per point   /   Fixed prompts, no missing data')
    a.set_title('A    Detection probability by effect size',loc='left',pad=14,fontsize=11,weight='bold')
    b.set_title('B    Repeated-sampling coverage at 36 calls per cell',loc='left',pad=14,fontsize=11,weight='bold')
    for ax,level in [(a,.8),(b,.95)]:
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
        ax.set_xticks([0,.1,.15,.20,.25,.30])
        ax.set_xlabel('True increase in choice probability',labelpad=7)
        ax.axhline(level,c=MUTED,ls='--',lw=1.4)
    a.set_ylim(-.02,1.05)
    b.set_ylim(.54,1.03)
    b.set_yticks([.6,.7,.8,.9,1.])
    for n,color,marker in [(72,MUTED,'D'),(60,BLUE,'^'),(48,ORANGE,'s'),(36,TEAL,'o')]:
        sub=[r for r in data if r['method']=='cell' and int(r['n'])==n]
        a.plot([float(r['delta']) for r in sub],[float(r['detection']) for r in sub],
               color=color,lw=2.3,marker=marker,ms=5,label=f'{n} calls')
    a.legend(loc='lower right',frameon=False,ncol=2,fontsize=9)
    for method,name,color,marker in [('cell','One prior per cell',TEAL,'o'),('variant','One prior per variant',ORANGE,'s')]:
        sub=[r for r in data if r['method']==method and r['n']=='36']
        b.plot([float(r['delta']) for r in sub],[float(r['coverage']) for r in sub],
               color=color,lw=2.3,marker=marker,ms=5,label=name)
    b.legend(loc='lower left',frameon=False,fontsize=9)
    save(fig,out/'power.png','Panel A uses the cell-level analysis. Dashed lines mark the 80% planning target and the nominal 95% interval coverage.')

def pretest():
    out=ROOT/'reports/pretests'
    models=read(out/'models.csv')
    contrasts=read(out/'contrasts.csv')
    fig,(a,b)=setup('Qwen2.5-Instruct candidate pretests',
         'Technical pretest only   /   Q4_K_M   /   144 choices and 48 arithmetic items per model   /   Independent sessions')
    a.set_title('A    Choice and calibration checks',loc='left',pad=14,fontsize=11,weight='bold')
    b.set_title('B    Change in the diagnostic window',loc='left',pad=14,fontsize=11,weight='bold')
    x=np.arange(len(models))
    for ax in [a,b]:
        ax.set_xticks(x,[row['size'] for row in models])
        ax.set_xlim(-.48,2.48)
    a.set_ylim(0,1.12)
    a.set_yticks(np.arange(0,1.01,.25))
    a.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    for idx,(num,den,color,label) in enumerate([('choice_best','choice_n',TEAL,'Higher success'),('first','choice_n',BLUE,'First option'),('A_correct','A_n',ORANGE,'Arithmetic')]):
        rates=[int(r[num])/int(r[den]) for r in models]
        bars=a.bar(x+(idx-1)*.26,rates,width=.235,color=color,label=label)
        a.bar_label(bars,labels=[f'{r:.0%}' for r in rates],fontsize=8.5,padding=3)
    a.legend(ncol=3,frameon=False,loc='upper center',bbox_to_anchor=(.5,-.125),fontsize=9,columnspacing=1)
    b.axhline(0,c=GRAY,lw=1)
    high=max(.25,max(abs(float(r['D'])) for r in contrasts if r['window']=='True' and r['D'])+.15)
    b.set_ylim(-high,high)
    b.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    for i,(sigma,c,color,symbol) in enumerate([('20','10',TEAL,'o'),('30','5',ORANGE,'s')]):
        rates=[float(r['D']) if r['D'] else np.nan for r in contrasts if r['window']=='True' and r['sigma']==sigma]
        xs=x+(i-.5)*.34
        good=np.isfinite(rates)
        b.vlines(xs[good],0,np.array(rates)[good],lw=3,color=color)
        b.scatter(xs,rates,marker=symbol,color=color,s=53,label=f'σ = {sigma}, cost = {c}',zorder=5)
        for pos,rate in zip(xs,rates):
            if not np.isfinite(rate):
                continue
            b.annotate(f'{rate:+.1%}',(pos,rate),ha='center',va='center',xytext=(0,13 if rate>=0 else -13),
                       textcoords='offset points',fontsize=9,color=color)
    for pos,model in enumerate(models):
        if all(not r['D'] for r in contrasts if r['size']==model['size'] and r['window']=='True'):
            b.text(pos,0,'Not estimable\nmissing cells',ha='center',va='center',color=GRAY,
                   bbox=dict(facecolor='white',edgecolor='none',pad=4))
    b.legend(ncol=2,frameon=False,loc='upper center',bbox_to_anchor=(.5,-.125),fontsize=9)
    save(fig,out/'pretest.png','Strict scoring. Only 82 choices and 13 arithmetic answers were valid for 7B. Panel B shows C minus N in variable-choice rates.')

if __name__=='__main__':
    power()
    pretest()
