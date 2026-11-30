import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
cfg=json.loads(Path("config.json").read_text())
now=datetime.now(ZoneInfo(cfg["timezone"]))
p=Path("content")/(now.date().isoformat()+".json")
if not p.exists():
    print("No dated reviewed forecasts; skipping publication.")
    raise SystemExit(0)
data=json.loads(p.read_text())
assert data["date"]==now.date().isoformat()
assert data["reviewed"] is True
assert data["source"].startswith("https://")
assert set(data["forecasts"])==set(cfg["signs"])
assert all(isinstance(x,str) and x.strip() for x in data["forecasts"].values())
print("Content validated; renderer and publishing integrations must be installed before publication.")
