"""Extract review hints, never verified incidents. Respect robots and rate limits."""
import csv, re, time, hashlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from urllib.error import HTTPError
from scan_sources import base, get, Body, agent, allowed
from evidence import extract

folder = base/'verification/review'
fields = ['lead','source_url','retrieval_status','signal','publication_hint_not_incident_date','place_mentions','passage_lines','side_hint','passage_key','body_sha256','incident_date','district_confirmed','police_station','people_injured','verification_status']


from threading import Lock
_progress_lock = Lock()
_progress_total = 0
_progress_done = 0
_progress_counts = defaultdict(int)
_progress_start = time.monotonic()
def progress(status):
    global _progress_done
    with _progress_lock:
        _progress_done += 1
        _progress_counts[status] += 1
        if _progress_done % 25 == 0 or _progress_done == _progress_total:
            elapsed = max(time.monotonic()-_progress_start, 0.001)
            pct = 100*_progress_done/max(_progress_total,1)
            print(f'PROGRESS {_progress_done}/{_progress_total} ({pct:.1f}%) | elapsed {elapsed:.0f}s | outcomes {dict(_progress_counts)}', flush=True)

def process(pair):
    host, rows = pair
    robots = {}
    delay = 1.5
    deadline = time.monotonic()+1800
    stopped = False
    results = []
    for row in rows:
        if results: progress(results[-1]['retrieval_status'])
        ref,url = row['lead'],row['source_url']
        result = dict.fromkeys(fields,'')
        result.update(lead=ref,source_url=url,verification_status='unverified')
        results.append(result)
        if stopped or time.monotonic()>deadline:
            result['retrieval_status']='deferred'
            continue
        u=urlsplit(url)
        if host not in allowed or u.scheme!='https' or u.netloc not in (host,'www.'+host) or u.query or u.fragment:
            result['retrieval_status']='manual'
            continue
        origin='https://'+u.netloc
        if origin not in robots:
            rp=RobotFileParser()
            try:
                rp.parse(get(origin+'/robots.txt').splitlines())
            except HTTPError as e:
                if e.code==404: rp.parse([])
                else: rp=None
            except Exception: rp=None
            robots[origin]=rp
        rp=robots[origin]
        if rp is None or not rp.can_fetch(agent,url):
            result['retrieval_status']='robots_unknown' if rp is None else 'robots_disallow'
            continue
        delay=max(delay,rp.crawl_delay(agent) or 0)
        rate=rp.request_rate(agent)
        if rate: delay=max(delay,rate.seconds/max(rate.requests,1))
        time.sleep(delay)
        try:
            p=Body()
            p.feed(get(url))
            body=' '.join(p.parts)
            lines='\n'.join('L%d: %s'%(i,re.sub(r'\s+',' ',part)) for i,part in enumerate(p.parts,1))
            signal,day,loc,passages,side,key=extract(lines)
            result.update(retrieval_status='retrieved',signal=signal,publication_hint_not_incident_date=p.day or day,place_mentions=loc,passage_lines=passages,side_hint=side,passage_key=key,body_sha256=hashlib.sha256(body.encode()).hexdigest() if body else '')
        except HTTPError as e:
            result['retrieval_status']='http_'+str(e.code)
            stopped=e.code in (403,429,503)
        except Exception:
            result['retrieval_status']='fetch_or_extract_error'
    if results: progress(results[-1]['retrieval_status'])
    return results

def main():
    global _progress_total
    groups=defaultdict(list)
    target=folder/'extracted.csv'
    previous={}
    if target.exists():
        with target.open() as f:
            previous={r['lead']:r for r in csv.DictReader(f) if r['retrieval_status']=='retrieved'}
    with (folder/'candidates.csv').open() as f:
        for row in csv.DictReader(f):
            if row['lead'] in previous and previous[row['lead']]['source_url'] != row['source_url']:
                raise ValueError("Source changed for cached lead "+row['lead'])
            if row['lead'] not in previous:
                host=(urlsplit(row['source_url']).hostname or '').removeprefix('www.')
                groups[host].append(row)
    _progress_total = sum(map(len,groups.values()))
    print(f'Reused {len(previous)} retrieved articles. Queued {_progress_total} attempts.', flush=True)
    with target.open('w') as f:
        w=csv.DictWriter(f,fieldnames=fields)
        w.writeheader()
        w.writerows(previous.values())
        with ThreadPoolExecutor(6) as pool:
            for rows in pool.map(process,groups.items()):
                w.writerows(rows)
                f.flush()

if __name__=='__main__': main()
