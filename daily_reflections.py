SIGNS=["මේෂ","වෘෂභ","මිථුන","කටක","සිංහ","කන්‍යා","තුලා","වෘශ්චික","ධනු","මකර","කුම්භ","මීන"]
SLUGS="aries taurus gemini cancer leo virgo libra scorpio sagittarius capricorn aquarius pisces".split()
def items(day):
    from astrology import positions, interpretation
    p=positions(day)
    for i,sign in enumerate(SIGNS):
        transit,slow,details=interpretation(i,p)
        yield i,SLUGS[i],sign,transit,"\n".join((transit,slow,details))
