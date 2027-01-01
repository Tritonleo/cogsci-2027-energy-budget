from pathlib import Path
from datetime import datetime,timezone,timedelta
import json
def report():
    p=Path(__file__).resolve().parent.parent/'private/rp05-k568-02/ledger.jsonl'
    ev=list(map(json.loads,p.read_text().splitlines()))
    s=[e for e in ev if e['event']=='settle'];n=sum(e['event']=='reserve' for e in ev)
    print(datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds'),'follow-up',n,'settled',len(s),'on hold',n-len(s),'issues',sum(bool(e['issue'])for e in s),'cumulative estimate',(851759520+sum(x['estimate_e8'] for x in s))/1e8,'upper',(9597608+sum(x['upper'] for x in s)+(n-len(s))*266240)/1e6,ev[-1]['event'],ev[-1].get('error',''),ev[-1].get('stop',''))
if __name__=='__main__':report()
