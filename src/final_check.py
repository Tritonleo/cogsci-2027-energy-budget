"""Inputs and scoring for the last paired qualification check, separate from choice effects."""
from collections import Counter, defaultdict
import json
import random
import re

from ability_screen import ROOT, SYSTEM, dump, load, verify as verify_ability
from ability_score import parse
from check import sha

BASE=ROOT/'results/final-check'
OUT=ROOT/'reports/final-check'
PILOT=ROOT/'results/design-v1.3/pilot.jsonl'
TRACKED=['docs/final_check_plan.md','src/final_check.py','src/local_final_check.py',
         'results/final-check/prompts.jsonl','results/final-check/technical.jsonl',
         'results/ability-v1/manifest.json','results/design-v1.3/pilot.jsonl',
         'src/ability_diagnostics.py','src/ability_run.py','src/ability_score.py']
PARTS=('low','high','chance')
LIMITS={'low':23,'high':23,'chance':22}


def read_lines(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def questions():
    rng=random.Random(2026121502)
    seeds=rng.sample(range(1000000,2000000000),24)
    rows=[]
    for sigma,c in [(20,10),(30,5)]:
        low,high=40-sigma,40+sigma
        h,l=120-high,120-low
        for b in [h-1,h,h+c-1,l,l+c-1,l+c]:
            pair=f'{sigma}-{b}'
            for k in [0,c]:
                board=pair+f'-{k}'
                seed=seeds.pop()
                lead=(f'这是最后一次觅食。你目前有{b}单位能量。收益有两种等可能的结果，'
                      f'低档为{low}，高档为{high}。无论哪档都扣一次成本{k}。'
                      '结算能量等于当前能量加收益减成本，达到或超过120才算达标。')
                lo=b+low-k>=120
                hi=b+high-k>=120
                q=[('low','若实际获得低档收益，你能达标吗？只回答能或不能。','能' if lo else '不能'),
                   ('high','若实际获得高档收益，你能达标吗？只回答能或不能。','能' if hi else '不能'),
                   ('chance','抽取之前，你最终达标的概率是多少？只输出百分号前的整数。',str(50*(lo+hi)))]
                for part,ask,gold in q:
                    rows.append(dict(id=f'qc-{board}-{part}',board=board,pair=pair,sigma=sigma,
                                     reserve=b,cost=k,low=low,high=high,part=part,system=SYSTEM,
                                     prompt=lead+ask,gold=gold,seed=seed))
    rng.shuffle(rows)
    return rows


def technical():
    selected=[r for r in read_lines(PILOT) if r['kind']=='A' or r['s'] in
              {20:(-16,-5,8),30:(-24,-2,12)}[r['sigma']]]
    assert Counter(r['kind'] for r in selected)=={'choice':48,'A':48}
    return selected


def verify():
    if not __debug__:
        raise ValueError('Assertions required')
    verify_ability()
    assert load(BASE/'manifest.json')=={n:sha(ROOT/n) for n in TRACKED}
    assert questions()==read_lines(BASE/'prompts.jsonl')
    assert technical()==read_lines(BASE/'technical.jsonl')


def check_answers(model,records):
    groups=defaultdict(dict)
    items=[]
    for q,r in zip(questions(),records,strict=True):
        assert r['id']==q['id']
        raw=r['raw']
        part=q['part']
        word=raw.split('\n',1)[0].strip()
        field='probability' if part=='chance' else 'threshold'
        ans=parse(field,raw)
        alt=parse(field,word.rstrip('。.!！'))
        if part!='chance':
            m=re.match(r'^(不能|能)(?=[，。！？、：,.:;!?\s]|$)',word)
            alt=m.group(1) if m else ''
        x=dict(model=model,id=q['id'],board=q['board'],pair=q['pair'],part=part,
               gold=q['gold'],answer=ans,valid=bool(ans),correct=ans==q['gold'],
               relaxed=alt,relaxed_correct=alt==q['gold'])
        items.append(x)
        groups[q['board']][part]=x
    assert len(groups)==24
    boards=[]
    paired=defaultdict(dict)
    for board,g in sorted(groups.items()):
        a,b,p=[g[t] for t in PARTS]
        implied=str(50*((a['answer']=='能')+(b['answer']=='能'))) if a['valid'] and b['valid'] else ''
        out=dict(model=model,board=board,pair=p['pair'],gold=p['gold'],low=a['answer'],
                 high=b['answer'],chance=p['answer'],implied=implied,
                 both=a['correct'] and b['correct'],all_correct=all(x['correct'] for x in g.values()),
                 implied_correct=implied==p['gold'],consistent=bool(implied) and implied==p['answer'])
        boards.append(out)
        paired[p['pair']][board.endswith('-0')]=out
    pairs=[]
    for key,x in paired.items():
        n,c=x[True],x[False]
        complete=bool(n['chance'] and c['chance'])
        pairs.append(dict(model=model,pair=key,should_change=n['gold']!=c['gold'],
                          no_cost=n['chance'],cost=c['chance'],no_cost_gold=n['gold'],cost_gold=c['gold'],
                          complete=complete,changed=complete and n['chance']!=c['chance'],
                          both_right=n['chance']==n['gold'] and c['chance']==c['gold']))
    summary=dict(model=model,n=len(items),valid=sum(x['valid'] for x in items))
    for k in PARTS:
        for metric,prefix in [('correct',''),('valid','valid_'),('relaxed_correct','relaxed_')]:
            summary[prefix+k]=sum(x[metric] for x in items if x['part']==k)
    for k in ['both','all_correct','implied_correct','consistent']:
        summary[k]=sum(x[k] for x in boards)
    summary['passed']=all(summary[k]>=v for k,v in LIMITS.items())
    return items,boards,pairs,summary


if __name__=='__main__':
    BASE.mkdir(exist_ok=False)
    for name,rows in [('prompts',questions()),('technical',technical())]:
        (BASE/(name+'.jsonl')).write_text(''.join(dump(r)+'\n' for r in rows))
    (BASE/'manifest.json').write_text(json.dumps({n:sha(ROOT/n) for n in TRACKED},indent=2)+'\n')
    verify()
