"""Generate review groups only. No automated merges or incident counts."""
import csv
from collections import defaultdict, Counter
from pathlib import Path

root = Path('verification/review')
groups = defaultdict(set)
counts = Counter()
with (root/'extracted.csv').open() as f:
    for row in csv.DictReader(f):
        counts[row['retrieval_status']] += 1
        if row['retrieval_status'] != 'retrieved':
            continue
        for key in ('body_sha256', 'passage_key'):
            if row[key]:
                groups[key,row[key]].add(row['lead'])
        day = row['publication_hint_not_incident_date']
        if day and row['signal'] in ('leg_signal','role_check'):
            for place in row['place_mentions'].split(','):
                if place:
                    groups['publication_day_and_place_hint',day+' '+place].add(row['lead'])

with (root/'possible_overlaps.csv').open('w',newline='') as out:
    writer = csv.writer(out)
    writer.writerow(['basis','key','article_count','leads_for_manual_comparison'])
    for (kind,key), leads in sorted(groups.items()):
        if len(leads)>1:
            writer.writerow([kind,key,len(leads),' '.join(sorted(leads))])
print(dict(counts), flush=True)
print('Possible overlap groups for review',dict(Counter(k for (k,_),v in groups.items() if len(v)>1)))
