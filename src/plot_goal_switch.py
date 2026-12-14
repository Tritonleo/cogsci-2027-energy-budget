"""How often was the starting choice and its counterfactual both correct?"""
import os,csv
from design import ROOT
os.environ.setdefault('MPLCONFIGDIR',str(ROOT.parent/'work/mplconfig'))
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.font_manager import findfont
from goal_switch import OUT,PLAN

def read(name):
    with (OUT/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def figure():
    data={}
    for r in read('contrasts.csv'):
        if r['contrast'] in ('card_goal','reward_goal','reward_rule'):
            data[r['size'],r['contrast']]=[int(r[k]) for k in ('both_correct','unchanged','both_wrong')]
    for r in read('reversal_summary.csv'):
        if r['goal']=='all':
            data[r['size'],'count_'+r['kind']]=[int(r[k]) for k in ('both_right','unchanged','both_wrong')]
    rows=[('card_goal','换卡种'),('reward_goal','换奖励'),('reward_rule','换兑换规则'),
          ('count_reward','换张数，问奖励'),('count_direct','换张数，问卡种')]
    font='Noto Sans CJK JP'
    findfont(font,fallback_to_default=False)
    navy='#122D43'; gray='#4C6172'
    colors=['#007567','#CAD7E2','#B14B2C','#8C7A95']
    plt.rcParams.update({'font.family':font,'text.color':navy})
    fig=plt.figure(figsize=(12.6,6.15),dpi=155)
    ax=fig.add_axes([0,0,1,1]);ax.axis('off')
    def rect(x,y,w,h,col):
        ax.add_patch(Rectangle((x,y),w,h,facecolor=col,edgecolor='none'))
    fig.text(.035,.90,'模型改选时，两问都答对了吗？',weight='bold',fontsize=19)
    fig.text(.035,.825,'每条横带为 16 对题，每对的正确地点都应反转。带内标注该类回答的对数。',fontsize=11,color=gray)
    for j,size in enumerate(PLAN['models']):
        x=.181+j*.267
        fig.text(x,.73,size,fontsize=13,weight='bold')
        for i,(k,label) in enumerate(rows):
            y=.625-i*.088-(.038 if i>=3 else 0)
            if j==0:fig.text(.035,y+.026,label,fontsize=11,va='center')
            counts=data[size,k]
            assert sum(counts)<=16
            p=x
            for h,n in enumerate(counts+[16-sum(counts)]):
                if not n:continue
                w=n*.015
                rect(p,y,w-.001,.054,colors[h])
                fig.text(p+w/2,y+.027,str(n),ha='center',va='center',fontsize=10.4,
                        color=navy if h==1 else 'white',weight='bold')
                p+=w
    rect(.035,.407,.923,.0015,'#D7E2E9')
    for i,label in enumerate(('改选且两问都对','没有改选','改选但两问都错','非完整对')):
        x=.035+i*.207
        rect(x,.146,.016,.030,colors[i])
        fig.text(x+.024,.161,label,fontsize=10.5,va='center')
    fig.text(.035,.061,'上三行为目标切换试点，下两行为事后提出的数字交换对照。各行共享 8 张表及部分原回答，不能作为独立样本相加。',fontsize=10.1,color=gray)
    fig.savefig(OUT/'paired.png',metadata={'Software':'Matplotlib'})
    plt.close(fig)

if __name__=='__main__':figure()
