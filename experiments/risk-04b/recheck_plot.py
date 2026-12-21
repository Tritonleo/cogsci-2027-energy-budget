"""Offline figure. Numbers read from the independent audit tables."""
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from recheck import records,OUT
from collections import Counter
navy='#152d40';gray='#536475';green='#0e715d';blue='#196298';orange='#b04b1c';light='#ecefed';white='#ffffff'
@lru_cache(None)
def font(size,b):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',size,index=2)
def make():
    im=Image.new('RGB',(1600,1290),'#f4f5f1');d=ImageDraw.Draw(im)
    def label(x,y,text,size=29,fill=navy,b=False,right=False):
        f=font(size,b)
        assert (d.textlength(text,font=f)<x if right else x+d.textlength(text,font=f)<1590),text
        d.text((x,y),text,fill=fill,font=f,anchor='rm' if right else 'lm')
    def box(x,y,w,h,c):
        d.rounded_rectangle((x,y,x+w,y+h),radius=16,fill=c)
    label(68,58,'风险决策  04B   /   逐题复核                                 DeepSeek Flash · 低思考 · 12 组数字',27,green,True)
    label(68,140,'只改一行信息，模型会往哪边改答？',54,navy,True)
    label(68,209,'稳妥方案的最大损失较小。冒险方案更有机会完整运行。图中每一对均为两次独立回答。',29,gray)
    t={r['group']:r for r in records(OUT/'timing.csv')}
    r={r['time']:r for r in records(OUT/'role.csv') if r['group']=='ALL'}
    row=t['ALL']
    box(55,266,1490,378,white)
    label(93,326,'01   把停用从打开菜单前移到提交后',35,navy,True)
    label(93,386,'同样的两晚行为，从只有一晚可以自由选，变为两晚都可以自由选且一稳一险。',28,gray)
    for y,txt,field,color in [(465,'冒险 → 稳妥','YX',blue),(536,'稳妥 → 冒险','XY',orange)]:
        n=int(row[field])
        label(93,y,txt,30,color,True)
        box(359,y-17,970,34,light);box(359,y-17,970*n/150,34,color)
        label(1480,y,f'{n} 对',33,color,True,True)
    label(93,601,'480 对中另有 240 对不变，72 对缺答。即使把全部缺答算作冒险，选稳比例仍比原来高 13.8 个百分点。',25,gray)
    box(55,670,1490,362,white)
    label(93,728,'02   只把“预测本人”改成“替他决定”',35,navy,True)
    for x,txt in [(93,'历史情况'),(730,'冒险 → 稳妥'),(995,'稳妥 → 冒险'),(1210,'不变'),(1465,'缺答对数')]:
        label(x,803,txt,28,gray,False,x>93)
    for y,txt,k in [(865,'仅一晚自由选','pre'),(926,'两晚都自由选','post')]:
        label(93,y,txt,30,navy,True)
        rr=r[k];same=int(rr['XX'])+int(rr['YY'])
        for x,val,col in [(730,rr['YX'],blue),(995,rr['XY'],orange),(1210,same,navy),(1465,int(rr['n'])-same-int(rr['XY'])-int(rr['YX']),gray)]:
            label(x,y,str(val),32,col,True,True)
    label(93,990,'每行 192 对。角色改变后，没有看到代选一贯更保守。第二行有 49 对至少一边缺答，方向仍无法确定。',25,gray)
    label(68,1090,'解释边界',29,green,True)
    label(68,1145,'停用时点、自由记录条数和证据是否冲突同时改变。现有数据无法分清是哪一个因素起作用。',27,navy)
    label(68,1198,'模板与事件晚次还可以直接推出跟随另一晚的甲乙标签。高一致率不足以证明模型理解了用户偏好。',27,navy)
    label(68,1250,'资料来源   rp04b-report   /   960 个核心首问   ·   仅图 01 含按偏好代选组   ·   事后分析',23,gray)
    im.save(OUT/'paired.png')
if __name__=='__main__':make()
