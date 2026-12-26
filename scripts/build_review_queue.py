"""Build review queues without promoting article signals to incidents."""
import csv
from collections import defaultdict
from pathlib import Path
from scan_sources import inventory, base

def main():
    source = base / 'verification/checkpoints'
    out = base / 'verification/review'
    out.mkdir(parents=True, exist_ok=True)
    refs = {min(rows,key=lambda x:'LIUE'.index(x[1]))[0]:url
            for url,rows in inventory().items()}
    groups = defaultdict(list)
    rows = []
    for file in sorted(source.glob('*.csv')):
        if file.name in ('inventory.csv','summary.csv'):
            continue
        with file.open() as f:
            for row in csv.DictReader(f):
                rows.append(row)
                if row['body_sha256']:
                    groups[row['body_sha256']].append(row['lead'])
    with (out/'candidates.csv').open('w') as f, (out/'alternative.csv').open('w') as alt:
        w = csv.writer(f)
        a = csv.writer(alt)
        w.writerow(['lead','source_url','signal','publication_hint_not_incident_date','exact_body_matches','verification_status'])
        a.writerow(['lead','source_url','reason','next_action'])
        seen = set()
        for row in rows:
            ref = row['lead']
            seen.add(ref)
            status = row['status']
            if status in ('leg_and_fire','fire_only'):
                w.writerow([ref,refs[ref],status,row['publication_hint'],' '.join(groups.get(row['body_sha256'],[])),'unverified'])
            elif status.startswith(('http_','robots_')) or status in ('fetch_error','short'):
                a.writerow([ref,refs[ref],status,'find permitted independent or official source'])
        for ref,url in refs.items():
            if ref not in seen:
                a.writerow([ref,url,'manual_inventory','review source or official record'])
    print('Review queues written; no verified incidents created')

if __name__ == '__main__':
    main()
