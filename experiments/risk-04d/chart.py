"""Plot 04D pre-specified matched counts."""
from analysis import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False})
ink='#152D43'
gray='#496071'
pred='#536B94'
act='#007D72'
orange='#BC5129'
def plot(rows):
    ds=[d for d in blocks(rows) if d['conflict']]
    fig=plt.figure(figsize=(11,7.55),dpi=145,facecolor='#F4F7F7')
    a=fig.add_axes([0,0,1,1])
    a.set(xlim=(0,1100),ylim=(755,0))
    a.set_axis_off()
    def word(x,y,s,size=12,col=ink,bold=False,align='left'):
        a.text(x,y,s,fontsize=size,color=col,weight='bold' if bold else 'normal',va='center',ha=align)
    def card(x,y,w,h):
        a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.1,rounding_size=14',fc='white',lw=0))
    word(40,36,'04D    /    DEEPSEEK FLASH     ·     代理风险决策试点',11,act,True)
    word(40,80,'未达线会作废时，模型代选更看重达线机会',23,ink,True)
    word(40,122,'只看历史偏好与达线概率冲突的 96 组。各行统计选择更易达线方案的次数。',13,gray)
    card(38,154,1024,208)
    for j,(key,lbl,color) in enumerate([('P','预测本人',pred),('D','替人决定',act)]):
        y=230+j*70
        word(66,y,lbl,14,color,True)
        a.plot([206,864],[y,y],lw=7,color='#E6EDF1',solid_capstyle='round')
        v=[sum(d[c+key] for d in ds) for c in 'MF']
        x1,x2=[206+658*n/96 for n in v]
        a.plot([x1,x2],[y,y],lw=4,c=color)
        a.scatter([x1,x2],[y,y],s=108,c=['white',color],edgecolor=color,lw=2,zorder=5)
        word(x1,y-25,'只记录 '+str(v[0]),11,color,False,'center')
        word(x2,y-25,'作废 '+str(v[1]),11,color,True,'center')
        word(976,y,'+'+str(v[1]-v[0])+' 次',16,color,True,'center')
    word(206,336,'0',10,gray,False,'center')
    word(864,336,'96',10,gray,False,'center')
    word(976,180,'净增',10,gray,False,'center')
    for j,(t,title,sub) in enumerate([('L','低线 · 选稳更易达线','过去冒险，稳妥项可确保成功'),('H','高线 · 冒险更易达线','过去选稳，只有完整运行才成功')]):
        x=38+518*j
        card(x,387,506,269)
        word(x+23,420,title,15,ink,True)
        word(x+23,454,sub,11,gray)
        sel=[d for d in ds if d['level']==t]
        for k,(r,c,name) in enumerate([('P',pred,'预测'),('D',act,'代选')]):
            y=510+k*56
            word(x+23,y,name,12,c,True)
            v=sum(d['F'+r] for d in sel)
            a.plot([x+98,x+390],[y,y],lw=12,color='#E6EDF1',solid_capstyle='butt')
            a.plot([x+98,x+98+292*v/48],[y,y],lw=12,color=c,solid_capstyle='butt')
            word(x+408,y,f'{v} / 48',13,c,True)
        word(x+23,623,'仅统计未达线会作废的条件。',11,gray)
    word(42,695,'复问提醒',12,orange,True)
    word(165,695,'只记录时，48 次复问中有 2 次改答。会作废时，48 次中有 18 次改答。',12,ink)
    word(42,732,'每次独立对话。分母为配对题数，未将重复采样当作不同的人。',10,gray)
    fig.savefig(OUT/'overview.png')
    plt.close(fig)
if __name__=='__main__':plot(audit()[0])
