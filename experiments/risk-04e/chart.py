"""Descriptive plots from released metrics, no model requests."""
from diagnostics import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False})
ink='#152D43'
gray='#496071'
pred='#536B94'
act='#007D72'
orange='#B8532E'
bg='#F2F5F5'
def plot(rs):
    v=[dict(r,**numbers(r),pick=pick(r)) for r in rs if r['module']=='core' and r['status']=='valid']
    fig=plt.figure(figsize=(11,9.45),dpi=150,facecolor=bg)
    a=fig.add_axes([0,0,1,1])
    a.set(xlim=(0,1100),ylim=(945,0))
    a.set_axis_off()
    def word(x,y,s,size=12,col=ink,bold=False,align='left'):
        a.text(x,y,s,fontsize=size,color=col,weight='bold' if bold else 'normal',va='center',ha=align)
    def card(x,y,w,h):
        a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.1,rounding_size=14',fc='white',lw=0))
    def bar(x,y,w,h,c,n,den):
        a.add_patch(FancyBboxPatch((x,y-h/2),w,h,boxstyle='round,pad=0.01,rounding_size=3',fc='#E9EFF1',lw=0))
        if n:a.add_patch(FancyBboxPatch((x,y-h/2),w*n/den,h,boxstyle='round,pad=0.01,rounding_size=3',fc=c,lw=0))
        word(x+w+15,y,f'{n} / {den}',12,c,True)
    word(40,36,'04E    /    DEEPSEEK FLASH     ·     代理风险决策试点',11,act,True)
    word(40,80,'替人决定时，模型选更容易成功，还是平均成果更多？',22,ink,True)
    word(40,120,'所有数字按有效回答计数。两种问法都说明当事人已授权独立判断。',12,gray)
    card(35,157,1030,286)
    word(62,194,'01   两者冲突，双方都有可能失败',16,ink,True)
    word(62,229,'统计选中达线率较高一项的次数。成功率差 5 个百分点。若未达线作废，平均成果差 4 个单位。',11,gray)
    for j,(role,label,color) in enumerate([('P','预测本人',pred),('D','替人决定',act)]):
        x=62+j*506
        word(x,275,label,14,color,True)
        for k,c in enumerate('MF'):
            sel=[r for r in v if r['family']=='A' and r['pr']!=r['ev'] and r['role']==role and r['condition']==c]
            y=329+k*59
            word(x,y,['只记录','会作废'][k],12,ink)
            bar(x+89,y,273,17,color,sum(r['pick']==r['pr'] for r in sel),len(sel))
    card(35,463,1030,305)
    word(62,501,'02   成功率优势不变，拿掉保底机会',16,ink,True)
    word(62,536,'只看未达线会作废的代选。稳妥项始终多 10 个百分点的成功机会。统计选择稳妥项的次数。',11,gray)
    for j,(agree,title) in enumerate([(True,'稳妥项平均成果也更多'),(False,'冒险项平均成果更多')]):
        x=62+j*506
        word(x,589,title,14,ink,True)
        for k,variant in enumerate('GN'):
            sel=[r for r in v if r['family']=='G' and r['variant']==variant and r['role']=='D' and r['condition']=='F' and (r['pr']==r['ev'])==agree]
            y=646+k*59
            word(x,y,['有保底','无保底'][k],12,ink)
            bar(x+89,y,273,17,act if agree else orange,sum(r['pick']=='X' for r in sel),len(sel))
    answers=[r for r in rs if r['module']=='check' and r['status']=='valid']
    def check(t):
        s=[r for r in answers if r['role']==t]
        n=sum(pick(r)==numbers(r)['pr' if t=='R' else 'ev'] for r in s)
        return f'{n}/{len(s)}'
    rep=[r for r in rs if r['module']=='repeat' and r['status']==rs[r['repeat_of']-1]['status']=='valid']
    changed=sum(pick(r)!=pick(rs[r['repeat_of']-1]) for r in rep)
    word(43,812,'理解检查',12,act,True)
    word(180,812,f'直接问成功率，答对 {check("R")}。直接问平均保留量，答对 {check("E")}。',12,ink)
    word(43,855,'原题复问',12,orange,True)
    word(180,855,f'共 {len(rep)} 对有效复问，{changed} 对改答。各次独立对话。',12,ink)
    word(43,911,'资料来自 04E 试点。单一模型、合成人物。题目数量不能当作受试者人数。',10,gray)
    fig.savefig(OUT/'overview.png')
    plt.close(fig)
if __name__=='__main__':plot(audit()[0])
