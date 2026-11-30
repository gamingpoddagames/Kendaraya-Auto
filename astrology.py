"""Swiss Ephemeris Lahiri sidereal positions; traditional interpretation, not prediction."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import swisseph as swe
from daily_reflections import SIGNS
PLANETS={"රවි":swe.SUN,"චන්ද්‍ර":swe.MOON,"කුජ":swe.MARS,"බුධ":swe.MERCURY,"ගුරු":swe.JUPITER,"ශුක්‍ර":swe.VENUS,"ශනි":swe.SATURN}
HOUSE_TOPICS=["පෞද්ගලික අරමුණු","ආදායම් හා වියදම්","සන්නිවේදනය","නිවස හා පවුල","නිර්මාණශීලීත්වය","දෛනික වගකීම්","සබඳතා","වෙනස්කම්","අධ්‍යාපනය","රැකියාව","මිතුරන් හා අරමුණු","විවේකය"]
def positions(day):
    t=datetime.fromisoformat(day+"T06:00:00").replace(tzinfo=ZoneInfo("Asia/Colombo")).astimezone(timezone.utc)
    jd=swe.julday(t.year,t.month,t.day,t.hour+t.minute/60)
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    flags=swe.FLG_MOSEPH|swe.FLG_SIDEREAL|swe.FLG_SPEED
    return {name:swe.calc_ut(jd,num,flags)[0][0]%360 for name,num in PLANETS.items()}
TOPICS={
"චන්ද්‍ර":("මානසික තත්ත්වය හා දෛනික කටයුතු","චන්ද්‍රයා"),
"ශුක්‍ර":("ආදරය හා සබඳතා","ශුක්‍රයා"),
"බුධ":("අධ්‍යාපනය හා ගනුදෙනු","බුධ"),
"කුජ":("ක්‍රියාශීලීත්වය හා උත්සාහය","කුජ"),
"ගුරු":("දියුණුව හා දැනුම","ගුරු"),
"ශනි":("වගකීම් හා දිගුකාලීන කටයුතු","ශනි"),
"රවි":("නායකත්වය හා වෘත්තීය කටයුතු","රවි")}
HOUSE_GUIDE=[
"තමන්ගේ අරමුණු, පෞරුෂය සහ ස්වාධීන තීරණ ගැන විමසන භාවයයි.",
"පවුලේ ආර්ථිකය, ඉතිරි කළ ධනය, ආහාරපාන හා කතාබහ සලකා බලන භාවයයි.",
"සහෝදර සහෝදරියන්, කෙටි ගමන්, ලිපි හුවමාරුව හා තම උත්සාහය මෙහි විෂයයන්ය.",
"මව, නිවස, ඉඩකඩම්, වාහන, අධ්‍යාපනය සහ සිතේ සැනසීම මෙහි විෂයයන්ය.",
"දරුවන්, බුද්ධිය, ඉගෙනීම, නිර්මාණශීලීත්වය සහ ප්‍රේම සබඳතා විමසන භාවයයි.",
"රැකියාවේ දෛනික සේවය, ණය, තරගකාරීත්වය හා බාධක කළමනාකරණය මෙහි විෂයයන්ය.",
"විවාහය, සහකරු, ව්‍යාපාරික හවුල්කාරිත්වය හා ගිවිසුම් මෙහි විෂයයන්ය.",
"උරුමය, හවුල් සම්පත්, රහස් කරුණු සහ ජීවිතයේ වෙනස්කම් විමසන භාවයයි.",
"පියා, ගුරුවරුන්, උසස් අධ්‍යාපනය, ආගමික අදහස් හා දුර ගමන් මෙහි විෂයයන්ය.",
"වෘත්තිය, වගකීම්, තනතුරු, සමාජ පිළිගැනීම හා කාර්යසාධනය විමසන භාවයයි.",
"ආදායම්, ලාභ, වැඩිමහල් සහෝදරයන්, මිතුරු ජාල හා අරමුණු මෙහි විෂයයන්ය.",
"වියදම්, විදේශ සම්බන්ධතා, හුදෙකලාව, විවේකය හා ආධ්‍යාත්මික කටයුතු විමසන භාවයයි."]
def interpretation(i,p):
    def house(name): return (int(p[name]//30)-i)%12
    def line(name):
        h=house(name)
        topic,planet=TOPICS[name]
        return f"{topic}: {planet} {h+1} වැනි භාවයේ. {HOUSE_GUIDE[h]}"
    short="\n".join(f"{name} — {house(name)+1} වැනි භාවය: {HOUSE_TOPICS[house(name)]}" for name in ("චන්ද්‍ර","ශුක්‍ර","බුධ","ගුරු","ශනි"))
    details="ග්‍රහ පිහිටීම්: "+", ".join(n+" "+SIGNS[int(v//30)]+" "+format(v%30,".1f")+"°" for n,v in p.items())+". ලහිරි අයනාංශය | ශ්‍රී ලංකා වේලාව පෙ.ව. 6.00."
    return short,"\n".join(line(n) for n in TOPICS),details
