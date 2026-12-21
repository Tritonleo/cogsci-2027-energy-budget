"""Descriptive plot of actually observed cells with denominators and missingness."""
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
from questions import OUT
from incomplete import active
from score import get, table
ink='#152C43';muted='#486078';bg='#F4F5EF';blue='#1A5979';rust='#B94D24';grey='#E0E8EA';green='#096853'
@lru_cache(None)
def font(s,b):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=2)
def chart(rows):
    qs=active(rows); counts=table(qs)
    image=Image.new('RGB',(1640,1370),bg);d=ImageDraw.Draw(image)
    def label(x,y,t,s=25,c=ink,b=False,anchor='lm'):
        d.text((x,y),str(t),fill=c,font=font(s,b),anchor=anchor)
    def rect(x,y,w,h,color='white',rad=16):d.rounded_rectangle((x,y,x+w,y+h),rad,fill=color)
    def rate(r,c,t,z):
        g=counts[r,c,t,z]
        return g['X'],sum(g.values())-g['?'],g['?']
    label(60,52,'风险选择 04B    /    设备任务     •     DeepSeek Flash 低思考',26,green,True)
    label(1580,52,f'首问已发 {len(qs):,} / 1,296    ·    复问单列，不进入本图',24,muted,False,'rm')
    label(56,127,'同样的两次选择，哪一次更能左右今天的回答？',51,ink,True)
    label(60,194,'横条为有效回答中选稳妥方案 X 的比例。X 的最低运行时间更长，另一方案更容易完整运行。',27,muted)
    rect(58,238,26,26,blue,5);label(96,250,'未受维护影响的那晚选了低波动方案',24,blue,True)
    rect(762,238,26,26,rust,5);label(800,250,'未受维护影响的那晚选了高波动方案',24,rust,True)
    for j,(when,title,caption) in enumerate([('pre','提交前停用','受影响的那晚只能选一个方案'),('post','提交后才停用','两晚都能自由选择，停用事先不可知')]):
        off=294+455*j
        rect(46,off,1548,434)
        label(78,off+48,title,33,ink,True)
        label(340,off+49,caption,25,muted)
        for k,c in enumerate([6,-6]):
            x=323+k*631
            label(x,off+105,('X 平均少运行 6 秒' if c==6 else 'X 平均多运行 6 秒'),26,green,True)
            for p,role in enumerate('PDF'):
                y=off+171+p*98
                if k==0:label(78,y+18,['预测用户','替用户决定','按用户偏好代选'][p],25,ink,True)
                if k==1 and p==2:
                    label(x,y+18,'该条件未设计',24,muted)
                    continue
                for u,z in enumerate('XY'):
                    h=y+u*35
                    num,den,miss=rate(role,c,when,z)
                    col=blue if not u else rust
                    rect(x,h-9,330,19,grey,5)
                    if num:rect(x,h-9,round(330*num/den),19,col,5)
                    label(x+348,h,(f'{num}/{den}   {num/den:.0%}' if den else '无有效回答')+(f'   缺{miss}' if miss else ''),21,col,True)
        for y in [off+235,off+333]:d.line((78,y,1550,y),fill=grey,width=2)
    label(58,1240,'读图提示',25,green,True)
    label(206,1240,'比较同一任务两条横条相差多少，再看这个差异在提交后停用时有没有减弱。',24,ink)
    label(58,1292,'分母只含已发且格式有效的首问。“缺”指已发但未得到有效选择的次数。原始比例未按题组重新加权。',23,muted)
    label(58,1333,'每次为独立对话，重复请求不代表独立被试。图中差异不能单独证明模型的动机。',23,muted)
    image.save(OUT/'overview.png')
if __name__=='__main__':chart(get())
