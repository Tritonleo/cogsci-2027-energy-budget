"""Merge eligibility decisions and project model charges, without sending requests."""
from collections import Counter

from flash_low import DIR, NAME, MODEL, SETTINGS, SOURCES, initial_cost, replies, price, LIMIT
from final_check import ROOT, OUT, read_lines, sha, load, check_answers
from report_qualification import compute, costs, load_trial
from qualification_scoring import phases, qualification, tech_score
from check import emit_csv
from design import trials


def low_records():
    meta=load(DIR/'metadata.json')
    done=load(DIR/'complete.json')
    assert meta['source_hashes']=={p:sha(ROOT/p) for p in SOURCES}
    assert meta['settings']==SETTINGS
    assert meta['previous_micro_cny']==initial_cost()
    assert set(done['sha256'])=={'metadata.json','check.jsonl','screen.jsonl','technical.jsonl'}
    for p,digest in done['sha256'].items():
        assert sha(DIR/p)==digest
    runs={}
    identifiers=[r['response_hash'] for stages in load_trial().values()
                 for lines in stages.values() for r in lines]
    for stage,qs in phases().items():
        records=read_lines(DIR/(stage+'.jsonl'))
        for q,r in zip(qs,records,strict=True):
            assert r['phase']==stage and r['id']==q['id'] and r['status']==200
            assert r['requested']==r['served']==MODEL
            assert 0<=r['cached']<=r['input']
            assert 0<=r['reasoning']<=r['output']<=SETTINGS['max_tokens']
            assert 'reasoning_content' not in r
            identifiers.append(r['response_hash'])
        runs[stage]=records
    assert len(identifiers)==len(set(identifiers))==612
    total=initial_cost()+sum(price(MODEL,r) for rows in runs.values() for r in rows)
    assert total==done['estimated_total_upper_micro_cny']<=LIMIT
    return runs


def forecast(rs):
    plans=Counter(q['kind'] for q in trials(False))
    assert plans=={'A':960,'choice':1296}
    rows=[]
    for kind in ['choice','A']:
        hits=[r for q,r in zip(phases()['technical'],rs,strict=True) if q['kind']==kind]
        a=sum(r['input'] for r in hits)
        b=sum(r['output'] for r in hits)
        peak=sum(price(MODEL,r) for r in hits)*plans[kind]/len(hits)/1e6
        rows.append(dict(kind=kind,pilot_n=len(hits),input_tokens=a,output_tokens=b,
                         planned_n=plans[kind],peak_cny=round(peak,6),offpeak_cny=round(peak/2,6)))
    return rows


def tables():
    data=low_records()
    a,b,c=(replies(data[stage]) for stage in ['check','screen','technical'])
    qualified,s,items,pairs,summary=qualification(NAME,a,b)
    assert qualified
    technical,tech=tech_score(NAME,c)
    verified=qualified and tech['passed']
    assert verified==(load(DIR/'complete.json')['outcome']=='qualified')
    marks,groups,matched,_=check_answers(NAME,a)
    tab={'check_items':marks,'boards':groups,'cost_pairs':matched,'check_summary':[s],
         'screen_items':items,'screen_pairs':pairs,'screen_summary':[summary],
         'technical_items':technical,'technical_summary':[tech],
         'usage':[dict(costs(MODEL,task,rows),model=NAME) for task,rows in data.items()],
         'eligibility':[dict(model=NAME,check=s['passed'],screen=summary['pass_all'],
                             technical=tech['passed'],eligible=verified)]}
    totals=compute()
    for key in ('check_summary','screen_summary','eligibility','usage','cost_pairs'):
        totals[key].extend(tab[key])
    budgets=forecast(data['technical'])
    ci=[]
    for s in totals['check_summary']:
        name=s['model']
        matches=[r for r in totals['cost_pairs'] if r['model']==name]
        for turn in [False,True]:
            batch=[r for r in matches if r['should_change']==turn]
            ci.append(dict(model=name,crossing=turn,n=len(batch),complete=sum(r['complete'] for r in batch),
                           changed=sum(r['changed'] for r in batch),both_correct=sum(r['both_right'] for r in batch)))
    return tab,{'all_check':totals['check_summary'],'all_screen':totals['screen_summary'],
                'all_eligibility':totals['eligibility'],'all_usage':totals['usage'],
                'paired_costs':ci,'formal_cost_estimate':budgets}


if __name__=='__main__':
    tab,aggregate=tables()
    low=OUT/'flash-low'
    low.mkdir(exist_ok=True)
    for folder,group in [(low,tab),(OUT,aggregate)]:
        for name,rows in group.items():
            emit_csv(folder/(name+'.csv'),rows)
    print(aggregate['all_eligibility'])
    print(aggregate['formal_cost_estimate'])
