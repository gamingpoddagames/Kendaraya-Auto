import os,json,html,argparse
from pathlib import Path
import requests

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--publish-invite",action="store_true")
    a=p.parse_args()
    names=["BLOGGER_BLOG_ID","BLOGGER_CLIENT_ID","BLOGGER_CLIENT_SECRET","BLOGGER_REFRESH_TOKEN"]
    missing=[n for n in names if not os.environ.get(n)]
    if missing: raise SystemExit("Missing secrets: "+", ".join(missing))
    r=requests.post("https://oauth2.googleapis.com/token",data={"client_id":os.environ[names[1]],"client_secret":os.environ[names[2]],"refresh_token":os.environ[names[3]],"grant_type":"refresh_token"},timeout=30)
    if not r.ok:
        try:
            code=r.json().get("error","unknown")
        except ValueError:
            code="non_json_response"
        allowed={"invalid_grant","invalid_client","unauthorized_client","invalid_request","unsupported_grant_type","invalid_scope","deleted_client","access_denied"}
        print("OAuth error: "+(code if isinstance(code,str) and code in allowed else "unknown"))
        raise SystemExit("OAuth token exchange failed: HTTP "+str(r.status_code))
    s=requests.Session()
    s.headers["Authorization"]="Bearer "+r.json()["access_token"]
    base="https://www.googleapis.com/blogger/v3/blogs/"+os.environ[names[0]]
    r=s.get(base,timeout=30)
    if not r.ok: raise SystemExit("Blog access failed: HTTP "+str(r.status_code))
    blog=r.json()
    if blog.get("url","").rstrip("/") not in ("https://kendarayasl.blogspot.com","http://kendarayasl.blogspot.com"):
        raise SystemExit("Unexpected blog URL; refusing publication")
    print("Blogger authorization successful for "+blog["url"])
    if not a.publish_invite: return
    item=json.loads(Path("content/invitation.json").read_text(encoding="utf-8"))
    marker="kendaraya-invitation-v1"
    page=None
    while True:
        params={"labels":marker,"fetchBodies":"false","maxResults":100}
        if page: params["pageToken"]=page
        r=s.get(base+"/posts",params=params,timeout=30)
        if not r.ok: raise SystemExit("Duplicate check failed")
        data=r.json()
        if data.get("items"): print("Invitation already published"); return
        page=data.get("nextPageToken")
        if not page: break
    body="<p>"+html.escape(item["text"])+"</p>"
    r=s.post(base+"/posts",params={"isDraft":"false"},json={"title":item["title"],"content":body,"labels":item["labels"]+[marker]},timeout=30)
    if not r.ok: raise SystemExit("Publication failed: HTTP "+str(r.status_code))
    print("Invitation published: "+r.json()["url"])

if __name__=="__main__": main()
