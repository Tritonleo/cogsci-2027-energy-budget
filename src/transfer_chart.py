"""Compare trial counts on distinct old and new item sets. Noto Sans CJK required."""
import os
from design import ROOT
os.environ.setdefault('MPLCONFIGDIR',str(ROOT.parent/'work/mplconfig'))
from reconcile_runs import csvread
from transfer import OUT,PLAN,MODES
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.font_manager import findfont

def chart():
    font='Noto Sans CJK JP'
    findfont(font,fallback_to_default=False)
    navy='#143451';gray='#4D6378';highlight='#08796F'
    plt.rcParams.update({'font.family':font,'text.color':navy})
    fig=plt.figure(figsize=(12.5,6.25),dpi=165)
    ax=fig.add_axes([0,0,1,1]);ax.axis('off')
    fig.text(.04,.902,'把达标张数换成蓝卡张数，模型还会做相同选择吗？',weight='bold',fontsize=19)
    fig.text(.04,.829,'三款 Qwen2.5-Instruct 的选择结果    /    每格为选中达标概率更高一项的次数 ÷ 计划题数',fontsize=11,color=gray)
    def rect(x,y,w,h,c):
        ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor='none'))
    def panel(x,w,title,heads,keys,data,n):
        fig.text(x,.724,title,weight='bold',fontsize=13)
        for j,(head,k) in enumerate(zip(heads,keys,strict=True)):
            a=x+w*j/len(keys)
            cell=w/len(keys)-.011
            fig.text(a,.64,head,fontsize=10.5,color=gray)
            for i,size in enumerate(PLAN['models']):
                y=.521-i*.124
                r=data[size,k]
                v=int(r['correct'])
                assert int(r.get('n',r['valid']))==n
                if x<.2 and not j:fig.text(.04,y+.022,size,fontsize=12,weight='bold')
                fig.text(a,y+.025,f'{v} / {n}',fontsize=12,weight='bold')
                rect(a,y-.001,cell,.012,'#E4EBF0')
                rect(a,y-.001,cell*v/n,.012,highlight if k=='given' else ('#AC562A' if k=='blue_reverse' else '#466886'))
                rect(a+cell/2-.0006,y-.008,.0012,.026,navy)
    old={(r['model'],r['variant']):r for r in csvread(ROOT/'reports/threshold-pilot-01/recount.csv')}
    new={(r['size'],r['mode']):r for r in csvread(OUT/'choices.csv')}
    panel(.122,.245,'原试点   ·   12 个状态',['原题','给达标数'],MODES[:2],old,48)
    panel(.407,.565,'补充试点   ·   4 个新状态',['原题','给达标数','蓝卡数同向','蓝卡数反向'],MODES,new,16)
    rect(.38,.255,.001,.493,'#DAE3E9')
    fig.text(.04,.155,'蓝卡数量与得分无关。同向时，蓝卡多的地点也更易达标。反向时，蓝卡多的地点更难达标。短竖线标示 50%。',fontsize=10.5,color=gray)
    fig.text(.04,.092,'同一状态下的四种位置与标签组合共享一个种子。两轮题目与运行平台不同，不能把跨轮差异直接解释为能力变化。',fontsize=10.5,color=gray)
    fig.savefig(OUT/'transfer.png',metadata={'Software':'Matplotlib'})
    plt.close(fig)
if __name__=='__main__':chart()
