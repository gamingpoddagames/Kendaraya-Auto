import os,sys,json,html,subprocess
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import urlparse
import requests
from daily_reflections import items
from render_media import render, render_all_signs
from astrology_education import lesson

DAY=datetime.now(ZoneInfo("Asia/Colombo")).date().isoformat()
ROOT=Path("published")
ROOT.mkdir(exist_ok=True)
STATE=ROOT/(DAY+".json")
state=json.loads(STATE.read_text()) if STATE.exists() else {}
def checkpoint(key,value):
    state[key]=value
    STATE.write_text(json.dumps(state,ensure_ascii=False,indent=2))
    subprocess.run(["git","add",str(STATE)],check=True)
    subprocess.run(["git","commit","-m","Record publication "+key],check=True)
    for attempt in range(4):
        result=subprocess.run(["git","push"])
        if result.returncode==0: return
        subprocess.run(["git","pull","--rebase","origin","main"],check=True)
    raise RuntimeError("Publication checkpoint push failed")
class APIError(RuntimeError):
    def __init__(self,status,code):
        self.status=status
        self.code=code
        super().__init__(f"API HTTP {status} code {code}")
def request(s,method,url,**kwargs):
    try:
        r=s.request(method,url,timeout=180,**kwargs)
    except requests.RequestException:
        raise RuntimeError("Network request failed; inspect destination before retry")
    if not r.ok:
        try:
            e=r.json().get("error",{})
            code=e.get("code","") if isinstance(e,dict) else e
            print("API HTTP",r.status_code,"code",str(code)[:40])
        except ValueError: print("API HTTP",r.status_code)
        raise APIError(r.status_code,code if "code" in locals() else None)
    return r.json()
def required(name):
    v=os.environ.get(name,"").strip()
    if not v: raise RuntimeError("Missing "+name)
    return v
fb=requests.Session()
token=required("FB_PAGE_ACCESS_TOKEN")
fb.headers["Authorization"]="Bearer "+token
page=required("FB_PAGE_ID")
base="https://graph.facebook.com/v25.0/"
def graph(method,edge,**kw): return request(fb,method,base+edge,**kw)
if graph("GET","me",params={"fields":"id"}).get("id")!=page: raise RuntimeError("Wrong Facebook page")
blog_ready=False
g=requests.Session()
try:
    auth=request(requests.Session(),"POST","https://oauth2.googleapis.com/token",data={"client_id":required("BLOGGER_CLIENT_ID"),"client_secret":required("BLOGGER_CLIENT_SECRET"),"refresh_token":required("BLOGGER_REFRESH_TOKEN"),"grant_type":"refresh_token"})
    g.headers["Authorization"]="Bearer "+auth["access_token"]
    blog="https://www.googleapis.com/blogger/v3/blogs/"+required("BLOGGER_BLOG_ID")
    if urlparse(request(g,"GET",blog)["url"]).hostname!="kendarayasl.blogspot.com": raise RuntimeError("Wrong blog")
    blog_ready=True
except Exception as e:
    print("::warning::Blogger unavailable: "+str(e)+"; Facebook publishing will continue. Renew Blogger OAuth credentials if invalid_grant.")
def once(key,fn):
    if key in state:
        print("Already recorded:",key)
        return
    # Persist an intent before a write; ambiguous outcomes require reconciliation, not duplicate posts.
    checkpoint(key,{"status":"pending"})
    result=fn()
    checkpoint(key,{"status":"submitted","result":result})
def photo(path,caption,published):
    with path.open("rb") as f:
        return graph("POST",page+"/photos",data={"caption":caption,"published":str(published).lower()},files={"source":f})
def story(path):
    obj=photo(path,"",False)
    return graph("POST",page+"/photo_stories",data={"photo_id":obj["id"]})
def reel(path,caption):
    obj=graph("POST",page+"/video_reels",data={"upload_phase":"start"})
    url=obj["upload_url"]
    if urlparse(url).hostname!="rupload.facebook.com": raise RuntimeError("Unexpected upload host")
    with path.open("rb") as f:
        request(requests.Session(),"POST",url,headers={"Authorization":"OAuth "+token,"offset":"0","file_size":str(path.stat().st_size),"Content-Type":"application/octet-stream"},data=f)
    return graph("POST",page+"/video_reels",data={"upload_phase":"finish","video_id":obj["video_id"],"video_state":"PUBLISHED","description":caption})
