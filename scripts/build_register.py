"""Build Markdown candidate register from legacy files; no external dependencies."""
from pathlib import Path
import re
from collections import Counter

root = Path(__file__).resolve().parents[1]
records = root / "records"
paths = sorted(records.glob("20[12][0-9].md")) + [records / "2026-supplement.md"] + sorted(records.glob("batch-*.md"))
rows = []
seen = set()
for path in paths:
    for line in path.read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\|\s*(?:UP-\d{4}-\d+|B\d+-\d+)\s*\|", line):
            continue
        cells = [x.strip() for x in line.strip("|").split("|")]
        ident, date, district = cells[:3]
        if ident in seen:
            raise ValueError(f"Repeated ID: {ident}")
        seen.add(ident)
        offset = 4 if path.name == "2019.md" else 3
        if offset == 4:
            district += " / " + cells[3]
        if path.name == "batch-037.md" and "Bareilly" not in district:
            district = "Bareilly / " + district
        count = int(cells[offset])
        status = "cluster-held" if ident == "B012-4" else "candidate"
        if ident in {"B032-1", "B032-5", "B032-6", "B032-7"}:
            status = "possible-overlap"
        if ident == "B032-5":
            district = "Muzaffarnagar / jurisdiction unconfirmed"
        rows.append((ident, date, district, count, status, path.name))
counts = Counter()
for ident, date, district, count, status, filename in rows:
    counts["raw_rows"] += 1
    counts["raw_injuries"] += count
    if status != "cluster-held":
        counts["candidate_rows"] += 1
        counts["candidate_injuries"] += count
    if status == "possible-overlap":
        counts["overlap_rows"] += 1
        counts["overlap_injuries"] += count
out = ["# Canonical candidate register", "", "Generated from legacy Markdown. Counts are reported person-injury events, not verified leg injuries or unique people. Possible overlaps remain included in candidate totals; unresolved clusters excluded. Source revalidation pending.", "", "| Metric | Count |", "|---|---:|"]
out += [f"| {k} | {v} |" for k,v in counts.items()]
out += ["", "| ID | Date as recorded | District / jurisdiction | Reported injured | Status | Evidence record |", "|---|---|---|---:|---|---|"]
out += [f"| {i} | {d} | {loc} | {n} | {s} | [{f}]({f}) |" for i,d,loc,n,s,f in rows]
(records / "canonical.md").write_text("\n".join(out)+"\n", encoding="utf-8")
print(dict(counts))
