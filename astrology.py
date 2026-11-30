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
def interpretation(i,p):
    moon=(int(p["චන්ද්‍ර"]//30)-i)%12
    jupiter=(int(p["ගුරු"]//30)-i)%12
    saturn=(int(p["ශනි"]//30)-i)%12
    return ("චන්ද්‍ර ගෝචරය: "+str(moon+1)+" වැනි භාවය. සම්ප්‍රදායික අර්ථකථනය අනුව "+HOUSE_TOPICS[moon]+" කෙරෙහි අවධානය යොමු කරන්න.",
    "ගුරු ගෝචරය: "+str(jupiter+1)+" වැනි භාවය — "+HOUSE_TOPICS[jupiter]+". ශනි ගෝචරය: "+str(saturn+1)+" වැනි භාවය — "+HOUSE_TOPICS[saturn]+".",
    "ග්‍රහ පිහිටීම්: "+", ".join(n+" "+SIGNS[int(v//30)]+" "+format(v%30,".1f")+"°" for n,v in p.items())+". ලහිරි අයනාංශය, පෙ.ව. 6.00 ශ්‍රී ලංකා වේලාව. මෙය සාම්ප්‍රදායික පොදු අර්ථකථනයකි; පෞද්ගලික අනාවැකියක් නොවේ.")
