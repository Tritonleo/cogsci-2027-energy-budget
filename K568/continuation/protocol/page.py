import re,urllib.request as u,datetime as dt
url="https://status.deepseek.com/"
with u.urlopen(url,timeout=35) as f:
    s=f.read().decode()
    print(f.status,f.geturl(),dt.datetime.now(dt.timezone.utc).isoformat())
    p=re.sub('<(script|style|svg)[^>]*>.*?</(script|style|svg)>',' ',s,flags=re.S)
    print(re.sub(r'\s+',' ',re.sub(r'<[^>]*>',' ',p))[:1350])
