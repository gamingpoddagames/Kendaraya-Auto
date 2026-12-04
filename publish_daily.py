import os,sys,json,html,subprocess,smtplib,ssl,re
from email.message import EmailMessage
from email.utils import make_msgid
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import urlparse
import requests
from daily_reflections import items
from render_media import render, render_all_signs
from astrology_education import lesson
from sponsored_link import with_ad, direct_link, LABEL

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
blog_api=None
blog_base=""
try:
    oauth_names=("BLOGGER_BLOG_ID","BLOGGER_CLIENT_ID","BLOGGER_CLIENT_SECRET","BLOGGER_REFRESH_TOKEN")
    if all(os.getenv(n,"").strip() for n in oauth_names):
        auth=requests.post("https://oauth2.googleapis.com/token",data={"client_id":required(oauth_names[1]),"client_secret":required(oauth_names[2]),"refresh_token":required(oauth_names[3]),"grant_type":"refresh_token"},timeout=30)
        if not auth.ok: raise RuntimeError("Blogger OAuth HTTP "+str(auth.status_code))
        candidate=requests.Session()
        candidate.headers["Authorization"]="Bearer "+auth.json()["access_token"]
        blog_base="https://www.googleapis.com/blogger/v3/blogs/"+required(oauth_names[0])
        check=candidate.get(blog_base,timeout=30)
        if not check.ok: raise RuntimeError("Blogger access HTTP "+str(check.status_code))
        if check.json().get("url","").rstrip("/") not in ("https://kendarayasl.blogspot.com","http://kendarayasl.blogspot.com"):
            raise RuntimeError("Unexpected Blogger destination")
        blog_api=candidate
        blog_ready=True
        print("Blogger OAuth transport authenticated")
except Exception as e:
    print("::warning::Blogger OAuth unavailable ("+type(e).__name__+"); checking email transport")
mail_sender=mail_target=mail_password=""
try:
    if blog_api is None:
        mail_sender=required("GMAIL_ADDRESS")
        mail_target=required("BLOGGER_POST_EMAIL")
        mail_password=required("GMAIL_APP_PASSWORD").replace(" ","")
        if not re.fullmatch(r"[^@\s]+@blogger\.com",mail_target,re.I):
            raise RuntimeError("Invalid Blogger posting address")
        if not re.fullmatch(r"[^@\s]+@gmail\.com",mail_sender,re.I):
            raise RuntimeError("Invalid Gmail sender address")
        with smtplib.SMTP_SSL("smtp.gmail.com",465,context=ssl.create_default_context(),timeout=30) as smtp:
            smtp.login(mail_sender,mail_password)
        blog_ready=True
        print("Blogger mail transport authenticated")
except Exception as e:
    print("::warning::Blogger email authentication unavailable ("+type(e).__name__+"); Facebook continues")
def once(key,fn):
    if key in state:
        print("Already recorded:",key)
        return
    # Persist an intent before a write; ambiguous outcomes require reconciliation, not duplicate posts.
    checkpoint(key,{"status":"pending"})
    result=fn()
    checkpoint(key,{"status":"submitted","result":result})
def photo(path,caption,published):
    if published: caption=with_ad(caption)
    with path.open("rb") as f:
        return graph("POST",page+"/photos",data={"caption":caption,"published":str(published).lower()},files={"source":f})
def story(path):
    obj=photo(path,"",False)
    return graph("POST",page+"/photo_stories",data={"photo_id":obj["id"]})
def reel(path,caption):
    caption=with_ad(caption)
    obj=graph("POST",page+"/video_reels",data={"upload_phase":"start"})
    url=obj["upload_url"]
    if urlparse(url).hostname!="rupload.facebook.com": raise RuntimeError("Unexpected upload host")
    with path.open("rb") as f:
        request(requests.Session(),"POST",url,headers={"Authorization":"OAuth "+token,"offset":"0","file_size":str(path.stat().st_size),"Content-Type":"application/octet-stream"},data=f)
    return graph("POST",page+"/video_reels",data={"upload_phase":"finish","video_id":obj["video_id"],"video_state":"PUBLISHED","description":caption})
