"""Turn retrieved passages into screening fields. No raw text or personal names exported."""
import csv, re, json, hashlib, sys
from datetime import date, datetime
from pathlib import Path
from collections import Counter, defaultdict
from scan_sources import inventory, base as root

out = root / 'verification'
aliases = {}
for row in (out/'places.tsv').read_text().splitlines():
    place, words = row.split('\t')
    for w in [place.replace('-', ' ')]+words.split():
        aliases[w.lower().replace('_',' ')] = place
place_re = re.compile(r'(?<![a-zA-Z\u0900-\u097f])('+'|'.join(map(re.escape, sorted(aliases,key=len,reverse=True)))+r')(?![a-zA-Z\u0900-\u097f])', re.I)
wound = re.compile(r'पैर|पाँव|पांव|घुटन[ेा]|जांघ|टांग|\b(?:legs?|knees?|thighs?|calf|ankles?)\b',re.I)
shot = re.compile(r'गोली|गोलियां|गोिी|\b(?:shot|gunshot|bullet|bullets|gunfire)\b',re.I)
police = re.compile(r'पुलिस|एसटीएफ|मुठभे[डड़]|\b(?:police|cops?|stf|encounters?)\b',re.I)
actor = re.compile(r'आरोपी|बदमाश|लुटेर|अभियुक्त|तस्कर|शातिर|चोर|गोकश|अपराधी|वांछित|\b(?:accused|suspects?|arrested|robbers?|criminals?)\b',re.I)
officer = re.compile(r'सिपाही|दारोगा|दरोगा|कांस्टेबल|पुलिसकर्मी|\b(?:constable|policeman|officer|cop)\b',re.I)
dates = [('%d %b %Y',r'\d{1,2} [A-Za-z]{3} 20\d\d'),('%b %d, %Y',r'[A-Za-z]{3} \d{1,2}, 20\d\d'),('%d %B %Y',r'\d{1,2} [A-Za-z]+ 20\d\d'),('%Y-%m-%d',r'20\d\d-\d\d-\d\d')]


def published(lines):
    for line in lines:
        if not re.search('Updated|Published|IST|प्रकाशित|अपडेट',line,re.I):
            continue
        for fmt, regex in dates:
            for d in re.findall(regex,line):
                try:
                    day = datetime.strptime(d,fmt).date()
                    if date(2017,1,1)<=day<=date(2026,12,26):
                        return str(day)
                except ValueError:
                    pass
    return ''


def extract(text):
    lines=[l for l in text.splitlines() if re.match(r'^L\d+(@P[0-9-]+)?: .+',l) and '【' not in l and '"_id"' not in l]
    lines=[l for l in lines if len(l)>10]
    if not lines:
        return ['no_passage','','','','','']
    body=' '.join(lines)
    places = list(dict.fromkeys(aliases[m.lower()] for m in place_re.findall(body)))
    loc = ','.join(places[:4])
    day = published(lines)
    hits=[]
    for line in lines:
        for m in wound.finditer(line):
            context=line[max(0,m.start()-70):m.end()+70]
            if shot.search(context):
                hits.append((line.split(':')[0],context))
    if hits and police.search(body) and actor.search(body):
        code='role_check' if any(officer.search(c) for _,c in hits) else 'leg_signal'
    elif hits:
        code='context_check'
    elif shot.search(body) and police.search(body):
        code='injury_check'
    else:
        code='other_text'
    side = set()
    for _,c in hits:
        if re.search(r'बाए|बायें|बांए|बाएं|\bleft (?:leg|knee)',c,re.I):
            side.add('L')
        if re.search(r'दाहिने|दाएं|दायें|दाहिन|\bright (?:leg|knee)',c,re.I):
            side.add('R')
    sample = next((l for l in lines if l.split(':')[0] in {h[0] for h in hits}),'')
    phrase = re.sub(r'^L[^:]+: |\s+','',sample).lower()
    fingerprint = hashlib.sha256(phrase.encode()).hexdigest()[:20] if len(phrase)>65 else ''
    return [code,day,loc,','.join(dict.fromkeys(h for h,_ in hits))[:56],''.join(sorted(side)),fingerprint]


def refs():
    return {min(rows,key=lambda x:'LIUE'.index(x[1]))[0]:url for url,rows in inventory().items()}


def screen(path):
    data={}
    for file in (path/'texts').glob('*.json'):
        data.update(json.loads(file.read_text()))
    for file in (path/'official').glob('*'):
        data[file.name]=file.read_text()
    urls=refs()
    if data.keys()-urls.keys():
        raise ValueError('Unknown reference')
    with (out/'screen.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(['ref','signal','publication_hint','place_mentions','passage_lines','side_hint','passage_key'])
        stat=Counter()
        for key in sorted(urls):
            fields=extract(data[key]) if key in data else ['unread']+['']*5
            stat[fields[0]]+=1
            w.writerow([key]+fields)
        print(stat)


if __name__=='__main__':
    screen(Path(sys.argv[1]))
