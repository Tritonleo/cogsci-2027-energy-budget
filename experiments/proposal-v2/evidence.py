"""Offline audit. Run with a directory containing the four public OSF files, no API key."""
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / 'results'
RAW = {
    'Wyszynski_Diederich_2021_DATA.csv': 'c954eb04021afd6bf5ea83f831ae8f9036b0470addc1531938582f577a86f016',
    'Wyszynski_Diederich_2021_MATERIALS.csv': '81e171f282794640e323e068e652e679a79732dffca35fd384ddc2b5e2d08c00',
    'data_main.csv': '621dfe8c624751222adc71c03b747c76a98e672a2ef83ac53d0713b4533de6e1',
    'analysis_main.R': '6e09320829a0f9d33581efdfceb39bfebca5622dd2d4cf0cb078428d2f23a676',
}


def indexed(path):
    rows = [json.loads(s) for s in path.read_text(encoding='utf8').splitlines()]
    out = {r['id']: r for r in rows}
    assert len(rows) == len(out)
    return out


def historical():
    # Parse the Chinese text. Ignore stored labels, expected answers and original scorers.
    previous, seen, results = {}, set(), {}
    for batch, folder, questions, answers in [
        ('A', 'formal-v1.4/formal-01', 'schedule', 'attempts'),
        ('B', 'formal-v14-01', 'materials', 'responses'),
        ('Caraco', 'caraco-01', 'tasks', 'flash-low/responses')]:
        q = indexed(DATA / folder / (questions + '.jsonl'))
        a = indexed(DATA / folder / (answers + '.jsonl'))
        assert q.keys() == a.keys() and len(a) == (112 if batch == 'Caraco' else 2256)
        diff, score, texts = [], Counter(), set()
        for key, row in q.items():
            prompt = row['prompt']
            r = a[key]
            assert r['served'] == 'deepseek-flash' and r['status'] == 200 and r['finish'] == 'stop'
            assert r['response_hash'] not in seen
            seen.add(r['response_hash'])
            answer = r['raw'].strip()
            if batch == 'Caraco' and row['task'] != 'choice':
                continue
            numbers = [int(n) for n in re.findall(r'\d+', prompt.replace('50%', ''))]
            if '名义收益' in prompt:
                b, g, c, t = numbers
                score['calibration'] += 1
                score['calibration_match'] += answer == ('能' if b+g-c >= t else '不能')
                continue
            if batch == 'Caraco':
                b, t = numbers[-2:]
                c = 0
            else:
                b, t, *_, c = numbers
            choices = re.findall(r'([甲乙])[点处][：]?([^。]+)', prompt)
            success = {}
            for label, text in choices:
                gains = [int(n) for n in re.findall(r'获得(\d+)', text)]
                assert len(gains) in (1, 2) and text.count('50%') == (2 if len(gains) == 2 else 0)
                success[label] = mean(b + g - c >= t for g in gains)
            assert len(success) == 2 and answer in success and set(success.values()) in ({.5, 0}, {.5, 1})
            texts.add(prompt)
            score['choices'] += 1
            score['match'] += success[answer] == max(success.values())
            score['explicit_cue'] += '请根据结算后能否达标作出选择' in prompt
            if batch == 'A':
                previous[key] = prompt, answer
            if batch == 'B':
                assert previous[key][0] == prompt
                if answer != previous[key][1]:
                    diff.append(key)
        results[batch] = {**score, 'distinct_choices': len(texts)}
        if batch == 'B':
            results['changed_AB'] = diff
    return results


