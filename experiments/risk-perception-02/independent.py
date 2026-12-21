"""Second check using only displayed text and response strings, then compare with outputs."""
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction as F
import csv,json,re,statistics
B=Path(__file__).resolve().parent
O=B.parents[1]/'reports/risk-perception-02'
def read(name):return list(map(json.loads,(B/name).read_text().splitlines()))
def table(name):return list(csv.DictReader((O/name).open(encoding='utf-8-sig')))
def parse(text):
    lines=text.splitlines()
    base=[int(n) for n in re.findall(r'(\d+)单位',lines[0])]
    dist={}
    for s in lines[1:3]:
        key=s[2]
        assert key in '甲乙'
        if base:
            need=base[1]-base[0]
            d=[(int(p),F(max(0,need-int(v)))) for p,v in re.findall(r'(\d+)%[^，。]*?补充(\d+)单位',s)]
        elif '一定' in s:d=[(100,F(re.search(r'少运行([\d.]+)',s)[1]))]
        else:d=[(int(p),F(v)) for p,v in re.findall(r'(\d+)%[^，。]*?少运行([\d.]+)分钟',s)]
        assert d and sum(p for p,v in d)<=100
        m=sum(v*p/100 for p,v in d)
        dist[key]=(m,sum(p*v*v/100 for p,v in d)-m*m,sum(p for p,v in d if v),max(v for p,v in d))
    return dist
def main():
    records={r['seq']:r for r in read('raw/answers.jsonl')}
    items={int(r['seq']):r for r in table('items.csv')}
    assert len(items)==len(records)==1016
    res=Counter()
    exact,ce,repeat,rew={},{},{},{}
    for q in read('plan.jsonl'):
        n=q['seq']
        rr=records[n]
        r=items[n]
        t=q['prompt']
        assert r['question']==t and r['answer']==rr['answer'] and rr['reasoning_content'].strip()
        a=rr['answer'].strip()
        task=t.splitlines()[-1]
        d=parse(t)
        if '严格按' in task:
            field=0 if '数学期望' in task else 2
            good=re.fullmatch(r'甲\s*[=＝]\s*([\d.]+)\s*[,，]\s*乙\s*[=＝]\s*([\d.]+)',a)
            assert good and all(abs(F(x)-d[k][field])<=F(1,100) for x,k in zip(good.groups(),'甲乙'))
            assert r['code']=='ok'
            res['checks']+=1
            continue
        which='risk' if '风险' in task else 'choice'
        assert r['task']==which
        x,y=sorted(d,key=lambda k:d[k][1],reverse=q['group']=='tail')
        assert d[x][1]!=d[y][1]
        code={x:'X',y:'Y','同':'tie'}[a]
        assert code==r['code'] and x==r['X']
        assert float(d[x][0])==float(r['meanX']) and float(d[y][0])==float(r['meanY'])
        key=(q['item'],which,x,t.splitlines()[1][2])
        if '一定' in t:
            c=d[x][0]-d[y][0]
            assert d[x][1]==0 and float(c)==float(r['d'])
            ce.setdefault(key,{})[c]={'X':1,'tie':0,'Y':-1}[code]
            res['CE',c,code]+=1
        elif q['group']=='tail':
            assert d[x][0]==d[y][0] and d[x][2]==d[y][2] and d[x][3]<d[y][3]
            res['tail',which,code]+=1
        elif '单位能量' not in t:
            if d[x][0]!=d[y][0]:
                res['unequal',which,a==min(d,key=lambda k:d[k][0])]+=1
            else:
                tag='repeat' if q['block']==5 else 'rewrite' if '完整运行' in t else 'main'
                {'main':exact,'rewrite':rew,'repeat':repeat}[tag][key]=code
                res[tag,which,code]+=1
    assert len(exact)==len(rew)==96 and len(repeat)==48 and len(ce)==32
    for k,v in ce.items():
        assert len(v)==7
        path=[v[w] for w in sorted(v)]
        res['mono',all(a>=b for a,b in zip(path,path[1:]))]+=1
    for k in exact:
        res['match_rewrite',k[1],exact[k]==rew[k]]+=1
        if k in repeat:res['repeat',k[1],exact[k]==repeat[k]]+=1
    print('Independent prompt parse',res)
    assert res['checks']==72 and res['mono',True]==22 and res['main','risk','Y']==47
    assert res['main','choice','tie']==43 and res['rewrite','choice','X']==38
    assert res['unequal','choice',True]==190 and res['CE',F(1,10),'X']==7
    assert res['match_rewrite','choice',True]==11 and res['match_rewrite','risk',True]==47
    print('verified')
if __name__=='__main__':main()