def sponsored_html():
    return '<p>'+html.escape(LABEL)+' <a href="'+html.escape(direct_link(),quote=True)+'" rel="sponsored nofollow noopener">Adsterra</a></p>'
def blogger(slug,sign,full,existing_id=None):
    if existing_id: raise RuntimeError("Mail posting cannot edit existing Blogger articles")
    title=sign+" ලග්නය | අද දවස | "+DAY if slug!="education" else sign+" | "+DAY
    if blog_api is not None:
        # An API publication is never retried via email after an ambiguous write.
        marker="kendaraya-"+DAY+"-"+slug
        if slug=="education":
            import hashlib
            marker+="-"+hashlib.sha256(sign.encode("utf-8")).hexdigest()[:12]
        check=blog_api.get(blog_base+"/posts",params={"labels":marker,"fetchBodies":"false","maxResults":10},timeout=30)
        if not check.ok: raise RuntimeError("Blogger duplicate check HTTP "+str(check.status_code))
        existing=check.json().get("items",[])
        if existing: return {"transport":"api","id":existing[0]["id"],"url":existing[0].get("url","")}
        body="".join("<p>"+html.escape(line)+"</p>" for line in full.splitlines())
        body+=sponsored_html()
        result=request(blog_api,"POST",blog_base+"/posts",params={"isDraft":"false"},json={"title":title,"content":body,"labels":[marker,"කේන්දරය"]})
        return {"transport":"api","id":result["id"],"url":result.get("url","")}
    msg=EmailMessage()
    msg["From"]=mail_sender
    msg["To"]=mail_target
    msg["Subject"]=title
    msg["Message-ID"]=make_msgid(domain="gmail.com")
    msg.set_content(with_ad(full))
    art="https://raw.githubusercontent.com/gamingpoddagames/Kendaraya-Auto/main/assets/zodiac-atlas.png"
    body='<p><img src="'+art+'" alt="කේන්දරය" style="max-width:100%;height:auto"></p>'
    body+="".join("<p>"+html.escape(line)+"</p>" for line in full.splitlines())
    msg.add_alternative(body+sponsored_html(),subtype="html")
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com",465,context=ssl.create_default_context(),timeout=45) as smtp:
            smtp.login(mail_sender,mail_password)
            refused=smtp.send_message(msg)
            if refused: raise RuntimeError("Blogger recipient refused")
    except Exception as e:
        raise RuntimeError("Blogger email submission failed: "+type(e).__name__) from None
    print("Blogger email accepted:",slug)
    return {"transport":"email","delivery":"smtp_accepted","title":title}
for key,value in state.items():
    if value.get("status")=="pending": print("Skipping unresolved publication to avoid duplicate:",key)
errors=[]
daily=list(items(DAY))
if os.getenv("PUBLISH_NEW_METHOD_SAMPLE")=="true":
    i,slug,sign,short,full=daily[0]
    folder=Path("output")/DAY/"new-method-sample"
    key="house-lords-sample-post-v2"
    if key not in state:
        render(i,short,DAY,folder,full=full,make_reel=False)
        caption=sign+" ලග්නය | "+DAY+"\n"+full+"\nඔබේ ලග්නය Comment කරන්න. #කේන්දරය #ලග්නපලාපල #ජ්‍යොතිෂය @highlight"
        once(key,lambda:photo(folder/"post.jpg",caption,True))
    key="house-lords-all-signs-reel-v2"
    if key not in state:
        path=render_all_signs(daily,DAY,Path("output")/DAY/"new-method-all-signs")
        caption="අද දින ලග්න 12ම | "+DAY+"\nලග්නාධිපති හා භාවාධිපති ගෝචර අනුව අද දවසේ විස්තර.\n#කේන්දරය #ලග්නපලාපල #ජ්‍යොතිෂය @highlight"
        once(key,lambda:reel(path,caption))
    sys.exit(0)
