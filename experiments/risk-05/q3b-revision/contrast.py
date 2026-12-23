"""Unsent diagnostic variants, generated from all 48 stems without consulting answers."""
from pathlib import Path
from collections import Counter
import json,sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'q3b-review'))
import checks

def draft():
    out=[]
    for x in checks.build():
        if x['kind']!='source':continue
        original=x['text']
        clause='下面每个方案列出的结果机会均等，'
        assert original.count(clause)==1
        without=original.replace(clause,'')
        lines=without.splitlines()
        assert len(lines)==5
        for i,names in [(2,'竹和松'),(3,'梅和兰')]:
            label=lines[i].split('。')[-2]
            assert label.startswith('当次采用了')
            lines[i]=f'第{i-1}次，两个方案是{names}。{label}。'
        simple='\n'.join(lines)
        assert not any(w in simple for w in ['可得到','结果机会均等'])
        for k,q in [('full',original),('remove_probability',without),('remove_numbers',simple),('repeat_full',original)]:
            assert q.splitlines()[-1]==original.splitlines()[-1]
            assert [v[-2] for v in q.splitlines()[2:4]]==[v[-2] for v in original.splitlines()[2:4]]
            out.append(dict(x,kind=k,text=q))
    assert len(out)==192 and len({x['text'] for x in out})==144
    assert set(Counter((x['source'],x['kind']) for x in out).values())=={16}
    return out

if __name__=='__main__':
    blob=''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in draft()).encode()
    print('Offline only, not collected',len(blob.splitlines()),hashlib.sha256(blob).hexdigest())
    if len(sys.argv)==2:
        with Path(sys.argv[1]).open('xb') as f:f.write(blob)
