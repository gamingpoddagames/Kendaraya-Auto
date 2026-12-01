import os,re,unicodedata
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import requests
from daily_reflections import items
from astrology_education import LESSONS

ALIASES=[
["මේෂ","මෙෂ","mesha","mesha lagna","aries"],
["වෘෂභ","වෘෂබ","වෘශභ","wrushaba","vrushabha","taurus"],
["මිථුන","මිතුන","mithuna","mithuna","gemini"],
["කටක","kataka","kataka lagna","cancer"],
["සිංහ","සින්හ","sinha","singha","leo"],
["කන්‍යා","කන්යා","kanya","virgo"],
["තුලා","thula","tula","libra"],
["වෘශ්චික","වෘෂ්චික","wrushchika","vrushchika","scorpio"],
["ධනු","දනු","dhanu","danu","sagittarius"],
["මකර","makara","capricorn"],
["කුම්භ","කුම්බ","kumbha","kumba","aquarius"],
["මීන","මින","meena","mina","pisces"]]
TOPICS=[
(("ආදර","විවාහ","love","marriage","adare","vivaha"),"ආදරය"),
(("රැකියා","රැකියාව","ව්‍යාපාර","business","job","career","rakiya"),"රැකියාව හා ව්‍යාපාර"),
(("මුදල්","සල්ලි","money","salli","finance"),"මුදල්"),
(("පවුල","නිවස","family","pawula"),"පවුල"),
(("සෞඛ්‍ය","සෞඛ්ය","health","සනීප"),"සෞඛ්‍ය හා මනස"),
(("අධ්‍යාපන","education","exam"),"අධ්‍යාපනය හා ගනුදෙනු"),
(("ලොතරැයි","lottery","lotharai"),"ලොතරැයි වාසනා අංක"),
(("අංක","number","anka"),"සුබ අංක"),
(("වර්ණ","පාට","color","colour","pata"),"වාසනාවන්ත වර්ණය"),
(("වේලාව","වෙලාව","time","welawa"),"වාසිදායක වෙලාව")]
LESSON_KEYS=[(("ලග්නය කියන්නේ","what is lagna"),0),(("ධන යෝග","ධනයෝග","dhana yoga"),1),(("ග්‍රහ අපල","graha apala"),2),(("නැකත","නැකත්","nakath"),3),(("හතරවැනි භාව","4th house"),4),(("හත්වැනි භාව","7th house"),5),(("ගෝචරය කියන්නේ","ජන්ම කේන්දරය","transit"),6)]
def normalize(t):return unicodedata.normalize("NFC",t).casefold()
def matched(t,a):
    if a.isascii():return bool(re.search(r"(?<![a-z])"+re.escape(a)+r"(?![a-z])",t))
    return a in t
def signs(t):return [i for i,aliases in enumerate(ALIASES) if any(matched(t,a) for a in aliases)]
PERSONAL=("මගේ කේන්දර","මගේ හඳහන","මගේ අනාගත","මගේ ලග්නය දන්නේ","පුද්ගලික","පෞද්ගලික","ජන්ම පත්‍ර","මං ගැන","මම ගැන","මා ගැන","මගේ විස්තර","mage kendare","mage hadahana","mage gana","man gana","personal reading","birth chart","personal horoscope")
def personal(t):return any(matched(t,k) for k in PERSONAL)
PRIVATE_REPLY="ඔබට ගැළපෙන සාම්ප්‍රදායික ජන්ම කේන්දර විස්තරයක් සඳහා https://m.me/1483976658129355 හරහා Message එකක් එවන්න. කැමති නම් උපන් දිනය, නිවැරදි උපන් වේලාව (පෙ.ව./ප.ව.), උපන් නගරය සහ දැනගැනීමට අවශ්‍ය කරුණ පෞද්ගලිකව සඳහන් කරන්න. නම, හැඳුනුම්පත් අංකය, දුරකථන අංකය හෝ ලිපිනය අවශ්‍ය නැත. පොදු comments වල උපන් තොරතුරු පළ නොකරන්න."
def answer(message,parent,daily):
    t=normalize(message)
    if not t.strip():return None
    if personal(t): return PRIVATE_REPLY
    # Do not solicit or echo private birth details or provide personal medical predictions.
    if re.search(r"\b(?:19|20)\d{2}[-/.]\d{1,2}[-/.]\d{1,2}\b",t):
        return PRIVATE_REPLY
    own=signs(t)
    topics=[label for words,label in TOPICS if any(matched(t,x) for x in words)]
    general=any(matched(t,x) for x in ("පලාපල","පලපල","ලග්න","lagna","lagana","palapala","horoscope"))
    if not own:
        for keys,j in LESSON_KEYS:
            if any(matched(t,k) for k in keys):return LESSONS[j][1]
    if not own and (topics or general):
        own=signs(normalize(parent))
    if len(own)!=1:
        return "ඔබට දැනගැනීමට අවශ්‍ය ලග්නය සඳහන් කරන්න." if general or topics or own else None
    sign,full=daily[own[0]]
    lines=full.splitlines()
    selected=[line for line in lines if any(line.startswith(label) for label in topics)]
    if not selected:selected=lines
    if any("ලොතරැයි" in line or "වාසිදායක වෙලාව" in line or "සුබ අංක" in line for line in selected):
        note="වාසනා අංක සහ වේලාව සංකේතාත්මකයි; ලොතරැයි දිනුම් අනාවැකි නොවේ."
        if note not in selected:selected.append(note)
    return sign+" ලග්නය — අද දවස\n"+"\n".join(selected)
