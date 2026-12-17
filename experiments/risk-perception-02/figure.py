"""Data graphic built from cells.csv. No generation requests."""
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from score import OUT,csv,sub
@lru_cache(None)
def font(size,b):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',size,index=2)
paper='#F1F5F7';ink='#132F42';muted='#526575';teal='#006E68';red='#AB462E';grey='#D9E3E9'
W,H=1560,1190
im=Image.new('RGB',(W,H),paper)
d=ImageDraw.Draw(im)
def text(x,y,s,size=25,col=ink,b=False,anchor='lm'):
    d.text((x,y),str(s),font=font(size,b),fill=col,anchor=anchor)
def rect(x,y,w,h,fill='white',radius=0):
    d.rounded_rectangle((x,y,x+w,y+h),radius=radius,fill=fill)
with (OUT/'cells.csv').open(encoding='utf-8-sig') as f: cells=list(csv.DictReader(f))
def row(g,t,c):
    a,=sub(cells,group=g,task=t,d=str(float(c)))
    return [int(a[k]) for k in ['X','tie','Y']]
def bar(x,y,data,w=460):
    pos=x
    for n,color in zip(data,(teal,grey,red)):
        if n>0:
            wid=n*w/sum(data)
            rect(round(pos),y-14,round(wid),28,color)
            pos+=wid
text(56,53,'DeepSeek Flash    /    低思考模式                                      1,016 次独立对话     ·     等期望损失与风险溢价',25,teal,True)
text(53,124,'风险判断几乎没变，选择却随问法改变',54,ink,True)
rect(48,188,1464,427,radius=18)
text(82,240,'两方案平均损失相等时，模型怎样回答？',34,ink,True)
text(82,295,'每行 48 次回答，来自 12 组方案，每组更换代号和先后顺序。表格按实际方案归类。',25,muted)
for x,title,col in [(960,'常见小损失',teal),(1172,'答“同”',muted),(1375,'罕见大损失',red)]:
    text(x,352,title,25,col,True,'mm')
for j,(title,t,g) in enumerate([('哪边风险更大','risk','main'),('哪边风险更大','risk','rewrite'),('更愿选哪边','choice','main'),('更愿选哪边','choice','rewrite')]):
    y=403+j*54
    a=row(g,t,0)
    text(84,y,title,26,ink,True)
    text(310,y,'原问' if g=='main' else '改写',24,muted)
    bar(400,y,a,443)
    for x,n,col in zip([960,1172,1375],a,[teal,muted,red]):text(x,y,n,29,col,True,'mm')
rect(48,640,1464,415,radius=18)
text(82,698,'确定少运行一段时间，还是承担小概率的大损失？',34,ink,True)
text(82,753,'横向比较确定方案多损失的时间。负数表示确定方案反而更划算。每列 32 次选择。',25,muted)
for j,(title,col) in enumerate([('差额（分钟）',muted),('选确定方案',teal),('没有偏好',muted),('选概率方案',red)]):
    text(86,821+j*58,title,26,col,True)
for k,c in enumerate([-2,-1,-.1,0,.1,1,2]):
    x=385+k*166
    vals=row('certain','choice',c)
    if c==0:rect(x-66,786,132,242,paper,12)
    for j,(n,col) in enumerate(zip([('0' if c==0 else f'{c:+g}')]+vals,[muted,teal,muted,red])):
        text(x,821+j*58,n,27,col,True,'mm')
text(57,1105,'改写同时改变了题面、结果的叙述顺序、提问和“同”的含义说明，无法归因于某一个词。',25,ink)
text(57,1151,'0.1 分钟等于 6 秒。各格来自独立请求，不能当作同一个人连续选择的轨迹。',24,muted)
im.save(OUT/'summary.png')
