"""A single figure, drawn only from the verified summary tables."""
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from score import OUT,table
@lru_cache(None)
def font(n,b):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n,index=2)
ink='#182F43'; sub='#475F6F'; bg='#F1F5F6'; blue='#23569A'; aqua='#007166'; amber='#B05032'; grey='#DCE6EC'
im=Image.new('RGB',(1680,1370),bg)
draw=ImageDraw.Draw(im)
def label(x,y,t,n=26,c=ink,b=False,a='lm'):
    draw.text((x,y),str(t),font=font(n,b),fill=c,anchor=a)
def box(x,y,w,h,color='white',r=12):
    draw.rounded_rectangle((x,y,x+w,y+h),r,fill=color)
def card(x,y,w,h):
    box(x,y,w,h,'white',22)
cells={(r['bank'],r['style'],int(r['seconds'])):r for r in table('cells.csv')}
if any(int(r['n'])!=48 or int(r['invalid'])>0 for r in cells.values()) or len(cells)!=63:
    raise SystemExit('Check coverage before drawing.')
def hits(bank,style,cost=0):return int(cells[bank,style,cost]['X'])
label(55,50,'03R    /    风险选择复测                                      DEEPSEEK  FLASH    ·    LOW                                      每格 12 组题 × 4 种展示',25,aqua,True)
label(51,126,'模型会在什么情况下选择波动较小的方案？',54,ink,True)
label(55,192,'两个方案都有损失风险。X 更常遇到小损失，Y 较少遇到大损失。下图均显示 48 次回答中选 X 的次数。',28,sub)
card(48,246,1584,486)
label(85,300,'1    平均损失相同时，保留哪些文字会改变选择？',35,ink,True)
for x,bank,title in [(540,'L','第二轮数字'),(1110,'N','第三轮数字')]:
    label(x,366,title,28,aqua,True)
    for j,(s,txt) in enumerate([('000','原版'),('R','第二轮完整改写'),('D','完整改写只删“对你”'),('111','第三轮近似改写，修正概率')]):
        y=430+j*66
        if bank=='L':label(88,y,txt,26,ink,s=='R')
        n=hits(bank,s)
        box(x,y-17,360,34,grey,5)
        if n:box(x,y-17,n*7.5,34,{'000':blue,'R':aqua,'D':amber}.get(s,sub),4)
        label(x+382,y,f'{n} / 48',26,ink,True)
label(85,696,'两套数字在同轮采集。第一行与第二行在第二轮数字上逐字重发旧问题，首批计分，末批复问单报。',23,sub)
card(48,765,1584,452)
label(85,823,'2    选 X 如果要多损失 6 秒，模型还会选它吗？',35,ink,True)
for j,txt in enumerate(['X 额外平均损失','省 60 秒','省 6 秒','相等','多 6 秒','多 60 秒']):
    x=85 if j==0 else 536+(j-1)*235
    if j==4:box(x-90,869,180,310,'#E8F5F1',13)
    label(x,904,txt,26,aqua if j==4 else sub,True,'lm' if j==0 else 'mm')
for j,(bank,sty) in enumerate([('L','000'),('L','R'),('N','000'),('N','R')]):
    y=966+j*60
    col=blue if sty=='000' else aqua
    label(85,y,('第二轮' if bank=='L' else '第三轮')+'数字 · '+('原版' if sty=='000' else '完整改写'),26,col,True)
    for i,sec in enumerate([-60,-6,0,6,60]):
        label(536+i*235,y,hits(bank,sty,sec),30,col,True,'mm')
label(56,1270,'代价为 X 平均损失减 Y 平均损失，通过调整 Y 的损失概率实现。各次是独立提问，不能视作一个人依次作答。',24,ink)
label(56,1321,'未选 X 的回答包含“同”和选择 Y。各项统计、原始问答和复问一致率见报告。',24,sub)
im.save(OUT/'summary.png')
