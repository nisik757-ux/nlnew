#!/usr/bin/env python3
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse
from collections import defaultdict, deque
import json,re,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
DIST=ROOT/'dist'
SITE='https://casinoelegance.nl'

class Parser(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.images=[]; self.h1=0; self.canon=[]; self.desc=[]; self.title=[]; self.in_title=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='a' and a.get('href'): self.links.append((a['href'],a.get('rel','')))
        if tag=='img' and a.get('src'): self.images.append(a['src'])
        if tag=='h1': self.h1+=1
        if tag=='link' and a.get('rel')=='canonical': self.canon.append(a.get('href',''))
        if tag=='meta' and a.get('name')=='description': self.desc.append(a.get('content',''))
        if tag=='title': self.in_title=True
    def handle_endtag(self,tag):
        if tag=='title': self.in_title=False
    def handle_data(self,data):
        if self.in_title: self.title.append(data.strip())

def route_for_file(f):
    return '/' if f==DIST/'index.html' else '/'+str(f.parent.relative_to(DIST)).replace('\\','/')+'/'

def target_for(href):
    clean=href.split('#')[0].split('?')[0]
    if not clean.startswith('/'): return None
    return DIST/'index.html' if clean=='/' else DIST/clean.strip('/')/'index.html'

errs=[]; titles={}; descs={}; graph=defaultdict(set); parsers={}
files=sorted(DIST.rglob('index.html'))
for f in files:
    text=f.read_text(encoding='utf-8'); p=Parser(); p.feed(text); rel=route_for_file(f); parsers[rel]=p
    expected=SITE+rel
    if p.h1!=1: errs.append(f'{rel}: expected 1 H1, got {p.h1}')
    if p.canon != [expected]: errs.append(f'{rel}: canonical {p.canon!r}, expected {expected}')
    if not p.desc or not p.desc[0].strip(): errs.append(f'{rel}: missing meta description')
    title=''.join(p.title).strip()
    if not title: errs.append(f'{rel}: missing title')
    if len(title)>70: errs.append(f'{rel}: title unnecessarily long ({len(title)})')
    if title in titles: errs.append(f'duplicate title: {rel} and {titles[title]}')
    titles[title]=rel
    if p.desc:
        d=p.desc[0].strip()
        if len(d)>170: errs.append(f'{rel}: description unnecessarily long ({len(d)})')
        if d in descs: errs.append(f'duplicate description: {rel} and {descs[d]}')
        descs[d]=rel
    for href,rell in p.links:
        if href.startswith(('#','mailto:','tel:','http://','https://')): continue
        if href.startswith('/go/'):
            if not re.fullmatch(r'/go/smartlink/[a-z0-9-]+/[a-z0-9-]+/',href): errs.append(f'{rel}: malformed affiliate route {href}')
            if 'sponsored' not in rell or 'nofollow' not in rell: errs.append(f'{rel}: affiliate rel must include sponsored nofollow')
            continue
        if href.startswith('/'):
            t=target_for(href)
            if not t or not t.exists(): errs.append(f'{rel}: broken internal link {href}')
            else: graph[rel].add(route_for_file(t))
    for src in p.images:
        if src.startswith('/'):
            fp=DIST/src.lstrip('/')
            if not fp.exists(): errs.append(f'{rel}: missing image {src}')
    for blob in re.findall(r'<script type="application/ld\+json">(.*?)</script>',text,re.S):
        try: json.loads(blob)
        except Exception as e: errs.append(f'{rel}: invalid JSON-LD: {e}')
    if re.search(r'href="[^"]+\.html(?:[?#"]|$)',text): errs.append(f'{rel}: public .html link found')
    if 'track.smartlink-gh.site' in text: errs.append(f'{rel}: raw affiliate URL leaked into indexable HTML')
    for bad in ['Googlebot','money pages','eerste site','SEO- of gebruikersvoorsprong']:
        if bad in text: errs.append(f'{rel}: internal/editorial implementation wording leaked: {bad}')

# Every indexable page must be reachable from home through crawlable internal links.
seen={'/'}; q=deque(['/'])
while q:
    r=q.popleft()
    for nxt in graph[r]:
        if nxt not in seen: seen.add(nxt); q.append(nxt)
for rel in sorted(set(parsers)-seen): errs.append(f'orphan page not reachable from home: {rel}')

for req in ['robots.txt','sitemap.xml','site.webmanifest','404.html','assets/css/site.css','assets/js/site.js','assets/img/favicon.ico','assets/img/favicon.svg','assets/img/apple-touch-icon.png']:
    if not (DIST/req).exists(): errs.append('missing '+req)

sm_path=DIST/'sitemap.xml'
if sm_path.exists():
    try:
        root=ET.parse(sm_path).getroot()
        ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
        locs=[x.text for x in root.findall('s:url/s:loc',ns)]
        expected=[SITE+route_for_file(f) for f in files]
        if len(locs)!=len(files): errs.append(f'sitemap URL count {len(locs)} != page count {len(files)}')
        if set(locs)!=set(expected): errs.append('sitemap URL set differs from indexable pages')
    except Exception as e: errs.append(f'invalid sitemap XML: {e}')

# Content floor: avoids accidentally shipping thin target pages after edits.
from src.data.pages import PAGES
for pg in PAGES:
    text=' '.join([pg.get('lead','')] + [x for _,ps in pg.get('sections',[]) for x in ps] + [a for _,a in pg.get('faq',[])])
    wc=len(re.findall(r"\b[\wÀ-ÿ’'-]+\b",text))
    if pg['type']=='home' and wc<1000: errs.append(f'home content too thin: {wc} words')
    if pg['type']=='money' and wc<800: errs.append(f'/{pg["slug"]}/ money content too thin: {wc} words')

print(f'Checked {len(files)} indexable pages; {len(seen)} reachable from home')
if errs:
    for e in errs: print('ERROR:',e)
    sys.exit(1)
print('QA PASS: crawl graph, metadata, canonicals, H1, links, images, JSON-LD, sitemap, clean URLs, affiliate markup and content floors are valid')
