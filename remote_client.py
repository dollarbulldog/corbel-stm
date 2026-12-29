"""Fixed HTTPS endpoint client. Credentials stay on the Streamlit server."""
import json
import urllib.request
import urllib.error
from urllib.parse import urlsplit

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs): return None

def execute(url,token,form,options,mode,timeout=300):
    u=urlsplit(url)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in ("","/"):
        raise ValueError("The remote backend must be a configured HTTPS origin.")
    if not isinstance(token,str) or len(token)<32:
        raise ValueError("Backend authorization not configured.")
    req=urllib.request.Request(url.rstrip("/")+"/calculate",
        data=json.dumps(dict(form=form,options=options,mode=mode),allow_nan=False).encode(),
        headers={"Content-Type":"application/json","Authorization":"Bearer "+token},method="POST")
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=timeout) as res:
            payload=res.read(16*1024*1024+1)
            if len(payload)>16*1024*1024: raise RuntimeError("Backend response too large.")
            return json.loads(payload)
    except urllib.error.HTTPError as e:
        if e.code==409: raise RuntimeError("MATLAB is busy; please try again shortly.") from e
        if e.code in (401,403): raise RuntimeError("Backend access configuration rejected.") from e
        if e.code==422: raise RuntimeError("Calculation inputs were rejected.") from e
        raise RuntimeError(f"Calculation backend returned HTTP {e.code}.") from e
    except urllib.error.URLError as e:
        raise RuntimeError("Windows calculation backend is unavailable.") from e