for i,slug,sign,short,full in daily:
    caption=sign+" ලග්නය | "+DAY+"\n"+full+"\nඔබේ ලග්නය කුමක්ද? #කේන්දරය @highlight"
    folder=Path("output")/DAY/slug
    try:
        if os.getenv("REFRESH_EXISTING")=="true":
            for kind in ("post",):
                old=state.get(slug+"-"+kind,{})
                result=old.get("result",{})
                if old.get("status")!="submitted": continue
                key=slug+"-expanded-v3-"+kind
                if key in state: continue
                try:
                    if kind=="blog" and result.get("id"):
                        once(key,lambda:blogger(slug,sign,full,result["id"]))
                    elif kind=="post" and result.get("post_id"):
                        once(key,lambda:graph("POST",result["post_id"],data={"message":with_ad(caption)}))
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
            except (APIError,RuntimeError) as e:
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
        except (APIError,RuntimeError) as e:
            print("Education Blogger failed:",str(e))
            errors.append("education-blog")
    once("education-post",lambda:graph("POST",page+"/feed",data={"message":with_ad(caption)}))
except Exception as e:
    print("Education publication:",type(e).__name__,str(e))
    errors.append("education")
if not blog_ready: print("::warning::Blogger publication skipped; Facebook results recorded separately.")

