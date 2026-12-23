---
title: Uttar Pradesh Police Encounter Tracker
updated: 2026-12-22
status: preliminary
---
# Uttar Pradesh Police Encounter Tracker

Independent research on reported police encounters since March 2017.

**Data quality notice:** The incident collection is provisional. The previous working tally of 168 records and 225 injury events has not been independently recomputed or source-verified. It is not a count of unique people or verified leg injuries. See the [evidence audit](audit.md).

## Reported historical statistics (pending source revalidation)

| Measure | Reported count |
|---|---:|
| Suspects injured through 13 October 2026 | 12,890 |
| Muslim share of all injured suspects | Unknown |
| Suspects killed | 316 |
| Muslims among those killed | 110 (34.8%) |
| Identifiable suspects in cattle-related shooting research since 2020 | 627 |
| Muslim share of that subset | Approximately 93% |

Previously attributed to [Associated Press](https://apnews.com/article/5535bd76395f0362be4366aee4ac76ac); original source and underlying dataset require revalidation. Police deny religious targeting and maintain that officers fire defensively. The subset cannot establish statewide demographics or intent.

## Collection
- [Historical statistics](records/statistics.md)
- [Methodology](methodology.md)
- [Sources](sources.md)
- [Evidence audit](audit.md)
- [Incident collection directory](records/)

## Reconciliation and reproducibility

- [Historical deduplication decisions](records/deduplication.md)
- [Canonical register generator](scripts/build_register.py)

Run `python3 scripts/build_register.py` from the repository checkout to generate `records/canonical.md`. Generated totals supersede manual running tallies only after review. The generated register is a candidate dataset, not a source-verified publication.
