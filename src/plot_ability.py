"""Render screening scores with the fixed cutoffs and format failures visible."""
import os
import csv
from ability_screen import ROOT, OUT, SIZES
from ability_score import GATES
os.environ.setdefault('MPLCONFIGDIR', str(ROOT.parent/'work/mplconfig'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.font_manager import findfont


def read(name):
    with (OUT/(name+'.csv')).open(encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))


def plot():
    scores={r['size']:r for r in read('summary')}
    invalid={(r['task'],r['size']):int(r['invalid']) for r in read('format')}
    invalid.update({(r['swap'],r['size']):int(r['incomplete']) for r in read('stability')})
    tasks={'arithmetic':'能量结算','threshold':'达标判断','probability':'收益概率',
           'dominance':'明确优势选择','label':'换标签仍选同一项','position':'换位置仍选同一项'}
    navy,muted='#142F47','#53697C'
    green,rust,gray='#006F68','#CF6337','#D4DDE6'
    font='Noto Sans CJK JP'
    findfont(font,fallback_to_default=False)
    plt.rcParams.update({'font.family':font,'text.color':navy})
    fig=plt.figure(figsize=(13.1,6.95),dpi=155)
    ax=fig.add_axes([0,0,1,1])
    ax.axis('off')
    def rect(x,y,w,h,c):
        ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor='none'))
    def label(x,y,t,fs=12,c=navy,style='normal',align='left'):
        fig.text(x,y,t,fontsize=fs,color=c,weight=style,va='center',ha=align)
    label(.034,.919,'哪些模型能进入正式实验的下一步核验？',20,style='bold')
    label(.034,.851,'每模型 100 题。前四行看答对多少题，后两行看交换前后有多少对选择了同一内容。所有门槛都要通过。',11,muted)
    label(.034,.752,'筛查项目',12,style='bold')
    label(.192,.752,'门槛',12,style='bold',align='center')
    for j,size in enumerate(SIZES):
        x=.247+j*.249
        label(x,.752,'Qwen2.5   '+size,12,style='bold')
        n=sum(int(scores[size][k])>=a for k,(a,_) in GATES.items())
        label(x+.216,.752,f'{n} / 6 达标',10.5,green if n==6 else muted,align='right')
        for i,(k,(cut,total)) in enumerate(GATES.items()):
            y=.665-.076*i-(.033 if i>=4 else 0)
            if not j:
                label(.034,y,tasks[k],11)
                label(.192,y,f'{cut}/{total}',11,muted,align='center')
            hit=int(scores[size][k])
            miss=invalid[k,size]
            assert 0<=hit<=total-miss
            w=.155
            rect(x,y-.017,w,.034,gray)
            rect(x,y-.017,w*(1-miss/total),.034,rust)
            rect(x,y-.017,w*hit/total,.034,green)
            rect(x+w*cut/total-.001,y-.023,.002,.046,navy)
            label(x+.216,y,f'{hit}/{total}',11,green if hit>=cut else navy,'bold','right')
    for y in (.711,.391,.19):
        rect(.034,y,.932,.0015,'#D7DFE6')
    for j,(text,color) in enumerate([('答对或保持选择',green),('答错或改变选择',rust),('格式无效或缺答',gray),('入选门槛',navy)]):
        x=.035+j*.224
        rect(x,.123,.002 if j==3 else .017,.028,color)
        label(x+.024,.137,text,11)
    label(.034,.064,'后两行复用了 10 个优势情境的 40 道题。持续选错也能保持稳定，须同时检查优势题正确率。',10.5,muted)
    fig.savefig(OUT/'screen.png',metadata={'Software':'Matplotlib'})
    plt.close(fig)


if __name__=='__main__':
    plot()
