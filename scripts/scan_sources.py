"""Screen links for review. Never promote matches to verified incidents."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from html.parser import HTMLParser
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from urllib.error import HTTPError
import csv, hashlib, re, time, random, sys

base = Path(__file__).resolve().parents[1]
raw = base / "research/raw/2026-12-26"
out = base / "scan"
agent = "UPEncounterResearch/1.0 (+https://github.com/afsalkhanmdt/up-police-encounter-tracker)"
allowed = set("""amarujala.com livehindustan.com jagran.com timesofindia.indiatimes.com
navbharattimes.indiatimes.com abplive.com hindi.oneindia.com aajtak.in amritvichar.com
24ghanteonline.com raftaar.in prabhasakshi.com todaynewsindia.com hindi.dynamitenews.com
poojanews.com tv9hindi.com asianewsservice.com ndtv.in samarsaleel.com breakingtube.com
navbharatlive.com yugjagran.com khaskhabar.com hindustantimes.com bharatdeep.com
indianexpress.com thehindu.com newindianexpress.com news18.com ndtv.com""".split())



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
            print(f'PROGRESS {_progress_done}/{_progress_total} ({pct:.1f}%) | elapsed {elapsed:.0f}s | deferred {_progress_counts["deferred"]} | outcomes {dict(_progress_counts)}', flush=True)

def inventory():
    items = defaultdict(list)
    for f in sorted(raw.glob('20*-*.md')) + sorted(raw.glob('backfill/sources-*.md')):
        for i, line in enumerate(f.read_text().splitlines(), 1):
            for url in re.findall(r'<(https?://[^>]+)>', line):
                if line.startswith('|'):
                    fields = [x.strip() for x in line.split('|')]
                    ref, flag = fields[1], fields[5]
                else:
                    ref = f'{f.stem}:{i}'
                    flag = 'L' if re.search(r'\blegs?\b|पैर|घुटन', line, re.I) else 'U'
                items[url].append((ref, flag))
    return items


def classify(body):
    s = re.sub(r'\s+', ' ', body.lower())
    firing = r'गोली|फायरिंग|मुठभेड़|\bshot\b|bullet|gunshot'
    leg = r'पैर|घुटन[ेा]|टांग|\b(?:legs?|knees?|thighs?|calf|ankle)\b'
    police = r'पुलिस|एसटीएफ|\b(?:police|cops?|stf)\b'
    matches = [m for m in re.finditer(leg, s)
               if re.search(firing, s[max(0,m.start()-65):m.end()+65])]
    if len(s) < 180:
        return 'short'
    if not re.search(police, s):
        return 'no_police_hit'
    if matches:
        return 'leg_and_fire'
    return 'fire_only' if re.search(firing, s) else 'other'


class Body(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = self.p = 0
        self.parts = []
        self.day = ''

    def handle_starttag(self, tag, attrs):
        if tag in ('script','style','nav','footer','aside','noscript'):
            self.skip += 1
        if tag == 'p':
            self.p = 1
        d = dict(attrs)
        if tag == 'meta' and d.get('property') == 'article:published_time':
            self.day = (d.get('content') or '')[:10]

    def handle_endtag(self, tag):
        if tag in ('script','style','nav','footer','aside','noscript'):
            self.skip = max(0,self.skip-1)
        if tag == 'p':
            self.p = 0

    def handle_data(self, data):
        if self.p and not self.skip:
            self.parts.append(data)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def get(url):
    req = Request(url, headers={'User-Agent': agent, 'Accept':'text/html,text/plain'})
    with build_opener(NoRedirect).open(req, timeout=10) as r:
        return r.read(3000000).decode('utf8', 'replace')


def scan(pair):
    host, urls = pair
    target = out/(host+'.csv')
    checkpoint = base/'verification/checkpoints'/(host+'.csv')
    previous = {}
    if checkpoint.exists():
        with checkpoint.open(newline='') as old:
            previous = {row['lead']: row for row in csv.DictReader(old) if row['status'] in ('short','no_police_hit','leg_and_fire','fire_only','other','robots_disallow')}
    print(f'{host}: {len(urls)} sources, {len(previous)} saved results', flush=True)
    with target.open('w', newline='') as f:
        w = csv.writer(f)
        original = w
        original_file = f
        class Tracked:
            def writerow(self, row):
                original.writerow(row)
                if row[0] != 'lead':
                    original_file.flush()
                    progress(row[1])
        w = Tracked()
        w.writerow(['lead','status','publication_hint','body_sha256'])
        robots = {}
        delay = 1.5
        stopped = False
        deadline = time.monotonic() + 2400
        for n, (flag, ref, url) in enumerate(sorted(urls, key=lambda x:('LIUE'.index(x[0]),x[1])), 1):
            if n % 25 == 0:
                print(f'{host}: {n}/{len(urls)}', flush=True)
            if ref in previous:
                row = previous[ref]
                w.writerow([row[k] for k in ('lead','status','publication_hint','body_sha256')])
                f.flush()
                continue
            if stopped or time.monotonic() > deadline:
                w.writerow([ref,'deferred','',''])
                continue
            origin = 'https://' + urlsplit(url).netloc
            if origin not in robots:
                rp = RobotFileParser()
                try:
                    rp.parse(get(origin+'/robots.txt').splitlines())
                except HTTPError as e:
                    if e.code == 404:
                        rp.parse([])
                    else:
                        rp = None
                except Exception:
                    rp = None
                robots[origin] = rp
            rp = robots[origin]
            if rp is None or not rp.can_fetch(agent,url):
                w.writerow([ref,'robots_unknown' if rp is None else 'robots_disallow','',''])
                continue
            delay = max(delay, rp.crawl_delay(agent) or 0)
            rate = rp.request_rate(agent)
            if rate:
                delay = max(delay, rate.seconds/max(rate.requests,1))
            time.sleep(delay + random.uniform(0,.25))
            try:
                parser = Body()
                parser.feed(get(url))
                body = ' '.join(parser.parts)
                day = parser.day if re.fullmatch(r'20\d\d-\d\d-\d\d',parser.day) else ''
                w.writerow([ref,classify(body),day,hashlib.sha256(body.encode()).hexdigest() if body else ''])
            except HTTPError as e:
                w.writerow([ref,'http_'+str(e.code),'',''])
                stopped = e.code in (403,429,503)
            except Exception:
                w.writerow([ref,'fetch_error','',''])
            f.flush()


if __name__ == '__main__':
    items = inventory()
    if len(items) != 17750:
        raise ValueError('Review inventory change')
    out.mkdir(exist_ok=True)
    groups = defaultdict(list)
    with (out/'inventory.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['lead','other_refs','host','flag','route'])
        for url, refs in items.items():
            u = urlsplit(url)
            h = (u.hostname or '').removeprefix('www.')
            ref, flag = min(refs, key=lambda x:'LIUE'.index(x[1]))
            eligible = (h in allowed and u.netloc in (h,'www.'+h) and u.scheme=='https'
                        and not u.query and not u.fragment and url.isascii())
            if eligible:
                groups[h].append((flag,ref,url))
            w.writerow([ref,' '.join(x for x,_ in refs if x!=ref),h,flag,'screen' if eligible else 'manual'])
    print('Inventory',len(items),'eligible',sum(map(len,groups.values())),flush=True)
    _progress_total = sum(map(len,groups.values()))
    if '--inventory' not in sys.argv:
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(scan,sorted(groups.items(),key=lambda p:-len(p[1]))))
