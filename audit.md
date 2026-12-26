# Collection audit · 26 December 2026

[Research brief](index.md) · [Methods](methodology.md)

**Release decision** — The 12-article table supports a descriptive brief. The working collection cannot establish a statewide tally of unique events or people.

## How the register changed

The December 22 reconciliation covered 169 rows. Batch 040 added five. The register builder now reads **174 rows** with 230 reported person-injury entries. Removing B012-4, a cluster containing three reported injuries, leaves 173 rows with 227 entries. These sums include uncertain injury locations and possible repeats. Older running totals are superseded.

Of the 174 date fields, 97 first mention 2026. Dates include publication, arrest and approximate dates. This concentration says more about collection than about changes in policing.

| Records | Treatment |
|---|---|
| B032-1 and B032-5, B032-6 and B032-7 | Four possible overlaps involving six reported injuries. The fifth jurisdiction remains unknown. No case-level merger justified. |
| B040-5 | District conflict between summary and article body. Hold for confirmation. |
| B011-1 and UP-2023-002 | Four injuries in each account. Leg-only count unresolved. |
| UP-2026-001 and UP-2026-002 | One interviewee describes two shootings. No unique-person inference. |
| UP-2026-003 | June 12 comes from the family account. R12 uses the September 13 article date. |
| R05 | Full article describes two separate arrests and two wounded people. The first search extract captured only one wound. |

## Search inventory

The 20 year-query files contain 3,775 links, with 3,422 distinct URL strings. The 33 backfill tables contain 14,328 more. Combined there are **17,750 distinct URL strings** by exact comparison. Different addresses may resolve to the same article. Some links concern unrelated events. The backfill includes 3,786 leg or knee keyword hits, 4,374 other injury hits and 6,168 other results. None of these flags establishes who was hurt.

This inventory excludes separate monitoring lists, index imports, source notes and workflow artifacts. No raw search count enters the article table. We have not checked all linked content or independently verified all 174 rows.

## Reproduction

Run `python3 scripts/check_edition.py` at the repository root. It rebuilds the local candidate register, checks the inventory and compares the publication table with the CSV. It cannot assess source truth or ongoing link availability. Earlier decisions remain in [the December 22 reconciliation](records/deduplication.md).
