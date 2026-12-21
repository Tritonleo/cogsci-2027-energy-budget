"""Display the exploratory history contrast separately from the primary figure."""
from chart import *
def figure(rows):
    s=[dict(r,**numbers(r),pick=pick(r)) for r in rows if r['module']=='core' and r['family']=='A' and r['variant'] in ('XY','YX') and r['status']=='valid']
    fig=plt.figure(figsize=(11,7.25),dpi=150,facecolor=bg)
    a=fig.add_axes([0,0,1,1])
    a.set(xlim=(0,1100),ylim=(725,0))
    a.set_axis_off()
    def word(x,y,t,size=12,col=ink,bold=False,align='left'):
        a.text(x,y,t,fontsize=size,color=col,weight='bold' if bold else 'normal',va='center',ha=align)
    def card(x,y,w,h):
        a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.1,rounding_size=14',fc='white',lw=0))
    word(40,38,'04E    /    事后发现     ·     需要新题验证',11,act,True)
    word(40,85,'总体接近对半分，按过去两晚的选择分组后呢？',22,ink,True)
    word(40,130,'只看两项目标冲突、未达线会作废的 96 题。两种方案都可能失败，问法固定为替人决定。',12,gray)
    card(36,165,1028,286)
    word(245,206,'选成功率更高的一项',12,act,True)
    word(1030,206,'选平均成果更多的一项',12,orange,True,'right')
    for i,(h,label) in enumerate([('XY','全部代选'),('X','过去两次求稳'),('Y','过去两次冒险')]):
        sub=[r for r in s if r['role']=='D' and r['condition']=='F' and r['history'] in h]
        n=len(sub);v=sum(r['pick']==r['pr'] for r in sub)
        y=263+67*i
        word(60,y,label,13,ink,True)
        x0=245;x1=1030;xm=x0+(x1-x0)*v/n
        for lo,hi,c,num in [(x0,xm,act,v),(xm,x1,orange,n-v)]:
            a.fill_between([lo,hi],y-20,y+20,color=c,lw=0)
            word((lo+hi)/2,y,str(num),14,'white',True,'center')
    for j,(t,label) in enumerate([('D','代选'),('P','预测本人')]):
        x=36+523*j
        card(x,470,505,179)
        word(x+22,504,label+'  /  选择成功率较高项的次数',12,ink,True)
        word(x+255,545,'只记录',11,gray,False,'center')
        word(x+411,545,'会作废',11,gray,False,'center')
        for i,(h,nm) in enumerate([('X','过去求稳'),('Y','过去冒险')]):
            y=578+38*i;word(x+22,y,nm,12,ink)
            for k,c in enumerate('MF'):
                sub=[r for r in s if r['role']==t and r['condition']==c and r['history']==h]
                v=sum(r['pick']==r['pr'] for r in sub)
                word(x+255+156*k,y,f'{v} / {len(sub)}',13,(act if i==0 else orange) if k else gray,k==1,'center')
    word(40,689,'该组题目中成功率较高的一项也有较小的最终成果方差。两种解释尚不能分开。',11,gray)
    fig.savefig(OUT/'history.png')
    plt.close(fig)
if __name__=='__main__':figure(audit()[0])
