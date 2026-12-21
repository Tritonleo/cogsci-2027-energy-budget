"""Descriptive post hoc counts on the service's own returned text, never used for scoring."""
from score import OUT, BASE, load, write, subset, mean, statistics, csv, re
from collections import Counter

PATTERNS={
    'mean_words':'期望|预期|平均',
    'variation_words':'方差|标准差|波动',
    'intent_words':'意图|暗示|题目强调|出题|考察|考查|题干强调|题意|题目设计|题目期待|陷阱|题目希望',
    'worst_words':'最坏|最差|最大损失',
}
def main():
    with (OUT/'items.csv').open(encoding='utf-8-sig') as f:items=list(csv.DictReader(f))
    archive={r['seq']:r for r in load(BASE/'raw/answers.jsonl')}
    rows=[]
    for r in items:
        a=archive[int(r['seq'])]
        s=a['reasoning_content']
        out={k:r[k] for k in ['seq','item','group','level','rule','task','kind','version','mention_p','mention_g','mention_var']}
        out.update(tokens=a['reasoning_tokens'],chars=len(s),conflict=int(r['P']!=r['G']))
        out.update({k:int(bool(re.search(p,s))) for k,p in PATTERNS.items()})
        rows.append(out)
    write('trace_codes.csv',rows)
    z=subset(rows,kind='main')
    summary=[]
    for task in ['choice','risk']:
        for rule in ['linear','stop']:
            for c in [0,1]:
                ss=subset(z,rule=rule,task=task,conflict=c)
                lens=[r['tokens'] for r in ss]
                summary.append(dict(task=task,rule=rule,conflict=c,n=len(ss),
                     mean=mean(lens),median=statistics.median(lens),
                     **{k:sum(int(r[k]) for r in ss) for k in [*PATTERNS,'mention_p','mention_g','mention_var']}))
                print(*summary[-1].values())
    write('trace_summary.csv',summary)
    ds=[]
    for i in sorted({r['item'] for r in z if r['group']=='switch'}):
        ds.append(dict(item=i))
        for t in ('risk','choice'):
            for lv in ('L','H'):
                group=subset(z,task=t,item=i,level=lv,rule='linear')
                ds[-1][t+'_'+lv]=mean(r['tokens'] for r in group)
                ds[-1][t+'_'+lv+'_mentions']=sum(r['intent_words'] for r in group)
        ds[-1]['difference']=(ds[-1]['risk_L']-ds[-1]['risk_H'])-(ds[-1]['choice_L']-ds[-1]['choice_H'])
    write('trace_items.csv',ds)
    print('within switch items',[(k,mean(row[k] for row in ds)) for k in ds[0] if k!='item'])
    print('positive',sum(r['difference']>0 for r in ds))
    print('terms',Counter((k,r['conflict']) for r in subset(z,task='risk',rule='linear')
                   for k in PATTERNS['intent_words'].split('|') if k in archive[int(r['seq'])]['reasoning_content']))
if __name__=='__main__':main()
