"""Exercise the private HTML reader offline. Node with a tiny DOM stub checks all navigation states."""
from pathlib import Path
from zipfile import ZipFile
from analysis import OUT,audit
import json,re,subprocess

def verify_page(page,rs):
    data=page.split('application/json">')[1].split('</script>')[0]
    assert not re.search('sk-[a-zA-Z0-9_-]{12,}|github_pat_[a-zA-Z0-9_]{15,}',page)
    records=json.loads(data)
    for r,s in zip(records,rs,strict=True):
        assert r['prompt']==s['prompt'] and r['trace']==s['a'].get('reasoning_content','') and r['reply']==(s['a'].get('answer','') or '—') and r['seq']==s['seq']
        assert r['system']==s['system'] and r['status']==s['status']
    script=page.split('<script>')[1].split('</script>')[0]
    # Only the reader code runs. Model strings stay in the data passed through stdin.
    harness="""
const assert=require('node:assert');
class Element {
 constructor(){this.textContent='';this.value='';this.dataset={};this.children=[]}
 append(x){this.children.push(x)}
 add(x){this.append(x)}
 replaceChildren(...args){this.children=args}
 insertRow(){let z=new Element();this.append(z);return z}
 insertCell(){return this.insertRow()}
}
const Option=Element;
const objects={};
const document={getElementById:n=>(objects[n]??=new Element()),createElement:n=>new Element(),addEventListener:()=>{}};
document.getElementById('records').textContent=require('fs').readFileSync(0,'utf-8');
"""+script+"""
for (let n=1;n<=1456;n++){
    show(n);
    const z=rows[n-1],tab=$('pairs').children[0].children;
    assert.equal(tab.length,z.module==='check'?3:z.family==='A'?9:5);
    assert.equal($('trace').textContent,z.trace)
    assert.equal($('prompt').textContent,z.prompt)
    assert(tab.slice(1).some(r=>r.children.slice(1).some(c=>c.children[0].dataset.id===(z.repeat_of||n))))
}
$('kind').value='repeat';update();assert.equal($('results').children.length,145);
console.log('Reader navigation passed for all records')
"""
    subprocess.run(['node','-e',harness],input=data,text=True,check=True)

if __name__=='__main__':
    with ZipFile(OUT/'04E.zip') as f:
        assert f.testzip() is None
        verify_page(f.read('04E.html').decode(),audit()[0])
