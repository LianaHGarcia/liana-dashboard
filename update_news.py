"""Generate a static BBC headline briefing; no API key required."""
import json, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor

FEEDS = {"Top":"","UK":"uk/","World":"world/","Technology":"technology/","Business":"business/","Health":"health/","Science":"science_and_environment/","Culture":"entertainment_and_arts/"}
def parse(xml):
    root = ET.fromstring(xml)
    rows = []
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        host = urlparse(url).hostname or ""
        if not title or urlparse(url).scheme not in ("http","https") or not any(host == d or host.endswith("." + d) for d in ("bbc.co.uk","bbc.com")): continue
        try: published = parsedate_to_datetime(item.findtext("pubDate")).isoformat()
        except (TypeError, ValueError): published = None
        rows.append({"title":title,"url":url,"published":published})
        if len(rows) >= 12: break
    return rows
def fetch(pair):
    name, path = pair
    try:
        req = urllib.request.Request("https://feeds.bbci.co.uk/news/" + path + "rss.xml",headers={"User-Agent":"PersonalDashboardRSS/3.0"})
        with urllib.request.urlopen(req,timeout=15) as r:
            items = parse(r.read(2_000_000))
        return name, {"items":items, "error":not bool(items)}
    except Exception as e:
        print(name, str(e), file=sys.stderr)
        return name, {"items":[], "error":True}
def main():
    target = Path(sys.argv[1] if len(sys.argv)>1 else "news.json")
    with ThreadPoolExecutor(max_workers=4) as pool:
        categories = dict(pool.map(fetch,FEEDS.items()))
    if not any(x["items"] for x in categories.values()):
        print("No headline feeds available; leaving previous news.json intact.",file=sys.stderr)
        return 1
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps({"updatedAt":datetime.now(timezone.utc).isoformat(),"categories":categories},ensure_ascii=False,indent=2),encoding="utf-8")
    return 0
if __name__ == "__main__": raise SystemExit(main())
