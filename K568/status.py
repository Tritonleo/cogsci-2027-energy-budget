from pathlib import Path
from datetime import datetime,timezone,timedelta
import json,collections
p=Path(__file__).resolve().parent/'private/rp05-k568-01/ledger.jsonl'
def report():
    rows=list(map(json.loads,p.read_text().splitlines()))
    s=[r for r in rows if r['event']=='settle'];n=sum(r['event']=='reserve'for r in rows)
    print(datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds'),n,len(s),'pending',n-len(s),'issues',sum(bool(r['issue']) for r in s),'estimate',sum(r['estimate_e8']for r in s)/1e8,'upper', (sum(r['upper']for r in s)+(n-len(s))*266240)/1e6,rows[-1]['event'],rows[-1].get('error',''),rows[-1].get('stop',''),rows[-1]['time'])
if __name__=='__main__':report()
