"""Run locally with a Google Desktop OAuth client JSON and authenticated gh."""
import argparse, json, subprocess
from urllib.parse import urlparse
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import AuthorizedSession

p=argparse.ArgumentParser()
p.add_argument("client_json")
args=p.parse_args()
with open(args.client_json,encoding="utf-8") as f:
    client=json.load(f)
if "installed" not in client:
    p.error("Download a Desktop app OAuth client JSON, not a Web application client.")
repo="gamingpoddagames/Kendaraya-Auto"
subprocess.run(["gh","auth","status"],check=True)
flow=InstalledAppFlow.from_client_config(client,["https://www.googleapis.com/auth/blogger"])
creds=flow.run_local_server(port=0,access_type="offline",prompt="consent")
session=AuthorizedSession(creds)
response=session.get("https://www.googleapis.com/blogger/v3/users/self/blogs",timeout=30)
response.raise_for_status()
blogs=response.json().get("items",[])
if not blogs:
    raise SystemExit("No blogs found for the authorized Google account.")
matches=[b for b in blogs if urlparse(b.get("url","")).hostname=="kendarayasl.blogspot.com"]
if len(matches)!=1:
    raise SystemExit("Authorize the Google account that owns kendarayasl.blogspot.com.")
blog=matches[0]
values={"BLOGGER_BLOG_ID":blog["id"],"BLOGGER_CLIENT_ID":creds.client_id,"BLOGGER_CLIENT_SECRET":creds.client_secret,"BLOGGER_REFRESH_TOKEN":creds.refresh_token}
if not all(values.values()):
    raise SystemExit("Missing OAuth credential; no secrets saved")
for name,value in values.items():
    subprocess.run(["gh","secret","set",name,"--repo",repo],input=value.encode(),check=True)
print("Blogger credentials saved securely for "+blog["url"])
subprocess.run(["gh","workflow","run","daily.yml","--repo",repo],check=True)
print("Daily publication workflow requested.")
