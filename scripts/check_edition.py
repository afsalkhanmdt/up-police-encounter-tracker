"""Offline regression checks for the 26 December 2026 edition."""
import csv
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

root = Path(__file__).resolve().parents[1]
raw = root / "research/raw/2026-12-26"
records = root / "records"


def check(ok, label):
    if not ok:
        raise ValueError(label)


def read(p):
    return p.read_text(encoding="utf-8")


subprocess.run([sys.executable, str(root / "scripts/build_register.py")], check=True)
rows = [line.split("|") for line in read(records / "canonical.md").splitlines()
        if line.startswith(("| UP-", "| B0"))]
check(len(rows) == 174 and sum(int(r[4]) for r in rows) == 230, "working inventory")
check(sum(re.search(r"20\d\d", r[2])[0] == "2026" for r in rows) == 97, "years")
check({r[1].strip(): int(r[4]) for r in rows if r[5].strip() != "candidate"} ==
      {"B012-4": 3, "B032-1": 1, "B032-5": 1, "B032-6": 2, "B032-7": 2}, "holds")
year_files = list(raw.glob("20*-*.md"))
tables = list(raw.glob("backfill/sources-*.md"))
check((len(year_files), len(tables)) == (20, 33), "search file counts")


def links(paths):
    return re.findall(r"<(https?://[^>]+)>", "\n".join(map(read, paths)))


a, b = links(year_files), links(tables)
check((len(a), len(set(a)), len(b), len(set(a+b))) == (3775, 3422, 14328, 17750), "URLs")
flags = Counter(l.split("|")[5].strip() for f in tables for l in read(f).splitlines()
                if l.startswith("| 0"))
check(flags == dict(L=3786, I=4374, E=6168), "search flags")
article = read(root / "index.md")
with (root / "reports.csv").open(encoding="utf-8", newline="") as f:
    data = list(csv.reader(f))[1:]
check(len(data) == len(set(r[6] for r in data)) == 12, "article sample")
check({date.fromisoformat(r[1]).year for r in data} == set(range(2017, 2027)), "years covered")
check(sum(r[5] == "Hindustan Times" for r in data) == 9, "outlet distribution")
expected = []
for i, (key, day, area, n, account, outlet, url, ref) in enumerate(data, 1):
    check(key == f"R{i:02}" and int(n) > 0 and url.startswith("https://"), key)
    if ref.startswith("notes-"):
        check(url in read(raw / "notes.md") and ref.endswith(day[:4]), key)
    else:
        path = next(records / r[6].split("]")[0].strip(" [") for r in rows if r[1].strip() == ref)
        check(url in read(path), key)
    expected.append(f"| [{day}]({url}) | {area} | {n} | {account} |")
check(expected == [l for l in article.splitlines() if l.startswith("| [20")], "CSV mismatch")
for name in ("README.md", "index.md", "audit.md", "methodology.md"):
    for link in re.findall(r"\]\(([^)]+)\)", read(root / name)):
        check(link.startswith("https://") or (root / link).is_file(), link)
print("PASS: working rows, search inventory, report references, CSV and local links")
