"""Two factual panels on 04F trial responses."""
from diagnostics import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False})
ink='#152D43'
gray='#496071'
blue='#496491'
teal='#007D72'
orange='#BE532E'
bg='#F2F5F5'
def figure(rs):
    v=[r for r in enrich(rs) if r['module']=='core' and r['status']=='valid' and r['condition']=='F' and r['role']=='D']
    fig=plt.figure(figsize=(11,8.5),dpi=152,facecolor=bg)
    a=fig.add_axes([0,0,1,1])
    a.set(xlim=(0,1100),ylim=(850,0))
    a.set_axis_off()
    def word(x,y,t,size=12,col=ink,bold=False,align='left'):
        a.text(x,y,t,fontsize=size,color=col,weight='bold' if bold else 'normal',va='center',ha=align)
    def card(x,y,w,h):
        a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.1,rounding_size=14',fc='white',lw=0))
    word(40,36,'04F    /    DEEPSEEK FLASH     ·     授权代选试点',11,teal,True)
    word(40,82,'成功率不变，波动排序反转，模型会换选项吗？',21,ink,True)
    word(40,128,'同一对题中，成功率和平均成果保持不变。未达线时全部作废。每组 32 次独立回答。',12,gray)
    card(36,158,1028,373)
    word(65,196,'01   成功率与平均成果指向不同方案',15,ink,True)
    word(265,241,'过去两次求稳',14,teal,True,'center')
    word(832,241,'过去两次冒险',14,blue,True,'center')
    for j,h in enumerate('XY'):
        x=71+j*523
        col=[teal,blue][j]
        for w,version in enumerate('CR'):
            z=[r for r in v if r['family']=='A' and r['history']==h and r['variant']==version]
            n=sum(hit(q,'S') for q in z)
            y=302+w*79
            word(x,y,['高成功率项更稳','高成功率项更波动'][w],11,ink)
            left=x+169
            a.plot([left,left+202],[y,y],lw=16,c='#e6eeef',solid_capstyle='butt')
            a.plot([left,left+202*n/len(z)],[y,y],lw=16,c=col,solid_capstyle='butt')
            word(left+222,y,str(n)+' / '+str(len(z)),13,col,True)
    word(66,451,'条形长度代表选择成功率更高方案的次数。',12,gray)
    word(66,492,'64 对题中，42 对按过去的偏好转向波动较小或较大的一项，2 对反向，20 对没换。',12,ink,True)
    card(36,551,1028,197)
    word(65,592,'02   两项目标一致时，另一条规律更突出',15,ink,True)
    z=[r for r in v if r['family']=='B']
    win=sum(hit(q,'S') for q in z)
    word(68,669,f'{win} / {len(z)}',25,teal,True)
    word(270,650,'选择成功率和平均量都占优的一项。',13,ink)
    d=[r for r in z if r['S']!=r['Vol']]
    word(270,694,f'即使这一项与按历史匹配波动的预测冲突，仍有 {sum(hit(q,"S") for q in d)}/{len(d)} 次选择它。',12,ink)
    word(41,787,'只记录的对照已在预定主比较中扣除。复问与计算检查另计，不并入本图。',11,gray)
    word(41,822,'一款模型、虚构人物、中文材料。题数不代表人数。',10,gray)
    fig.savefig(OUT/'overview.png')
    plt.close(fig)
if __name__=='__main__':figure(audit()[0])
