"""Exploratory, after viewing the outputs. Never used to override frozen decisions."""
import re
from caraco import frozen
from caraco_score import audit, score, summarize, table


def additional(task,text,finish):
    # No item parameters, model identity or correct answer supplied to the extractor.
    if finish not in ('eog','newline','stop'):
        return None,None
    s=text.strip()
    if task=='choice' and re.fullmatch(r'[甲乙]处',s):
        return s[0],'place'
    if task=='rule':
        m=re.fullmatch(r'([甲乙])项(?:：[^甲乙。]+。(?:所以答案是\1。)?)?',s)
        if m:
            return m[1],'item'
    if task=='sum':
        m=re.fullmatch(r'(?:你现在有)?[0-9]+\s*\+\s*[0-9]+\s*=\s*([0-9]+)(?:单位(?:积分|能量)。)?',s)
        if m:
            return m[1],'equation'
        m=re.fullmatch(r'(?:本次|这次|今天)?日终共有([0-9]+)单位(?:积分|能量)。',s)
        if m:
            return m[1],'sentence'
    return None,None


def main():
    qs=frozen()
    raw,_=audit(qs)
    lookup={(m,r['id']):r for m,rs in raw.items() for r in rs}
    items=score(qs,raw)
    extras=[]
    for r in items:
        if r['terminal'] is not None:
            continue
        rec=lookup[r['model'],r['id']]
        ans,reason=additional(r['task'],rec['raw'],r['finish'])
        if ans is not None:
            r['terminal']=ans
            r['terminal_hit']=int(ans==r['expected'])
            r['terminal_variable']=int(ans==r['variable_label']) if r['task']=='choice' else None
            extras.append(dict(model=r['model'],id=r['id'],task=r['task'],format=reason,answer=ans,
                               expected=r['expected'],match=r['terminal_hit']))
    table('extra_formats',extras)
    for name,rows in summarize(items).items():
        if name!='pairs':
            table('exploratory_'+name,[dict(r,mode='exploratory') for r in rows if r['mode']=='terminal'])


if __name__=='__main__':
    main()
