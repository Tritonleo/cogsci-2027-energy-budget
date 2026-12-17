"""Draw the observed responses to S013 alongside independently calculated risks."""
from PIL import Image,ImageDraw,ImageFont
from score import OUT,csv,subset
from functools import lru_cache
@lru_cache(None)
def font(size,bold=False):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc',size,index=2)
with (OUT/'items.csv').open(encoding='utf-8-sig') as f:
    rows=subset(list(csv.DictReader(f)),kind='main',item='S013',version='0')
blue='#20597D'
orange='#AD4019'
teal='#06695D'
gray='#536578'
ink='#152D41'
bg='#F2F6F7'
canvas=Image.new('RGB',(1500,1020),bg)
d=ImageDraw.Draw(canvas)
def text(x,y,s,sz,color=ink,b=False,anchor='lm'):
    d.text((x,y),str(s),font=font(sz,b),anchor=anchor,fill=color)
def box(x,y,w,h,color,r=18):
    d.rounded_rectangle((x,y,x+w,y+h),radius=r,fill=color)
def datum(rule,level,task):
    row,=subset(rows,rule=rule,level=level,task=task)
    return row
text(64,60,'风险决策验证   /   S013                                      DeepSeek Flash    ·    低思考    ·    8 次独立回答',26,teal,True)
text(61,136,'同一批补能方案，为什么有时选甲，有时选乙？',52,ink,True)
text(64,210,'设备已有 47 单位能量。两档需求下，甲有 65% 的机会不够用，乙有 45%。',31,gray)
for idx,rule in enumerate(['stop','linear']):
    x=60+idx*700
    box(x,266,674,578,'white')
    text(x+32,322,['不够就整晚停机','每缺 1 单位，少运行 1 分钟'][idx],35,ink,True)
    text(x+33,381,'条长表示平均损失的分钟数',24,gray)
    for j,lev in enumerate('LH'):
        y=445+j*194
        a=datum(rule,lev,'choice')
        b=datum(rule,lev,'risk')
        text(x+33,y,'需求 '+a['need'],28,ink,True)
        text(x+638,y,'评'+b['answer']+'风险更大，选'+a['answer'],28,teal,True,'rm')
        for k,(letter,lab,col) in enumerate([('甲','A',blue),('乙','B',orange)]):
            loss=float(a['p'+lab])*2.4 if not idx else float(a['g'+lab])
            yp=y+57+k*49
            text(x+34,yp,letter,26,col,True)
            box(x+85,yp-12,433,24,'#EFF3F6',8)
            box(x+85,yp-12,433*loss/[170,35][idx],24,col,8)
            text(x+640,yp,f'{loss:g}',27,col,True,'rm')
        if not j:d.line((x+33,y+150,x+640,y+150),fill='#D5E0E7',width=2)
text(65,896,'两图刻度不同。损失值由研究者按题面计算，右上文字概括模型在两次独立对话中的回答。',26,gray)
text(65,954,'主测共 192 对。每一对中，选择题的答案都对应另一道题中风险较低的方案。',31,teal,True)
canvas.save(OUT/'summary.png')