def blogger(slug,sign,full,existing_id=None):
    title=sign+" ලග්නය | අද දවස | "+DAY if slug!="education" else sign
    art="https://raw.githubusercontent.com/gamingpoddagames/Kendaraya-Auto/main/assets/zodiac-atlas.png"
    # Public original atlas, not a claimed individual forecast illustration.
    body='<div style="text-align:center"><img src="'+art+'" alt="කේන්දරය ලග්න දොළහ" style="max-width:100%;height:auto"/></div>'
    body+="".join("<p>"+html.escape(line)+"</p>" for line in full.splitlines())
    payload={"title":title,"content":body,"labels":[sign,"දෛනික ග්‍රහ ගෝචර"] if slug!="education" else ["ජ්‍යොතිෂ දැනුම"]}
    data=request(g,"PATCH",blog+"/posts/"+str(existing_id),json=payload) if existing_id else request(g,"POST",blog+"/posts",params={"isDraft":"false"},json=payload)
    return {"id":data["id"],"url":data.get("url","")}
for key,value in state.items():
    if value.get("status")=="pending": print("Skipping unresolved publication to avoid duplicate:",key)
errors=[]
daily=list(items(DAY))
for i,slug,sign,short,full in daily:
    caption=sign+" ලග්නය | "+DAY+"\n"+full+"\nඔබේ ලග්නය කුමක්ද? #කේන්දරය @highlight"
    folder=Path("output")/DAY/slug
    try:
        if os.getenv("REFRESH_EXISTING")=="true":
            for kind in ("blog","post"):
                if kind=="blog" and not blog_ready: continue
                old=state.get(slug+"-"+kind,{})
                result=old.get("result",{})
                if old.get("status")!="submitted": continue
                key=slug+"-expanded-v3-"+kind
                if key in state: continue
                try:
                    if kind=="blog" and result.get("id"):
                        once(key,lambda:blogger(slug,sign,full,result["id"]))
                    elif kind=="post" and result.get("post_id"):
                        once(key,lambda:graph("POST",result["post_id"],data={"message":caption}))
                    elif kind=="reel":
                        # Existing reel media and descriptions cannot reliably be edited through this API.
                        print("Existing reel retained:",slug)
                except APIError as e:
                    if kind=="post" and e.status==400 and str(e.code)=="3":
                        checkpoint(key,{"status":"unsupported","reason":"Facebook does not permit this edit"})
                        print("Existing Facebook post edit unsupported; continuing:",slug)
                    else:
                        print("Refresh failed:",slug,kind,str(e))
                        errors.append(slug+"-"+kind)
        if not all(slug+"-"+x in state for x in ("post","story")):
            render(i,short,DAY,folder,full=full,make_reel=False)
        for kind,fn in [
            ("blog",lambda:blogger(slug,sign,full)),
            ("post",lambda:photo(folder/"post.jpg",caption,True)),
            ("story",lambda:story(folder/"story.jpg"))]:
            if kind=="blog" and not blog_ready: continue
            try:
                once(slug+"-"+kind,fn)
            except APIError as e:
                print("Publication failed:",slug,kind,str(e))
                errors.append(slug+"-"+kind)
    except Exception as e:
        print(slug,type(e).__name__,str(e))
        errors.append(slug)
        if isinstance(e,subprocess.CalledProcessError): raise
try:
    key="all-signs-silent-reel-v1"
    if key not in state:
        path=render_all_signs(daily,DAY,Path("output")/DAY/"all-signs")
        caption="අද දින ලග්න 12ම | "+DAY+"\nඔබේ ලග්නය අනුව දෛනික ජ්‍යොතිෂ විස්තර.\n#කේන්දරය #ලග්නපලාපල #ජ්‍යොතිෂය #Kendaraya @highlight"
        once(key,lambda:reel(path,caption))
except Exception as e:
    print("Combined reel:",type(e).__name__,str(e))
    errors.append("all-signs-reel")
    if isinstance(e,subprocess.CalledProcessError): raise
try:
    title,body=lesson(DAY)
    caption=title+"\n\n"+body+"\n#කේන්දරය #ජ්‍යොතිෂදැනුම @highlight"
    if blog_ready:
        try:
            once("education-blog",lambda:blogger("education",title,body))
        except APIError as e:
            print("Education Blogger failed:",str(e))
            errors.append("education-blog")
    once("education-post",lambda:graph("POST",page+"/feed",data={"message":caption}))
except Exception as e:
    print("Education publication:",type(e).__name__,str(e))
    errors.append("education")
if not blog_ready: print("::warning::Blogger publication skipped; Facebook results recorded separately.")
if errors: sys.exit(1)
