"""Only the final message is eligible for the post-hoc format audit. Never export hidden fields."""
from pathlib import Path
from protocol import verify,wire
import csv,re,sys,json
def extract(root,out):
    qs,rows=verify()
    manifest=root.parent/'archive-qmatch.sha256'
    for l in manifest.read_text().splitlines():
        h,p=l.split('  ')
        assert wire.sha((root.parent/p).read_bytes())==h
    a={r['ticket']:r for r in wire.read(root/'answers.jsonl')}
    assert set(a)=={x['ticket'] for x in rows}
    final=[]
    for r in rows:
        x=a[r['ticket']]
        assert x['finish']=='stop'
        msg=x['answer']
        assert not re.search(r'sk-|https?://|@|[0-9]{9}|gen-[0-9]+|</?[a-z]|BEGIN .*KEY|^[=+@-]',msg.strip(),re.I)
        assert all(word=='vs' for word in re.findall('[a-zA-Z]+',msg))
        final.append(dict(ticket=x['ticket'],final=msg))
    with (out/'final.jsonl').open('x',encoding='utf-8') as f:
        for r in final:f.write(json.dumps(r,ensure_ascii=False)+'\n')
if __name__=='__main__':extract(Path(sys.argv[1]),Path(sys.argv[2]))