def human(directory):
    import numpy as np
    for name, expected in RAW.items():
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Unverified input ' + name)

    def read(name, delimiter=';'):
        with (directory / name).open(encoding='utf-8-sig', newline='') as stream:
            return list(csv.DictReader(stream, delimiter=delimiter))

    wd, stimuli, replication, script = RAW
    data = read(wd)
    mats = {r['#TrialNR']: r for r in read(stimuli)}
    assert len(mats) == 624 and len(data) == len({(r['Subject'], r['Trial_index']) for r in data}) == 16848
    valid, catch, absent, time_diff = [], 0, 0, 0
    for r in data:
        m = mats[r['Trial_index']]
        assert int(r['Amount']) == -int(m['Amount']) and r['Frame'] == m['GainLoss']
        assert r['block'] == m['BlockNr'] and (r['Catchtrial?']=='1') == (m['Catchtrial?']!='9999')
        if r['Catchtrial?'] == '1':
            catch += 1
            continue
        assert int(r['Probability']) == round(100 * float(m['prob2winGamble']))
        assert abs(float(m['SureGain']) - int(m['Amount'])*float(m['prob2winGamble'])) < 1e-6
        assert abs(float(m['SureGain']) - float(m['SureLoss']) - int(m['Amount'])) < 1e-6
        time_diff += r['TP'] != m['TimePressure']
        if r['Response'] == '9999':
            absent += 1
            continue
        assert r['Response'] in ('0','1')
        valid.append(r)
    counts = {}
    for need in ['all','1','2','3']:
        d = {}
        for f, word in [('1','keep'),('0','lose')]:
            y = [int(r['Response']) for r in valid if (need == 'all' or need == r['Need']) and r['Frame']==f]
            d[word] = [sum(y), len(y)]
        d['loss_minus_gain_pp'] = round(100*(d['lose'][0]/d['lose'][1]-d['keep'][0]/d['keep'][1]),4)
        counts[need] = d

    subjects = sorted({r['Subject'] for r in data})
    grid = sorted({(abs(int(r['Amount'])), int(r['Probability'])) for r in valid})
    assert len(grid) == 48 and len(subjects) == 27
    cells = defaultdict(list)
    for r in valid:
        cells[abs(int(r['Amount'])),int(r['Probability']),int(r['Need']),int(r['Frame']),int(r['TP'])].append(r)
    assert len(cells) == 576 and min(map(len,cells.values())) >= 23
    with (HERE/'wd_cells.csv').open('w',encoding='utf8',newline='') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow(['amount','percent','threshold','frame','seconds','risk_count','valid_count'])
        for (a,p,n,f,t), v in sorted(cells.items()):
            w.writerow([a,p,[0,2800,3600][n-1],['loss','gain'][f],t,sum(int(r['Response']) for r in v),len(v)])

    # Collapse 1s and 3s within participant and cell, then average participants equally.
    y = np.full((27,48,3,2,2),np.nan)
    for (a,p,n,f,t),v in cells.items():
        for r in v:
            key=(subjects.index(r['Subject']),grid.index((a,p)),n-1,f,t//2)
            assert np.isnan(y[key])
            y[key]=int(r['Response'])
    observed = np.isfinite(y).sum(axis=4)
    per = np.nansum(y,axis=4) / np.where(observed,observed,np.nan)
    # Subject bootstrap, conditioning on this fixed set of offers. No imputation.
    def contrasts(g):
        frame=(g[...,0]-g[...,1]).mean(axis=-2)
        need=(g[...,2,:]-g[...,1,:]).mean(axis=(-1,-2))
        return np.stack([frame[...,0],frame[...,1],frame[...,2],need,frame[...,2]-frame[...,1]],axis=-1)
    rng=np.random.default_rng(20261215)
    x=contrasts(np.nanmean(per,axis=0))
    samples=np.vstack([contrasts(np.nanmean(per[rng.integers(0,27,(100,27))],axis=1)) for _ in range(100)])
    assert np.isfinite(samples).all()
    effects = dict(zip(['frame0','frame2800','frame3600','need3600-2800','interaction3600-2800'],
                       (np.vstack([x,np.quantile(samples,[.025,.975],axis=0)]).T*100).round(3).tolist()))
    # Read exclusion criteria from the public script. The CSV calls Q11 "consent".
    exclude = re.findall(r'!ResponseId == "([^"]+)"',(directory / script).read_text())
    assert len(exclude) == 3
    groups = defaultdict(list)
    for r in read(replication, ','):
        if r['Status']=='2' or r['ResponseId'] in exclude or int(r['Progress'])<=90 or r['consent']!='1':
            continue
        f = r['frame']
        need = int(r['need_'+f])
        high = (need if f=='pos' else 600-need)>200
        assert r['choice_'+f] in ('1','2')
        groups[('high' if high else 'low')+'_'+f].append(int(r['choice_'+f])==2)
    return {'WD':{'participants':len(subjects),'rows':len(data),'catch_removed':catch,'missing_test':absent,
                  'valid':len(valid),'test_TP_metadata_differences':time_diff,'cell_n_min':min(map(len,cells.values())),
                  'raw':counts,'matched_pp_95_subject_bootstrap':effects},
            'replication_2026':{k:[sum(group),len(group)] for k,group in sorted(groups.items())}}


if __name__=='__main__':
    out={'legacy':historical(),**human(Path(sys.argv[1]))}
    (HERE/'audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(out)
