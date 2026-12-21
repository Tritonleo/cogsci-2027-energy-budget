"""Create the side-by-side audit sheet and a figure from local CSVs."""
from source import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
def link(r):
    return f"[Q{r['n']:04d} · {r['answer']}](../risk-perception-03r/questions/{r['item']}.md#q{r['n']:04d})"
def cases():
    d,p=get()
    codes={int(a['seq']):a for a in table(OUT/'endings.csv')}
    s=['# 19 对相同输入、不同回答','',
        '[回到结论](README.md) · [全部 144 对复问](repeats.csv) · [末段编码](endings.csv)','',
        '下列每一行都是同一份请求在 03R 首批及末批的两次回答，点击原答查看实际题面和可展开的接口返回文本。甲乙标签在不同版本间互换，X 表示波动较小的选项。末段归类是遮住标签后的单人解读，已在查看部分样例后制定，不能当作机制证据。','',
        '|材料|波动小的一方|两边平均运行分钟|首次回答|末段依据|复问回答|末段依据|','|---|---|---:|---|---|---|---|']
    for a,b in switched(d,p):
        x=d[a];y=d[b]
        assert x['question']==y['question'] and x['meanX']==x['meanY']
        s.append(f"|{x['item']}|{x['X']}|{240-float(x['meanX']):g}|{link(x)}|{codes[a]['note']}|{link(y)}|{codes[b]['note']}|")
    s+=['','## 选择较小波动要多损失 6 秒的 96 条完整改写','',
        '每行同一组数字。按 X 是甲还是乙、在前还是在后，依次列出四次独立选择。下表每一列都可直接点击。','',
        '|材料|X 与 Y 平均运行分钟|X 是甲且先列|X 是甲且后列|X 是乙且先列|X 是乙且后列|选 X 次数|','|---|---|---|---|---|---|---:|']
    h=defaultdict(list)
    for r in d.values():
        if r['style']=='R' and r['seconds']=='6':h[r['item']].append(r)
    for item,rows in sorted(h.items()):
        z=sorted(rows,key=lambda r:r['version'])
        assert [(a['X'],a['first']) for a in z]==[('甲','X'),('甲','Y'),('乙','X'),('乙','Y')]
        m=[240-float(z[0]['mean'+k]) for k in 'XY']
        s.append('|'+ '|'.join([item,f'{m[0]:g} 与 {m[1]:g}',*map(link,z),str(sum(a['x'] for a in z))])+'|')
    (OUT/'examples.md').write_text('\n'.join(s)+'\n')
def draw():
    ag={(r['style'],r['cost_or_response']):r for r in table(OUT/'cells.csv')}
    results={(r['test'],r['feature']):float(r['auc']) for r in table(OUT/'prediction.csv')}
    transfer=defaultdict(int)
    for r in table(OUT/'transfer.csv'):
        transfer[r['feature']]+=int(r['rank']=='1')
    col='#152F45';teal='#00685F';indigo='#4058A1';bg='#F0F4F5';gray='#496376';light='#E1E9EA'
    im=Image.new('RGB',(1460,1230),bg);d=ImageDraw.Draw(im)
    @lru_cache(None)
    def face(n,b):
        return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n,index=2)
    def label(x,y,txt,n=24,c=col,b=False,anchor='lm'):
        d.text((x,y),str(txt),font=face(n,b),fill=c,anchor=anchor)
    def panel(y,h):d.rounded_rectangle((42,y,1418,y+h),18,'white')
    def bar(x,y,v,maxv,w,color):
        d.rounded_rectangle((x,y-13,x+w,y+13),5,light)
        if v:d.rounded_rectangle((x,y-13,x+w*v/maxv,y+13),5,color)
    label(56,42,'DEEPSEEK FLASH   /   03R 解释复核                                      独立对话   ·   仅分析已保存的文本',24,teal,True)
    label(53,109,'算出同样的平均时长，会选同一个方案吗？',49,col,True)
    panel(175,333)
    label(77,225,'1    两种问法下，解释中先写出的平均值不同',32,col,True)
    label(78,276,'平均损失相等时，每种问法各 96 次。下图只认等号右侧能匹配平均值的数字。',24,gray)
    for j,(sty,title) in enumerate([('000','原版'),('R','完整改写')]):
        r=ag[sty,'0'];a,b,c=[int(r[k]) for k in ('first_loss','first_runtime','unclear')]
        y=348+j*74
        label(81,y,title,27,col,True)
        pos=235
        for val,color in ((a,indigo),(b,teal),(c,light)):
            if val:d.rectangle((pos,y-19,pos+val*7,y+19),fill=color)
            pos+=val*7
        for i,(txt,color) in enumerate([(f'损失 {a}',indigo),(f'时长 {b}',teal),(f'未定 {c}',gray)]):
            label(954+i*147,y,txt,24,color,True)
    label(80,477,'“先写出”只能依据文本判断，无法确定内部先算了哪一个量。',22,gray)
    panel(530,290)
    label(77,580,'2    即便都先写运行时长，选择仍然分成两边',32,col,True)
    label(77,633,'完整改写中，选较稳方案要多损失 6 秒。下图显示各组先写运行时长的比例。',24,gray)
    for j,(key,title,cn) in enumerate([('R_X','选较稳方案',teal),('R_Y','选平均更划算的方案',indigo)]):
        a=ag[key,'6'];n=int(a['n']);k=int(a['first_runtime']);y=697+j*68
        label(80,y,title,25,col,True)
        bar(405,y,k,n,675,cn)
        label(1120,y,f'{k}/{n}   {k/n:.1%}',26,cn,True)
    panel(840,285)
    label(77,890,'3    完全相同的问题，改答时两份解释在哪里分开？',31,col,True)
    label(77,945,'另取 19 对等均值改答。遮住标签和数字，分类器判断每对中哪份解释对应较稳的选择。',23,gray)
    for j,(feature,title) in enumerate([('opening_80','开头 80 字符'),('preend_80','末尾之前的 80 字符'),('ending_80','末尾 80 字符')]):
        x=80+445*j;label(x,1002,title,25,gray,True)
        label(x,1065,str(transfer[feature])+' / 19 对',36,teal if j==2 else col,True)
    label(56,1164,'分类器在另一套数字上训练。末段常直接说明为什么选，不能据此判定作决定的时间。',23,col)
    label(56,1200,'19 对中有 2 对文本较短，开头与末尾可能重叠。排除后，末段区分对了 16/17 对。',21,gray)
    im.save(OUT/'summary.png')
if __name__=='__main__':
    cases();draw()
