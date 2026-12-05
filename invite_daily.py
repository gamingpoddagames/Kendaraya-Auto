import os,sys,json
from pathlib import Path
from urllib.parse import urlparse
from datetime import datetime
from zoneinfo import ZoneInfo
import requests
from sponsored_link import with_ad

COPY=[
("ඔබේ ලග්නය ගැන දිනපතා දැනගන්න","ලග්න දොළහේ දෛනික ගෝචර විස්තර, ආදරය, රැකියාව, මුදල් හා පවුල් ජීවිතය ගැන ලග්න විස්තර සඳහා කේන්දරය සමඟ එක්වන්න. ඔබේ ලග්නය කුමක්ද?"),
("ඔබේම කේන්දරය ගැන දැනගන්න කැමතිද?","ආදරය, විවාහය, රැකියාව හෝ ජීවිතයේ වෙනත් කරුණක් ගැන ජන්ම කේන්දර විස්තරයක් ඉල්ලන්න. මගේ කේන්දරය කියලා Comment කරන්න. උපන් දිනය, නිවැරදි උපන් වේලාව සහ උපන් නගරය පොදු Comment එකක නොදමා Messenger හරහා පෞද්ගලිකව ලබාදෙන්න: https://m.me/1483976658129355 ."),
("හෙට දවසේ ලග්න විස්තර මඟහැරගන්න එපා","කේන්දරය පිටුව Follow කර දිනපතා ලග්න විස්තර සහ ජ්‍යොතිෂ දැනුම ලබාගන්න. මේ ගැන උනන්දුවක් ඇති මිතුරන්ටත් පිටුව හඳුන්වා දෙන්න.")]
TAGS="#කේන්දරය #ලග්නපලාපල #ජ්‍යොතිෂය #ජ්‍යොතිෂදැනුම #දිනපතාලග්නපලාපල #Kendaraya #SinhalaAstrology #SriLanka #Horoscope @highlight"
def main():
    now=datetime.now(ZoneInfo("Asia/Colombo"))
    slot=int(os.environ.get("INVITE_SLOT") or (0 if now.hour<11 else 1 if now.hour<17 else 2))
    if slot not in range(3): raise SystemExit("Invalid slot")
    page=os.environ["FB_PAGE_ID"].strip()
    token=os.environ["FB_PAGE_ACCESS_TOKEN"].strip()
    s=requests.Session()
    s.headers["Authorization"]="Bearer "+token
    base="https://graph.facebook.com/v25.0/"
    def call(method,path,**kw):
        r=s.request(method,base+path,timeout=60,**kw)
        if not r.ok:
            try: code=r.json().get("error",{}).get("code","unknown")
            except ValueError: code="unknown"
            raise SystemExit(f"Facebook HTTP {r.status_code}, code {code}")
        return r.json()
    if call("GET","me",params={"fields":"id"}).get("id")!=page: raise SystemExit("Wrong page")
    title,body=COPY[slot]
    message=f"{title}\n\n{body}\n\nකේන්දරය පිටුව Follow කරන්න.\n{now.date().isoformat()}\n\n{TAGS}"
    base_message=message
    message=with_ad(message)
    if slot==1:
        from render_media import card,encode_silent
        folder=Path("output/personal-invitation")
        folder.mkdir(parents=True,exist_ok=True)
        day=now.date().isoformat()
        card(4,"ඔබේම කේන්දරය ගැන දැනගන්න කැමතිද?\nමගේ කේන්දරය කියලා අදහසක් දක්වන්න.\nඋපන් තොරතුරු පෞද්ගලික පණිවිඩයකින් පමණක් එවන්න.",day,1350,folder/"post.jpg",True)
        frames=[]
        for j,(i,words) in enumerate([(0,"ඔබේම කේන්දරය ගැන දැනගන්න කැමතිද?"),(6,"ආදරය, විවාහය සහ රැකියාව\nකේන්දර විස්තරයක් ඉල්ලන්න."),(11,"මගේ කේන්දරය කියලා අදහසක් දක්වන්න.\nඋපන් දිනය, වේලාව සහ නගරය පෞද්ගලික පණිවිඩයකින් පමණක් එවන්න."),(4,"දිනපතා කේන්දරය සමඟ එක්වන්න.")]):
            frame=folder/f"scene-{j}.jpg"
            card(i,words,day,1920,frame,True)
            frames.append((frame,6))
        encode_silent(frames,folder)
        # Check each format separately so a text invitation does not suppress the image/reel.
        for kind in ("image","reel"):
            marker="කේන්දරය | "+("ආරාධනා ඡායාරූපය" if kind=="image" else "ආරාධනා වීඩියෝව")+" | "+day
            # Keep legacy marker for duplicate detection only; never publish it.\n            headline = title if kind == "image" else "ඔබේ ජන්ම කේන්දරය ගැන තව දැනගනිමු"\n            caption = message if kind == "image" else message.replace(title, headline, 1)\n            caption_prefix = caption.split("\n\n", 1)[0] + "\n\n"
            cursor=None
            found=False
            while True:
                params={"fields":"id,message","limit":100,"since":int(now.replace(hour=0,minute=0,second=0,microsecond=0).timestamp())}
                if cursor:params["after"]=cursor
                data=call("GET",page+"/posts",params=params)
                if any(marker in (x.get("message") or "") or (x.get("message") or "").startswith(caption_prefix) for x in data.get("data",[])):
                    found=True
                    break
                paging=data.get("paging",{})
                if not paging.get("next"):break
                nxt=paging.get("cursors",{}).get("after")
                if not nxt or nxt==cursor:raise SystemExit("Duplicate check incomplete")
                cursor=nxt
            if found:
                print("Invitation already visible:",kind)
                continue
            if kind=="image":
                with (folder/"post.jpg").open("rb") as file:
                    result=call("POST",page+"/photos",data={"caption":caption,"published":"true"},files={"source":file})
                if not result.get("id"):raise SystemExit("Missing photo ID")
                print("Invitation image submitted:",result.get("post_id",result["id"]))
            else:
                obj=call("POST",page+"/video_reels",data={"upload_phase":"start"})
                url=obj["upload_url"]
                if urlparse(url).hostname!="rupload.facebook.com":raise SystemExit("Unexpected upload host")
                with (folder/"reel.mp4").open("rb") as file:
                    r=requests.post(url,headers={"Authorization":"OAuth "+token,"offset":"0","file_size":str((folder/"reel.mp4").stat().st_size),"Content-Type":"application/octet-stream"},data=file,timeout=180)
                if not r.ok:raise SystemExit("Reel upload HTTP "+str(r.status_code))
                result=call("POST",page+"/video_reels",data={"upload_phase":"finish","video_id":obj["video_id"],"video_state":"PUBLISHED","description":caption})
                if not result.get("success"):raise SystemExit("Reel finish not accepted")
                print("Invitation reel submitted:",obj["video_id"])
        return
    after=None
    midnight=now.replace(hour=0,minute=0,second=0,microsecond=0)
    while True:
        params={"fields":"id,message","limit":100,"since":int(midnight.timestamp())}
        if after: params["after"]=after
        data=call("GET",page+"/posts",params=params)
        if any(x.get("message","") in (base_message,message) or x.get("message","").startswith(base_message+"\n\n") for x in data.get("data",[])):
            print("Invitation already published");return
        paging=data.get("paging",{})
        if not paging.get("next"):break
        nxt=paging.get("cursors",{}).get("after")
        if not nxt or nxt==after:raise SystemExit("Duplicate check incomplete")
        after=nxt
    result=call("POST",page+"/feed",data={"message":message})
    if not result.get("id"):raise SystemExit("Missing publication ID")
    print("Invitation submitted:",result["id"])
if __name__=="__main__":main()
