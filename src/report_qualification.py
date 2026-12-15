"""Recount archived outputs only. No web or model calls."""
from collections import Counter

from check import sha, emit_csv
from deepseek_qualify import FOLDER, MODELS, RATES, SETTINGS, LIMIT, price
from final_check import BASE, OUT, ROOT, read_lines, load, check_answers
from qualification_scoring import local, phases, qualification, tech_score

HIT={MODELS[0]:0.04, MODELS[1]:0.30}


def load_trial():
    paths=phases()
    meta=load(FOLDER/'metadata.json')
    finished=load(FOLDER/'complete.json')
    assert meta['settings']==SETTINGS and meta['manifest']==sha(BASE/'manifest.json')
    assert meta['script']==sha(ROOT/'src/deepseek_qualify.py')
    assert meta['scorer']==sha(ROOT/'src/qualification_scoring.py')
    assert meta['budget_micro_cny']==LIMIT
    assert meta['price_per_million_cny']=={k:list(v) for k,v in RATES.items()}
    for p,s in finished['sha256'].items():
        assert sha(FOLDER/p)==s
    data={}
    for model in MODELS:
        folder=FOLDER/model
        if not folder.exists():
            continue
        data[model]={}
        for task,rows in paths.items():
            p=folder/(task+'.jsonl')
            if not p.exists():
                assert task=='technical'
                continue
            assert str(p.relative_to(FOLDER)) in finished['sha256']
            records=read_lines(p)
            for q,r in zip(rows,records,strict=True):
                assert r['id']==q['id'] and r['phase']==task and r['status']==200
                assert r['requested']==model and 0<=r['output']<=16 and not r['reasoning']
                assert not r.get('unexpected') and 0<=r['cached']<=r['input']
            data[model][task]=records
    total=sum(price(m,r) for m,stages in data.items() for batch in stages.values() for r in batch)
    assert total==finished['estimated_upper_micro_cny'] and total<=LIMIT
    return data


def costs(model,task,rs):
    hit=sum(r['cached'] for r in rs)
    n=sum(r['input'] for r in rs)
    out=sum(r['output'] for r in rs)
    a,b=RATES[model]
    return dict(model=model,phase=task,n=len(rs),served='|'.join(sorted({r['served'] for r in rs})),
                inputs=n,cached=hit,outputs=out,peak_no_cache_cny=round((n*a+out*b)/1e6,8),
                peak_with_cache_cny=round((hit*HIT[model]+(n-hit)*a+out*b)/1e6,8))


def compute():
    checked=[local()]
    tables={name:[] for name in ['check_items','boards','cost_pairs','check_summary',
                'probabilities','eligibility','screen_items','screen_pairs','screen_summary',
                'usage','technical_items','technical_summary']}
    if (FOLDER/'complete.json').exists():
        assert not checked[0][-1]['passed']
        api=load_trial()
        stop=False
        for name,batches in api.items():
            assert not stop
            for phase,records in batches.items():
                tables['usage'].append(costs(name,phase,records))
            passed,_,items,pairs,s=qualification(name,batches['check'],batches['screen'])
            checked.append(check_answers(name,batches['check']))
            tables['screen_items'].extend(items)
            tables['screen_pairs'].extend(pairs)
            tables['screen_summary'].append(s)
            assert passed==('technical' in batches)
            if passed:
                items,accept=tech_score(name,batches['technical'])
                tables['technical_items'].extend(items)
                tables['technical_summary'].append(accept)
                stop=accept['passed']
    for items,boards,pairs,s in checked:
        name=s['model']
        tables['check_items'].extend(items)
        tables['boards'].extend(boards)
        tables['cost_pairs'].extend(pairs)
        tables['check_summary'].append(s)
        for val in ['0','50','100']:
            sub=[b for b in boards if b['gold']==val]
            hist=Counter(b['chance'] for b in sub)
            assert len(sub)==8
            tables['probabilities'].append(dict(model=name,gold=val,n=len(sub),p0=hist['0'],
                p50=hist['50'],p100=hist['100'],other=8-hist['0']-hist['50']-hist['100'],
                inferred_correct=sum(b['implied_correct'] for b in sub)))
        old=(next(row['pass_all'] for row in tables['screen_summary'] if row['size']==name)
             if name in MODELS else False)
        t=next((r['passed'] for r in tables['technical_summary'] if r['model']==name),None)
        tables['eligibility'].append(dict(model=name,check=s['passed'],screen=old,
                   technical='not_run' if t is None else t,eligible=s['passed'] and old and bool(t)))
    return {k:v for k,v in tables.items() if v}


def main():
    tables=compute()
    OUT.mkdir(exist_ok=True)
    for name,rows in tables.items():
        emit_csv(OUT/(name+'.csv'),rows)
        if name in ('check_summary','screen_summary','technical_summary','usage','eligibility'):
            for r in rows:
                print(r)


if __name__=='__main__':
    main()
