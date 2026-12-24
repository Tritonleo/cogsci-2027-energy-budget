"""Render the four prespecified cells as a descriptive cross-batch comparison."""
from pathlib import Path
import json
import sys

cells=json.loads(Path(sys.argv[1]).read_text())['profiles']['free_D']['cells']
svg=['<svg width="1000" height="522" viewBox="0 0 1000 522" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc">',
     '<title id="title">两家官方配置在同一题上，有多少次选了同一方案？</title>',
     '<desc id="desc">本人自选历史下，作废 C 版 58/64 次相同，R 版 29/63。只记录 C 版 61/64，R 版 59/64。</desc>',
     '<rect width="1000" height="522" fill="#faf9f4"/>',
     '<g font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif">']


def label(x,y,s,sz=17,color='#243d3d',weight=400,anchor='start'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{weight}" text-anchor="{anchor}" fill="{color}">{s}</text>')


def box(x,y,w,h,color):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{min(5,h//2)}" fill="{color}"/>')


label(35,48,'同一道题，两家模型有多少次替当事人选了同一项？',29,weight=700)
label(35,82,'本人自选历史  ·  DeepSeek Flash 与 Kimi K3.1 Pro  ·  32 个数字组，每组两种历史',18)
for i in range(5):
    x=244+i*145
    label(x,132,f'{i*25}%',15,'#5e7772',anchor='middle')
    box(x,145,1,248,'#d7dfda')
for i,(k,title) in enumerate([('FC','作废  ·  排序一致'),('FR','作废  ·  排序冲突'),
                              ('MC','只记录  ·  C 版'),('MR','只记录  ·  R 版')]):
    c=cells[k]
    n,m=c['same'],c['valid']
    y=154+55*i+(24 if i>=2 else 0)
    color='#a74717' if i==1 else '#166e66' if i==0 else '#58747e'
    label(35,y+23,title,19,color,600 if i<2 else 400)
    box(244,y,580*n/m,30,color)
    label(847,y+23,f'{n}/{m}   {100*n/m:.0f}%',18,color,700)
box(35,420,930,1,'#cbd6d1')
label(35,454,'作废时，C 版更易达线的方案结算后也更稳，R 版恰好相反。只记录时，两版都保留未达线的收获。',16)
label(35,488,'每行按双方有效首答计算，作废 R 版有一题缺失。跨批事后分析，不能把同一组的两道题当作两组。',16)
Path(sys.argv[2]).write_text('\n'.join(svg+['</g></svg>'])+'\n',encoding='utf8')