def main():
    page=os.environ["FB_PAGE_ID"].strip()
    token=os.environ["FB_PAGE_ACCESS_TOKEN"].strip()
    s=requests.Session()
    s.headers["Authorization"]="Bearer "+token
    base="https://graph.facebook.com/v25.0/"
    def call(method,path,**kw):
        try:r=s.request(method,base+path,timeout=45,**kw)
        except requests.RequestException:raise RuntimeError("Facebook network request failed")
        if not r.ok:
            try:code=r.json().get("error",{}).get("code","unknown")
            except ValueError:code="unknown"
            raise RuntimeError(f"Facebook HTTP {r.status_code}, code {code}")
        return r.json()
    def pages(path,params,max_pages=10):
        after=None
        for _ in range(max_pages):
            query=dict(params)
            if after:query["after"]=after
            data=call("GET",path,params=query)
            yield from data.get("data",[])
            paging=data.get("paging",{})
            if not paging.get("next"):return
            nxt=paging.get("cursors",{}).get("after")
            if not nxt or nxt==after:raise RuntimeError("Incomplete pagination")
            after=nxt
        raise RuntimeError("Pagination limit reached")
    if call("GET","me",params={"fields":"id"}).get("id")!=page:raise RuntimeError("Wrong page")
    now=datetime.now(ZoneInfo("Asia/Colombo"))
    daily={i:(sign,full) for i,_,sign,_,full in items(now.date().isoformat())}
    cutoff=int((now-timedelta(days=7)).timestamp())
    count=0
    stats={"posts":0,"comments":0,"page_comments":0,"missing_author":0,"unmatched":0,"already_replied":0}
    for post in pages(page+"/posts",{"fields":"id,message","since":cutoff,"limit":50},5):
        if count>=20:break
        stats["posts"]+=1
        for comment in pages(post["id"]+"/comments",{"fields":"id,message,from,created_time","filter":"toplevel","limit":50},5):
            if count>=20:break
            stats["comments"]+=1
            author=comment.get("from",{}).get("id")
            if author==page:
                stats["page_comments"]+=1
                continue
            if not author: stats["missing_author"]+=1
            # Meta can omit user identity; never require a user ID to answer a public question.
            original=comment.get("message","")
            if original.startswith("කේන්දරය පිළිතුර:"):continue
            msg=answer(comment.get("message",""),post.get("message",""),daily)
            if not msg:
                stats["unmatched"]+=1
                continue
            if not author and not (personal(normalize(original)) or msg==PRIVATE_REPLY or signs(normalize(original)) or any(matched(normalize(original),k) for words,_ in TOPICS for k in words) or any(matched(normalize(original),k) for words,_ in LESSON_KEYS for k in words)):
                continue
            replied=False
            for reply in pages(comment["id"]+"/comments",{"fields":"id,from,message","limit":50},5):
                if reply.get("from",{}).get("id")==page or reply.get("message","").startswith("කේන්දරය පිළිතුර:") or reply.get("message","")==msg:
                    replied=True;break
            if replied:
                stats["already_replied"]+=1
                continue
            result=call("POST",comment["id"]+"/comments",data={"message":"කේන්දරය පිළිතුර:\n"+msg})
            if not result.get("id"):raise RuntimeError("Missing reply ID")
            count+=1
            print("Reply submitted:",result["id"])
    print("Scan counters:",stats)
    print("Replies submitted:",count)
if __name__=="__main__":main()
