import urllib.request as u, re, json, datetime as dt,concurrent.futures
def query(page):
    try:
        with u.urlopen('https://status.deepseek.com/api/v2/'+page+'.json',timeout=18)as f:
            s=json.load(f)
            print(page,f.status,s.get('page',{}).get('updated_at'))
            if page=='summary':
                print(s.get('status'),[(z['name'],z['status']) for z in s.get('components',[])])
            elif page=='incidents':print([(z['name'],z['status'],z.get('resolved_at'))for z in s.get('incidents',[])[:3]])
    except Exception as e:print(page,type(e).__name__,str(e)[:80])
def pricing():
    try:
        with u.urlopen('https://api-docs.deepseek.com/zh-cn/quick_start/pricing/',timeout=20)as f:
            s=f.read().decode();t=re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',s));t=t[t.index('模型 deepseek-flash'):]
            print(f.status,t[:852])
    except Exception as e:print('pricing',type(e).__name__)
if __name__=='__main__':
    print(dt.datetime.now(dt.timezone.utc).isoformat())
    with concurrent.futures.ThreadPoolExecutor(3)as p:
        p.submit(query,'summary');p.submit(query,'incidents');p.submit(pricing)
