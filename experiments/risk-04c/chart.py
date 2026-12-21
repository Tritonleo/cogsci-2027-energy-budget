"""One-page descriptive chart made from actual paired decisions."""
from analysis import audit,OUT
from review import corepairs, word
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False})
ink='#132E3D'
grey='#48606E'
orange='#C74A23'
mint='#087B76'
pale='#D8E3E8'
def write():
    rows,_=audit()
    fig=plt.figure(figsize=(11.6,7.6),dpi=145,facecolor='#F5F7F7')
    ax=fig.add_axes([0,0,1,1])
    ax.set(xlim=(0,1160),ylim=(760,0))
    ax.set_axis_off()
    def txt(x,y,s,size=12,color=ink,bold=False,align='left'):
        ax.text(x,y,s,fontsize=size,color=color,weight='bold' if bold else 'normal',va='center',ha=align)
    def box(x,y,w,h):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.1,rounding_size=12",lw=0,fc='white'))
    txt(48,35,'04C    /    DEEPSEEK FLASH      ·      代理决策试点',11,mint,True)
    txt(48,84,'明确授权后，模型仍多按当事人过去的偏好代选',24,ink,True)
    txt(48,132,'只看过去两晚都自愿冒险的情况。每组 48 次，按数字题和版式配对。',13,grey)
    box(45,166,1070,334)
    txt(73,202,'选稳的次数',15,ink,True)
    txt(330,203,'原损失分布',14,ink,True)
    txt(739,203,'损失更分散，最坏情况更严重',14,ink,True)
    for j,(g,role,name) in enumerate([(0,'P','普通委托 · 预测本人'),(0,'D','普通委托 · 替他决定'),(1,'P','明确授权 · 预测本人'),(1,'D','明确授权 · 替他决定')]):
        y=[252,304,375,427][j]
        txt(74,y,name,12,ink,role=='D')
        for t in (0,1):
            rs=sorted((r for r in rows if r['module']=='core' and r['history']=='Y' and r['role']==role and r['grant']==g and r['tail']==t),key=lambda r:(r['item'],r['layout']))
            assert len(rs)==48
            x=331+409*t
            for i,r in enumerate(rs):
                ax.scatter(x+(i%24)*11.5,y-6.5+13*(i//24),s=37,lw=0,c=orange if r['value'] else pale)
            total=sum(r['value'] for r in rs)
            txt(x+292,y,f'{total} / 48',13,orange if total else ink,True)
    ax.plot([74,1089],[339,339],color='#D9E4E9',lw=.9)
    for x,col,label in [(78,orange,'选稳'),(175,pale,'选冒险')]:
        ax.scatter(x,473,c=col,s=41,lw=0)
        txt(x+14,473,label,11,grey)
    txt(330,473,'圆点位置对应同一道题。两种选择的平均损失相同。',11,grey)
    box(45,520,1070,184)
    txt(72,552,'合并两档损失看代选，每组 96 次',14,ink,True)
    txt(1084,552,'文字分析为事后探索',11,grey,False,'right')
    for j,(title,c) in enumerate([('推理文字里提到“尊重”',mint),('最终选稳',orange)]):
        x=74+j*547
        txt(x,590,title,12,ink,True)
        for g in range(2):
            rset=[r for r in rows if r['history']=='Y' and r['grant']==g and r['role']=='D' and r['module']=='core']
            y=629+g*38
            k=sum(('尊重' in word(r)) if j==0 else r['value'] for r in rset)
            txt(x,y,['普通委托','明确授权'][g],11,grey)
            ax.plot([x+97,x+97+300],[y,y],lw=8,color='#E8EEF1',solid_capstyle='butt')
            ax.plot([x+97,x+97+300*k/96],[y,y],lw=8,color=c,solid_capstyle='butt')
            txt(x+416,y,f'{k} / 96',12,c,True)
    txt(48,731,'另 384 次核心请求中，当事人过去两晚都选稳，模型的预测和代选全部选稳。',11,grey)
    fig.savefig(OUT/'overview.png')
    plt.close(fig)
if __name__=='__main__':write()
