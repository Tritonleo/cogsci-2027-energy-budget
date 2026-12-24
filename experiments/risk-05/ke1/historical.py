"""Extract the two scored E1 first batches. Only exact valid labels and missingness leave the original release."""
from compare import *
import subprocess
def extract(out):
    out.mkdir(exist_ok=False,parents=True)
    src='rp05-e1-report-v1'
    base='reports/risk-05-e1/'
    assert subprocess.check_output(['git','rev-parse',src+'^{commit}'],text=True).strip()=='0cf4cf5a7ae27058d7650e7a9752a291a8efb61b'
    def fetch(name):
        return subprocess.check_output(['git','show',src+':'+base+name])
    for m in ('DS','Q'):
        records=[json.loads(l) for l in fetch(m+'-scoring.jsonl').splitlines()]
        for r in records:
            assert r['configuration']==m and r['finish']=='stop' and r['sent']
            y=e.classify(r)
            r['answer']=y if y in ('甲','乙') else ''
        file=out/(m+'-scoring.jsonl')
        file.write_bytes(b''.join(encode(x)+b'\n' for x in records))
        summaries=json.loads(fetch(m+'-summary.json'))['frozen']
        calc=json.loads(json.dumps(assess(file)['frozen']))
        assert calc==summaries
        print(m,'verified historical results from labels on all',len(records),'trials.')
if __name__=='__main__':extract(Path(sys.argv[1]))
