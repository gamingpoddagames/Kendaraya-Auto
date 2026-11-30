import argparse,json,os
from pathlib import Path
import requests

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--publish-invite",action="store_true")
    a=p.parse_args()
    page=os.getenv("FB_PAGE_ID","").strip()
    token=os.getenv("FB_PAGE_ACCESS_TOKEN","").strip()
    if not page.isdigit() or not token:
        raise SystemExit("Missing or invalid FB_PAGE_ID or FB_PAGE_ACCESS_TOKEN")
    base="https://graph.facebook.com/v25.0/"
    s=requests.Session()
    s.headers["Authorization"]="Bearer "+token
    def call(method,path,**kwargs):
        try:
            r=s.request(method,base+path,timeout=60,**kwargs)
        except requests.RequestException:
            raise SystemExit("Facebook network request failed")
        if not r.ok:
            try:
                e=r.json().get("error",{})
                code=e.get("code")
                sub=e.get("error_subcode")
                print("Graph API HTTP",r.status_code,"code",code if isinstance(code,int) else "unknown","subcode",sub if isinstance(sub,int) else "none")
            except ValueError:
                print("Graph API HTTP",r.status_code)
            raise SystemExit(1)
        return r.json()
    profile=call("GET","me",params={"fields":"id,name"})
    if profile.get("id")!=page:
        raise SystemExit("Token does not identify configured Facebook Page")
    print("Facebook Page authentication successful:",profile.get("name",""))
    if not a.publish_invite: return
    item=json.loads(Path("content/invitation.json").read_text(encoding="utf-8"))
    message=item["title"]+"\n\n"+item["text"]
    cursor=None
    while True:
        params={"fields":"id,message","limit":100}
        if cursor: params["after"]=cursor
        data=call("GET",page+"/posts",params=params)
        if any(x.get("message")==message for x in data.get("data",[])):
            print("Invitation already published")
            return
        paging=data.get("paging",{})
        if not paging.get("next"): break
        new=paging.get("cursors",{}).get("after")
        if not new or new==cursor: raise SystemExit("Duplicate check incomplete")
        cursor=new
    result=call("POST",page+"/feed",data={"message":message})
    print("Invitation published:",result.get("id",""))

if __name__=="__main__": main()