try:
    from astrology import positions
    from daily_reflections import SIGNS
    p=positions(DAY)
    nakshatras="අස්විද බෙරණ කැති රෙහෙණ මුවසිරස අද පුනාවස පුෂ අස්ලිස මා පුවපල් උත්‍රපල් හත සිත සා විසා අනුර දෙට මුල පුවසල උත්‍රසල සුවණ දෙනට සියාවස පුවපුටුප උත්‍රපුටුප රේවතී".split()
    moon=p["චන්ද්‍ර"]
    nak=nakshatras[int(moon*27/360)]
    placements=", ".join(n+" "+SIGNS[int(v//30)]+" "+format(v%30,".1f")+"°" for n,v in p.items())
    from datetime import timedelta
    # Traditional sign-based conjunction and opposition, ranked by degree distance.
    # Forecasts are dated hypotheses, not assertions that an event has happened.
    def angular_distance(a,b):
        return abs((a-b+180)%360-180)
    def nearest_aspect(anchor, others):
        candidates=[]
        for other in others:
            separation=(int(p[other]//30)-int(p[anchor]//30))%12
            if separation in (0,6):
                angle=0 if separation==0 else 180
                candidates.append((abs(angular_distance(p[anchor],p[other])-angle),other,angle))
        return min(candidates) if candidates else None
    names=("රවි","කුජ","බුධ","ගුරු","ශුක්‍ර","ශනි")
    local_events={
        "රවි":"රාජ්‍ය ආයතනයක සේවා සැපයීමේ නව ක්‍රමවේදයක් නිල වශයෙන් ප්‍රකාශයට පත්වීමට ඉඩ ඇත.",
        "කුජ":"පොදු ක්‍රීඩා තරගාවලියකට අදාළ නව දින නියමයක් ප්‍රකාශයට පත්වීමට ඉඩ ඇත.",
        "බුධ":"අධ්‍යාපන ආයතනයක විභාග හෝ පාඨමාලා සඳහා නව කාලසටහනක් ප්‍රකාශයට පත්වීමට ඉඩ ඇත.",
        "ගුරු":"ශිෂ්‍යත්ව හෝ වෘත්තීය පුහුණු වැඩසටහනකට නව අයදුම්පත් කැඳවීමක් ප්‍රකාශයට පත්වීමට ඉඩ ඇත.",
        "ශුක්‍ර":"ජාතික මට්ටමේ කලා හෝ සංස්කෘතික උත්සවයක වැඩසටහන් කාලසටහනක් ප්‍රකාශයට පත්වීමට ඉඩ ඇත.",
        "ශනි":"රාජ්‍ය ආයතනයක් මහජන සේවාවකට අදාළ නව කාර්ය පටිපාටියක් හෝ සේවා වේලාවක් නිල වශයෙන් ප්‍රකාශයට පත් කිරීමට ඉඩ ඇත."
    }
    global_events={
        "රවි":"රටවල් දෙකක් අතර නිල රාජ්‍ය මට්ටමේ සහයෝගිතා හමුවක් ප්‍රකාශයට පත්වීමට ඉඩ ඇත.",
        "කුජ":"ජාත්‍යන්තර ක්‍රීඩා තරගාවලියක තරග කාලසටහනක් වෙනස් කිරීමට ඉඩ ඇත.",
        "බුධ":"ජාත්‍යන්තර තාක්ෂණික හෝ අධ්‍යාපන හවුල්කාරිත්වයක් නිල වශයෙන් ප්‍රකාශයට පත්වීමට ඉඩ ඇත.",
        "ගුරු":"රටවල් දෙකක් අතර අධ්‍යාපන හෝ පර්යේෂණ සහයෝගිතා ගිවිසුමක් ප්‍රකාශයට පත්වීමට ඉඩ ඇත.",
        "ශුක්‍ර":"ජාත්‍යන්තර කලා හෝ සංස්කෘතික උත්සවයක නව වැඩසටහනක් ප්‍රකාශයට පත්වීමට ඉඩ ඇත.",
        "ශනි":"ජාත්‍යන්තර ආයතනයක් සිය ක්‍රියාකාරී කාලසටහනක් සංශෝධනය කිරීමට ඉඩ ඇත."
    }
    def reason(anchor,aspect):
        orb,other,angle=aspect
        label="එකම රාශියේ පිහිටීම" if angle==0 else "සප්තම රාශි සම්බන්ධය"
        return anchor+" හා "+other+" — "+label+" (අංශක පරතරය "+format(orb,".1f")+"°)."
    local=nearest_aspect("චන්ද්‍ර",names)
    world_candidates=[]
    for i,anchor in enumerate(names):
        aspect=nearest_aspect(anchor,names[i+1:])
        if aspect:
            world_candidates.append((aspect[0],anchor,aspect))
    world=min(world_candidates) if world_candidates else None
    deadline=(datetime.fromisoformat(DAY)+timedelta(days=7)).date().isoformat()
    title="ශ්‍රී ලංකාව සහ ලෝකය | දෛනික ජ්‍යොතිෂ අනාවැකි"
    body=DAY+" | පෙ.ව. 6.00\nචන්ද්‍ර නැකත: "+nak+"\n"+placements+"\n\n"
    sections=[]
    if local:
        sections.append("ශ්‍රී ලංකාව\nග්‍රහ පදනම: "+reason("චන්ද්‍ර",local)+"\nඅනාවැකිය: "+local_events[local[1]])
    if world:
        _,anchor,aspect=world
        sections.append("ලෝකය\nග්‍රහ පදනම: "+reason(anchor,aspect)+"\nඅනාවැකිය: "+global_events[aspect[1]])
    if not sections:
        print("No conjunction or opposition by sign; world forecast skipped.")
    else:
        body+="\n\n".join(sections)+"\n\nඅනාවැකි කාලසීමාව: "+DAY+" සිට "+deadline+" දක්වා.\nපරීක්ෂාව: මෙම කාලය තුළ අදාළ නිල නිවේදනයක් පළවී තිබේද යන්න සසඳන්න."

    if sections:
        once("world-transit-post-v1",lambda:graph("POST",page+"/feed",data={"message":with_ad(title+"\n\n"+body+"\n#කේන්දරය #ග්‍රහගෝචර")}))
        if blog_ready:
            once("world-transit-blog-v1",lambda:blogger("education",title,body))
except Exception as e:
    print("World transit:",type(e).__name__,str(e))
    errors.append("world-transit")


# Daily meteorological bulletin: independent of astrological predictions.
def official_weather(day):
    from datetime import timedelta
    from urllib.parse import urljoin
    import shutil
    import tempfile
    listing="https://www.dmc.gov.lk/index.php?Itemid=274&lang=en&limit=25&option=com_dmcreports&report_type_id=2&view=reports"
    if not shutil.which("pdftotext"):
        raise RuntimeError("pdftotext not installed")
    session=requests.Session()
    response=session.get(listing,timeout=20)
    response.raise_for_status()
    expected=datetime.fromisoformat(day)
    dates={day,(expected-timedelta(days=1)).date().isoformat()}
    candidates=[]
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>",response.text,re.I|re.S):
        cells=[html.unescape(re.sub(r"<[^>]+>"," ",x)).strip() for x in re.findall(r"<td\b[^>]*>(.*?)</td>",row,re.I|re.S)]
        if len(cells)<3 or cells[1] not in dates: continue
        name=cells[0].lower()
        if not re.search(r"weather (forecast|report)",name) or any(x in name for x in ("tamil","boat","sea","marine")): continue
        for href in re.findall(r"""href\s*=\s*["']([^"']+)["']""",row,re.I):
            url=urljoin(listing,html.unescape(href))
            parsed=urlparse(url)
            if parsed.scheme=="https" and parsed.hostname in ("www.dmc.gov.lk","dmc.gov.lk","www.drrweb.dmc.gov.lk") and parsed.path.lower().endswith(".pdf"):
                candidates.append((cells[1],cells[2],url))
    months="January February March April May June July August September October November December".split()
    date_pattern=r"WEATHER FORECAST FOR\s+0?"+str(expected.day)+r"\s+"+months[expected.month-1]+r"\s+"+str(expected.year)+r"\b"
    places={"North-central":"උතුරු මැද","North-western":"වයඹ","Northern":"උතුරු","Eastern":"නැගෙනහිර","Western":"බස්නාහිර","Southern":"දකුණු","Central":"මධ්‍යම","Uva":"ඌව","Sabaragamuwa":"සබරගමුව","Polonnaruwa":"පොළොන්නරුව","Hambantota":"හම්බන්තොට","Matale":"මාතලේ","Nuwara-Eliya":"නුවරඑළිය","Nuwara Eliya":"නුවරඑළිය","Kandy":"මහනුවර","Galle":"ගාල්ල","Matara":"මාතර","Ratnapura":"රත්නපුර","Kegalle":"කෑගල්ල","Ampara":"අම්පාර","Batticaloa":"මඩකලපුව","Trincomalee":"ත්‍රිකුණාමලය","Badulla":"බදුල්ල","Monaragala":"මොනරාගල","Anuradhapura":"අනුරාධපුර","Colombo":"කොළඹ","Gampaha":"ගම්පහ","Kalutara":"කළුතර","Jaffna":"යාපනය","Mannar":"මන්නාරම","Puttalam":"පුත්තලම","Kurunegala":"කුරුණෑගල","Vavuniya":"වවුනියාව","Kilinochchi":"කිලිනොච්චිය","Mullaitivu":"මුලතිව්"}
    place_pattern=re.compile(r"(?<![\w-])(?:"+ "|".join(re.escape(k) for k in sorted(places,key=len,reverse=True))+r")(?![\w-])",re.I)
    names={k.lower():v for k,v in places.items()}
    def area(s):
        found=list(dict.fromkeys(names[m.group().lower()] for m in place_pattern.finditer(s)))
        if found: return ", ".join(found)+" ප්‍රදේශවල"
        if re.search(r"elsewhere|other parts|rest of the island",s,re.I): return "දිවයිනේ සෙසු ප්‍රදේශවල"
        if re.search(r"most parts|most areas",s,re.I): return "දිවයිනේ බොහෝ ප්‍රදේශවල"
        if re.search(r"over the island|across the island|throughout the island",s,re.I): return "දිවයින පුරා"
        return ""
    for issued,clock,url in sorted(set(candidates),reverse=True)[:5]:
        try:
            pdf=session.get(url,timeout=25)
            pdf.raise_for_status()
            if urlparse(pdf.url).hostname not in ("www.dmc.gov.lk","dmc.gov.lk","www.drrweb.dmc.gov.lk") or not pdf.content.startswith(b"%PDF") or len(pdf.content)>10000000: continue
            with tempfile.TemporaryDirectory() as temp:
                path=Path(temp)/"report.pdf"
                path.write_bytes(pdf.content)
                raw=subprocess.run(["pdftotext","-f","1","-l","1","-enc","UTF-8",str(path),"-"],check=True,capture_output=True,text=True,timeout=20).stdout
            raw=" ".join(raw.split())
            match=re.search(date_pattern,raw,re.I)
            if not match: continue
            forecast=raw[match.end():]
            forecast=re.split(r"Rainfall amount\s*\(",forecast,maxsplit=1,flags=re.I)[0]
            # Read only English forecast statements, and preserve their conditional wording.
            sentences=re.split(r"(?<=\.)\s+(?=[A-Z])",forecast)
            lines=[]
            for sentence in sentences:
                s=sentence.strip()
                a=area(s)
                low=s.lower()
                amount=re.search(r"(above|exceeding|more than|about|around)\s+(\d{1,3})\s*mm\b",s,re.I)
                if amount and a and ("rain" in low or "falls" in low):
                    limit="ඉක්මවන" if amount[1].lower() in ("above","exceeding","more than") else "පමණ"
                    lines.append(a+" ඇතැම් ස්ථානවලට මි.මී. "+amount[2]+" "+limit+" වැසි ඇති විය හැක.")
                elif re.search(r"showers|thundershowers",s,re.I) and a and re.search(r"will occur|may occur|expected to occur|likely",s,re.I) and "precautions" not in low:
                    when=" දහවල් 12 පසු" if re.search(r"after\s+12",s,re.I) else " සවස් කාලයේ" if "evening" in low else ""
                    lines.append(a+when+(" වැසි හෝ ගිගුරුම් සහිත වැසි" if "thundershowers" in low else " වැසි")+" ඇති විය හැක.")
                wind=re.search(r"(\d{1,3})\s*[-–]\s*(\d{1,3})\)?\s*kmph",s,re.I)
                if wind and a and "wind" in low:
                    lines.append(a+" පැ.කි.මී. "+wind[1]+"–"+wind[2]+" පමණ සුළං ඇති විය හැක.")
                if "misty conditions" in low and a:
                    lines.append(a+" අලුයම මීදුම් තත්ත්වයක් ඇති විය හැක." if "morning" in low else a+" මීදුම් තත්ත්වයක් ඇති විය හැක.")
                if re.search(r"mainly fair weather",s,re.I) and not re.search(r"not|except|however|but",s,re.I):
                    lines.append((a or "දිවයිනේ")+" ප්‍රධාන වශයෙන් යහපත් කාලගුණයක් පැවතිය හැක.")
            lines=list(dict.fromkeys(lines))
            if not lines: continue
            return "\n".join("• "+line for line in lines[:8])+"\n\nමූලාශ්‍රය: ශ්‍රී ලංකා කාලගුණ විද්‍යා දෙපාර්තමේන්තුව | "+issued+" "+clock+" නිවේදනය.\nනවතම අනතුරු ඇඟවීම් සඳහා නිල කාලගුණ නිවේදන අනුගමනය කරන්න."
        except (requests.RequestException,subprocess.SubprocessError,OSError,ValueError):
            continue
    return None


def weather_card(day,weather):
    """Original weather infographic; draw only the verified bulletin facts."""
    from PIL import Image, ImageDraw
    from render_media import font,wrap
    import math
    width,height=1080,1350
    image=Image.new("RGB",(width,height))
    draw=ImageDraw.Draw(image)
    for y in range(height):
        t=y/(height-1)
        draw.line((0,y,width,y),fill=(int(13+12*t),int(39+28*t),int(66+22*t)))
    draw.rounded_rectangle((30,30,1050,1320),radius=34,outline="#80B5CF",width=3)
    draw.text((70,62),"කේන්දරය",font=font(41,True),fill="#F9D88D")
    draw.text((1010,70),day,font=font(34),fill="#DCECF5",anchor="ra")
    draw.text((70,145),"අද කාලගුණය",font=font(70,True),fill="#FFFFFF")
    draw.text((72,245),"ශ්‍රී ලංකාව",font=font(38),fill="#DCECF5")
    facts=[line[2:].strip() for line in weather.splitlines() if line.startswith("• ")]
    if not facts: raise ValueError("No verified weather facts for image")
    # Simple illustrative cloud, sun, rain, wind or mist symbols, not photographs.
    rain=any("වැසි" in line for line in facts)
    wind=any("සුළං" in line for line in facts)
    mist=any("මීදුම්" in line for line in facts)
    draw.rounded_rectangle((70,320,1010,530),radius=28,fill="#1D4B69")
    if rain or mist:
        for bounds in [(379,361,530,465),(461,340,613,465),(552,371,692,465)]:
            draw.ellipse(bounds,fill="#E2F0FA")
        draw.rounded_rectangle((381,411,692,465),radius=24,fill="#E2F0FA")
        if rain:
            for x in range(413,690,49):
                draw.line((x,480,x-16,512),fill="#77D7F8",width=9)
        else:
            for y in (480,494,508): draw.line((405,y,667,y),fill="#B4D8E8",width=5)
    elif wind:
        for y,x in [(385,430),(425,380),(465,450)]:
            draw.line((x,y,675,y),fill="#E2F0FA",width=11)
            draw.arc((650,y-40,710,y+2),180,360,fill="#E2F0FA",width=9)
    else:
        draw.ellipse((480,365,600,485),fill="#F9D88D")
        for i in range(12):
            a=i*math.pi/6
            draw.line((540+76*math.cos(a),425+76*math.sin(a),540+94*math.cos(a),425+94*math.sin(a)),fill="#F9D88D",width=6)
    # Choose informative lines; full bulletin always remains in the caption.
    ranked=sorted(enumerate(facts),key=lambda item:(0 if "මි.මී." in item[1] else 1 if "සුළං" in item[1] else 2,item[0]))
    chosen=sorted(ranked[:4])
    for count in range(len(chosen),0,-1):
        for size in range(39,25,-2):
            f=font(size)
            rows=[wrap(draw,line,f,850) for _,line in chosen[:count]]
            step=int(size*1.55)
            if sum(len(lines)*step+28 for lines in rows)<=625: break
        else: continue
        break
    else: raise ValueError("Weather facts cannot fit image")
    y=570
    for lines in rows:
        draw.ellipse((75,y+14,88,y+27),fill="#F9D88D")
        for line in lines:
            draw.text((108,y),line,font=f,fill="#FFFFFF")
            y+=step
        y+=28
    draw.line((70,1205,1010,1205),fill="#80B5CF",width=2)
    draw.text((70,1230),"මූලාශ්‍රය: කාලගුණ විද්‍යා දෙපාර්තමේන්තුව",font=font(29),fill="#DCECF5")
    draw.text((70,1274),"සම්පූර්ණ විස්තර පළකිරීමේ සඳහන් වේ.",font=font(25),fill="#DCECF5")
    output=Path("output")/day/"weather"/"post.jpg"
    output.parent.mkdir(parents=True,exist_ok=True)
    image.save(output,quality=94,optimize=True)
    return output

try:
    if "daily-weather-photo-v2" not in state or (blog_ready and "daily-weather-blog-v1" not in state):
        weather=official_weather(DAY)
        if weather:
            weather_title="අද කාලගුණය | ශ්‍රී ලංකාව"
            weather_body=DAY+"\n\n"+weather
            if "daily-weather-photo-v2" not in state:
                weather_image=weather_card(DAY,weather)
                once("daily-weather-photo-v2",lambda:photo(weather_image,weather_title+"\n\n"+weather_body+"\n#කේන්දරය #කාලගුණය",True))
            if blog_ready:
                once("daily-weather-blog-v1",lambda:blogger("education",weather_title,weather_body))
        else:
            print("No current-date official weather facts parsed; skipped, retry next scheduled run.")
except Exception as e:
    print("Weather bulletin:",type(e).__name__,str(e))
    errors.append("weather")

if errors: sys.exit(1)
