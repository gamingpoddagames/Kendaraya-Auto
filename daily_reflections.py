SIGNS=["මේෂ","වෘෂභ","මිථුන","කටක","සිංහ","කන්‍යා","තුලා","වෘශ්චික","ධනු","මකර","කුම්භ","මීන"]
SLUGS="aries taurus gemini cancer leo virgo libra scorpio sagittarius capricorn aquarius pisces".split()
# Traditional symbolic correspondences, not statistical predictions.
COLORS=["රතු","සුදු","කොළ","මුතු සුදු","රන්වන්","කොළ","ලා රෝස","තද රතු","කහ","තද නිල්","නිල්","කහ"]
NUMBERS=[9,6,5,2,1,5,6,9,3,8,8,3]
MOON=[
("තමන්ගේ අරමුණු ගැන සිතීමට සුදුසු තේමාවක්.","වැඩ කිහිපයක් එකවර භාර නොගන්න."),
("පවුලේ ආදායම් හා ඉතිරිකිරීම් සැලසුම් කිරීමට අවධානය දෙන්න.","හදිසි මිලදී ගැනීම්වලින් වළකින්න."),
("සහෝදරයන් සමඟ කතාබහට හා කෙටි ගමන් සැලසුම් කිරීමට අවධානය දෙන්න.","තොරතුරු තහවුරු නොකර බෙදා නොහරින්න."),
("නිවසේ වැඩ, මවගේ අවශ්‍යතා හා පවුලේ කතාබහට කාලය වෙන් කරන්න.","නිවසේ මතභේද ඉක්මන් කෝපයෙන් විසඳන්න එපා."),
("දරුවන්ගේ අධ්‍යාපනය හා නිර්මාණාත්මක වැඩ සඳහා කාලය යොදවන්න.","අවදානම් මුදල් තීරණවලින් වළකින්න."),
("අසම්පූර්ණ වගකීම් හා දෛනික වැඩ පිළිවෙළකට සකස් කරන්න.","වැඩ අධිකව පවරා නොගන්න."),
("සහකරු හා හවුල්කරුවන් සමඟ සැලසුම් සාකච්ඡා කරන්න.","එකඟතාවක් නොමැතිව පොරොන්දු නොවන්න."),
("හවුල් මුදල්, ලියකියවිලි හා ඉතිරි වැඩ පරීක්ෂා කරන්න.","හදිසි වෙනස්කම් කිරීමට පෙර කරුණු සොයන්න."),
("ඉගෙනීම, ගුරුවරුන්ගේ උපදෙස් හා දුර ගමන් සැලසුම් ගැන සිතන්න.","තහවුරු නොකළ ගමන් තොරතුරු මත තීරණ නොගන්න."),
("රැකියාවේ ප්‍රමුඛ වැඩ හා වගකීම් සකස් කරන්න.","අවසන් කළ නොහැකි වැඩවලට පොරොන්දු නොවන්න."),
("මිතුරන්, කණ්ඩායම් වැඩ හා දිගුකාලීන ඉලක්ක ගැන අවධානය දෙන්න.","අනවශ්‍ය සමාජ වියදම්වලින් වළකින්න."),
("විවේකය, පෞද්ගලික කාලය හා වියදම් සැලසුම් කිරීමට අවධානය දෙන්න.","මහන්සිය නොසලකා වැඩ කිරීමෙන් වළකින්න.")]
def items(day):
    import hashlib
    from datetime import date
    weekday=date.fromisoformat(day).weekday()
    # Symbolic entertainment numbers, explicitly not lottery forecasts.
    # Conventional weekday planetary-hour ruler, using a fixed illustrative 06:00 sunrise.
    rulers=[6,2,5,1,4,0,3] # Monday through Sunday, Chaldean cycle index
    sign_rulers=[2,4,5,6,3,5,4,2,1,0,0,1]
    from astrology import positions,HOUSE_TOPICS,HOUSE_GUIDE
    p=positions(day)
    for i,sign in enumerate(SIGNS):
        def h(n): return (int(p[n]//30)-i)%12
        moon=h("චන්ද්‍ර")
        favorable=moon in (2,5,9,10)
        cautious=moon in (7,11)
        outlook="වාසිදායක" if favorable else "ප්‍රවේශමෙන්" if cautious else "මිශ්‍ර"
        # Ascendant-based editorial convention, not a personal fortune score.
        good,bad=MOON[moon]
        rows=[("අද දවසේ තත්ත්වය",outlook+" — සාම්ප්‍රදායික ගෝචර කියවීම අනුව "+HOUSE_TOPICS[moon]+" ප්‍රධාන තේමාව වේ."),
              ("ආදරය",HOUSE_GUIDE[h("ශුක්‍ර")]+" සබඳතාවලදී එකිනෙකාගේ අදහස් අගය කරන්න."),
              ("රැකියාව හා ව්‍යාපාර",HOUSE_GUIDE[h("රවි")]+" වගකීම් ප්‍රමුඛතාව අනුව සකස් කරන්න."),
              ("මුදල්",HOUSE_GUIDE[h("ගුරු")]+" ආදායම් හා වියදම් තහවුරු කර තීරණ ගන්න."),
              ("පවුල",good),
              ("අධ්‍යාපනය හා ගනුදෙනු",HOUSE_GUIDE[h("බුධ")]),
              ("සෞඛ්‍ය හා මනස","ප්‍රමාණවත් විවේකය හා දෛනික සෞඛ්‍ය පුරුදු ගැන සැලකිලිමත් වන්න."),
              ("කරන්න හොඳ දේ",good),("නොකර සිටිය යුතු දේ",bad),
              ("වාසනාවන්ත වර්ණය (සම්ප්‍රදායික)",COLORS[i]),("සුබ අංක (සංකේතාත්මක)",str(NUMBERS[i])),
              ("වාසිදායක වෙලාව","පොදු ලග්නයෙන් නිශ්චිත සුබ නැකතක් තීරණය නොකරයි; කාර්යය හා ස්ථානය අනුව නැකත වෙනස් වේ."),
              ("ලොතරැයි වාසනා අංක","ග්‍රහ ගණනයෙන් දිනුම් අංක හෝ ජයග්‍රහණය නිශ්චය කළ නොහැක.")]
        short="\n".join(["අද: "+outlook,"ආදරය: "+HOUSE_TOPICS[h("ශුක්‍ර")],"රැකියාව: "+HOUSE_TOPICS[h("රවි")],"මුදල්: "+HOUSE_TOPICS[h("ගුරු")],"අද කරන්න: "+good,"වර්ණය: "+COLORS[i]+" | සුබ අංකය: "+str(NUMBERS[i])])
        seed=hashlib.sha256((day+sign).encode()).digest()
        picks=sorted(set(1+x%49 for x in seed))[:4]
        hour=next(j for j in range(7) if (rulers[weekday]+j)%7==sign_rulers[i])
        time=f"{6+hour:02d}:00 – {7+hour:02d}:00"
        rows=[(k,(", ".join(f"{n:02d}" for n in picks)+" (විනෝදාත්මක තේරීම්; දිනුම් අනාවැකියක් නොවේ)") if k=="ලොතරැයි වාසනා අංක" else (time+" (සංකේතාත්මක වේලාව; සැබෑ නැකතක් නොවේ)") if k=="වාසිදායක වෙලාව" else v) for k,v in rows]
        # Keep the individual fields compact, with a single clear note.
        numbers=", ".join(f"{n:02d}" for n in picks)
        rows=[(k,numbers if k=="ලොතරැයි වාසනා අංක" else time if k=="වාසිදායක වෙලාව" else v) for k,v in rows]
        note="වාසනා අංක සහ වේලාව සංකේතාත්මකයි; ලොතරැයි දිනුම් අනාවැකි නොවේ."
        short="\n".join(["අද: "+outlook,"ආදරය: "+HOUSE_TOPICS[h("ශුක්‍ර")],"රැකියාව: "+HOUSE_TOPICS[h("රවි")],"මුදල්: "+HOUSE_TOPICS[h("ගුරු")],"සුබ අංක: "+str(NUMBERS[i])+" | වර්ණය: "+COLORS[i],"ලොතරැයි වාසනා අංක: "+numbers,"වාසිදායක වෙලාව: "+time,note])
        full="\n".join(k+": "+v for k,v in rows)+"\n"+note
        yield i,SLUGS[i],sign,short,full
