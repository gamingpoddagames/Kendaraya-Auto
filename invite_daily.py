import os,sys
from datetime import datetime
from zoneinfo import ZoneInfo
import requests

COPY=[
("ඔබේ ලග්නය ගැන දිනපතා දැනගන්න","ලග්න දොළහේ දෛනික ගෝචර විස්තර, ආදරය, රැකියාව, මුදල් හා පවුල් ජීවිතය ගැන සාම්ප්‍රදායික ජ්‍යොතිෂ කියවීම් සඳහා කේන්දරය සමඟ එක්වන්න. ඔබේ ලග්නය කුමක්ද?"),
("ඔබේම කේන්දරය ගැන දැනගන්න කැමතිද?","ආදරය, විවාහය, රැකියාව හෝ ජීවිතයේ වෙනත් කරුණක් ගැන සාම්ප්‍රදායික ජන්ම කේන්දර විග්‍රහයක් ඉල්ලන්න. මගේ කේන්දරය කියලා Comment කරන්න. උපන් දිනය, නිවැරදි උපන් වේලාව සහ උපන් නගරය පොදු Comment එකක නොදමා Messenger හරහා පෞද්ගලිකව ලබාදෙන්න: https://m.me/1483976658129355 . මෙය නිශ්චිත අනාගත අනාවැකියක් නොවේ."),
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
    after=None
    midnight=now.replace(hour=0,minute=0,second=0,microsecond=0)
    while True:
        params={"fields":"id,message","limit":100,"since":int(midnight.timestamp())}
        if after: params["after"]=after
        data=call("GET",page+"/posts",params=params)
        if any(x.get("message")==message for x in data.get("data",[])):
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
