"""Collect anonymised index leads, never automatically count as incidents.
Requires beautifulsoup4. Run only after reviewing site terms and permission.
"""
import argparse, hashlib, re, time, urllib.request, urllib.robotparser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from bs4 import BeautifulSoup

BASE = "https://apradhmap.com"
UA = "OpenLawIndiaResearch/1.0 (+https://openlawindia.org)"
p = argparse.ArgumentParser()
p.add_argument("--district", action="append", required=True)
p.add_argument("--pages", type=int, default=2)
p.add_argument("--terms-reviewed", action="store_true")
args = p.parse_args()
if not args.terms_reviewed:
    p.error("Review site terms and collection permission first")
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
        return r.read().decode("utf-8")
robots = urllib.robotparser.RobotFileParser()
robots.parse(fetch(BASE+"/robots.txt").splitlines())
delay = max(5, robots.crawl_delay(UA) or 0)
root = Path(__file__).resolve().parents[1]
out = root/"records"/"apradhmap-import.md"
old = out.read_text() if out.exists() else "# ApradhMap candidate index\n\nSource: ApradhMap. Pending original-source verification and incident deduplication; excluded from canonical totals.\n\n| Key | District | Index date | Injury flag | Source index |\n|---|---|---|---|---|\n"
seen = set(re.findall(r"\b[a-f0-9]{24}\b", old))
added = []
for district in args.district:
    if not re.fullmatch(r"[a-z-]+", district):
        raise ValueError("Invalid district slug")
    for page in range(1, min(args.pages, 10)+1):
        url = f"{BASE}/en/type/encounter/{district}?page={page}&view=table"
        if not robots.can_fetch(UA,url):
            raise SystemExit("robots.txt disallows collection")
        time.sleep(delay)
        soup = BeautifulSoup(fetch(url), "html.parser")
        rows = soup.select("table tbody tr")
        if not rows:
            print("No table rows; inspect layout:", url)
            break
        for row in rows:
            raw = row.get_text(" ", strip=True)
            date = re.search(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}\b", raw)
            if not date:
                continue
            ids = re.findall(r"\b[A-Z]{2,5}-\d{2,4}-\d{4,6}\b",raw)
            if not ids:
                continue
            key = hashlib.sha256(ids[0].encode()).hexdigest()[:24]
            if key in seen:
                continue
            seen.add(key)
            flag = "Leg mentioned" if re.search(r"\b(?:leg|legs|knee|knees)\b",raw,re.I) else "Unclear"
            added.append(f"| {key} | {district} | {date.group()} | {flag} | [Index]({url}) |")
        if not added:
            print("No recognised records yet; check parser against actual HTML")
out.write_text(old.rstrip()+"\n"+"\n".join(added)+"\n",encoding="utf-8")
print("New index leads:",len(added))
