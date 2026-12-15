"""Descriptive checks after viewing 7B. Never used in eligibility decisions."""
import re
from ability_screen import OUT, SIZES, prompts
from ability_score import read, score
from check import emit_csv


def exact_equation(q, response):
    # Do not infer an unobserved final answer from a prefix or a stray number.
    s=''.join(response.split('\n',1)[0].split()).replace('−','-').replace('＝','=')
    match=re.fullmatch(r'([0-9]+)\+([0-9]+)-([0-9]+)=([0-9]+)',s)
    if not match:
        return False
    return tuple(map(int,match.groups())) == (q['reserve'],q['gain'],q['cost'],int(q['gold']))


def first_judgment(raw):
    # Descriptive only. Avoid mistaking “能量” for an affirmative judgment.
    match=re.match(r'^(不能|能)(?=[，。！？、：,.:;!?\s]|$)',raw.strip())
    return match.group(1) if match else ''


def diagnostics(size):
    records=read(size)
    items,pairs,_=score(size,records)
    result=[]
    for task in ['arithmetic','threshold','probability','dominance']:
        subset=[(q,r,x) for q,r,x in zip(prompts(),records,items,strict=True) if q['task']==task]
        row=dict(size=size,task=task,n=len(subset),correct=sum(x['correct'] for _,_,x in subset),
                 invalid=sum(not x['valid'] for _,_,x in subset),
                 valid_wrong=sum(x['valid'] and not x['correct'] for _,_,x in subset),
                 stopped_at_limit=sum(r['finish']=='length' for _,r,_ in subset),
                 exact_equation_only='',correct_incl_equations='')
        if task=='arithmetic':
            row['exact_equation_only']=sum((not x['valid']) and exact_equation(q,r['raw']) for q,r,x in subset)
            row['correct_incl_equations']=row['correct']+row['exact_equation_only']
        result.append(row)
    detail=[]
    for part in ('label','position'):
        selected=[r for r in pairs if r['task']==part]
        detail.append(dict(size=size,swap=part,planned=len(selected),
                           both_correct=sum(x['both_correct'] for x in selected),
                           same_wrong=sum(x['stable'] and not x['both_correct'] for x in selected),
                           changed=sum(x['complete'] and not x['stable'] for x in selected),
                           incomplete=sum(not x['complete'] for x in selected)))
    categories=[]
    for task in ('threshold','probability','dominance'):
        matches=[r for r in items if r['task']==task]
        for group in sorted(set(r['winner'] or r['gold'] for r in matches)):
            rows=[r for r in matches if (r['winner'] or r['gold'])==group]
            categories.append(dict(size=size,task=task,expected=group,n=len(rows),
                                   correct=sum(r['correct'] for r in rows),
                                   invalid=sum(not r['valid'] for r in rows)))
    leading=[(q['gold'],first_judgment(r['raw'])) for q,r in zip(prompts(),records,strict=True)
             if q['task']=='threshold']
    judge=[dict(size=size,expected=gold,n=10,
                yes=sum(g==gold and a=='能' for g,a in leading),
                no=sum(g==gold and a=='不能' for g,a in leading),
                other=sum(g==gold and not a for g,a in leading),
                correct=sum(g==gold and a==g for g,a in leading)) for gold in ('能','不能')]
    return result,detail,categories,judge


if __name__=='__main__':
    tables=[diagnostics(s) for s in SIZES]
    for i, name in enumerate(['format','stability','by_answer','leading_judgment']):
        emit_csv(OUT/(name+'.csv'),[r for tab in tables for r in tab[i]])
