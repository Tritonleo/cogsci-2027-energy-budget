import urllib.request as u, os,json, getpass,sys,warnings,resource,re
from urllib.error import HTTPError
class NoRedirect(u.HTTPRedirectHandler):
    def redirect_request(self,*a,**k):return None
def connect(key,data=None):
    url="https://api.deepseek.com"+("/models" if data is None else "/chat/completions")
    req=u.Request(url, data=data,headers={"Authorization":"Bearer "+key,"Content-Type":"application/json","Accept":"application/json" if data is None else "text/event-stream"})
    return u.build_opener(NoRedirect).open(req,timeout=35 if data is None else 420)
def authenticate():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    warnings.simplefilter("error",getpass.GetPassWarning)
    key=os.environ.get("DEEPSEEK_API_KEY","").strip()
    if not key:
        if not sys.stdin.isatty():raise SystemExit("Needs protected terminal or DEEPSEEK_API_KEY")
        key=getpass.getpass("Official DeepSeek /models (hidden input): ").strip()
    if not re.fullmatch(r'sk-[A-Za-z0-9_-]{20,150}',key):raise SystemExit("Missing or malformed credential")
    try:
        with connect(key) as r:
            if r.status!=200 or 'deepseek-flash' not in {row['id']for row in json.load(r)['data']}:raise SystemExit("Flash unavailable.")
    except Exception as exc:raise SystemExit("Preflight stopped: "+type(exc).__name__+" "+str(getattr(exc,'code','')))
    print('Official model verified. No chat sent by preflight.',flush=True)
    return key
if __name__=='__main__':authenticate()
