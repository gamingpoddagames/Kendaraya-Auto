"""Disclosed optional-click sponsored link; never auto-redirect."""
import os
from urllib.parse import urlsplit

DEFAULT_LINK="https://asiafilm.org/4/d3112ec57056454b827d46eab87de1df"
LABEL="අනුග්‍රාහක දැන්වීම (Adsterra):"

def direct_link():
    url=os.getenv("ADSTERRA_DIRECT_LINK","").strip() or DEFAULT_LINK
    parsed=urlsplit(url)
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or any(c.isspace() for c in url):
        raise ValueError("Invalid sponsored link configuration")
    return url

def with_ad(text):
    url=direct_link()
    return text if url in text else text.rstrip()+"\n\n"+LABEL+"\n"+url
