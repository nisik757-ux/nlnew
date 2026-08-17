
from pathlib import Path
from datetime import date
import json, re, shutil, sys
from xml.sax.saxutils import escape as xml_escape
from jinja2 import Environment, FileSystemLoader, select_autoescape
from src.data.pages import PAGES

ROOT=Path(__file__).resolve().parent
SRC=ROOT/'src'
DIST=ROOT/'dist'
SITE_URL='https://casinoelegance.nl'
SITE={'name':'Casino Elegance','url':SITE_URL,'lang':'nl-NL','year':2026}
TODAY='16 augustus 2026'
DATE_ISO='2026-08-16'

NAV=[
 ('Betaalmethoden','/betaalmethoden/'),
 ('Mastercard','/mastercard-casino/'),
 ('Google Pay','/google-pay-casino/'),
 ('Revolut','/revolut-casino/'),
 ('Keuzehulp','/betaalmethode-kiezen/')
]
page_by_slug={p['slug']:p for p in PAGES}

def canonical(slug):
    return SITE_URL + ('/' if not slug else f'/{slug}/')

def word_count(page):
    text=' '.join([page.get('lead','')] + [x for _,pars in page.get('sections',[]) for x in pars] + [q+' '+a for q,a in page.get('faq',[])])
    return len(re.findall(r"\b[\wÀ-ÿ’'-]+\b",text))

def schema_nodes(page):
    slug=page['slug']; canon=canonical(slug); og=SITE_URL+page.get('og','/assets/img/home-og.png')
    nodes=[
      {"@context":"https://schema.org","@type":"Organization","name":"Casino Elegance","url":SITE_URL+"/","logo":SITE_URL+"/assets/img/logo-mark.svg"},
      {"@context":"https://schema.org","@type":"WebSite","name":"Casino Elegance","url":SITE_URL+"/","inLanguage":"nl-NL"}
    ]
    nodes.append({"@context":"https://schema.org","@type":"WebPage","name":page['h1'],"description":page['description'],"url":canon,"inLanguage":"nl-NL","primaryImageOfPage":{"@type":"ImageObject","url":og}})
    if slug:
      crumbs=[{"@type":"ListItem","position":1,"name":"Home","item":SITE_URL+"/"}]
      if page['type'] in ('money','guide','hub') and slug != 'betaalmethoden':
        crumbs.append({"@type":"ListItem","position":2,"name":"Betaalmethoden","item":SITE_URL+"/betaalmethoden/"})
      crumbs.append({"@type":"ListItem","position":len(crumbs)+1,"name":page['h1'],"item":canon})
      nodes.append({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":crumbs})
    if page['type'] in ('money','guide','hub'):
      nodes.append({"@context":"https://schema.org","@type":"Article","headline":page['h1'],"description":page['description'],
        "datePublished":DATE_ISO,"dateModified":DATE_ISO,"inLanguage":"nl-NL",
        "author":{"@type":"Organization","name":"Casino Elegance Redactie"},
        "publisher":{"@type":"Organization","name":"Casino Elegance","logo":{"@type":"ImageObject","url":SITE_URL+"/assets/img/logo-mark.svg"}},
        "mainEntityOfPage":canon,"image":[og]})
    return nodes

def related_pages(page):
    return [page_by_slug[s] for s in page.get('context_links',[]) if s in page_by_slug][:4]

env=Environment(loader=FileSystemLoader(SRC/'templates'),autoescape=select_autoescape(['html','xml']))
env.globals.update(site=SITE,nav=NAV,canonical=canonical)

if DIST.exists(): shutil.rmtree(DIST)
DIST.mkdir(parents=True)
shutil.copytree(ROOT/'assets',DIST/'assets')

tpl=env.get_template('page.html')
for source_page in PAGES:
    page=dict(source_page)
    image_slug=page['slug'] or 'home'
    ai_hero=ROOT/'assets'/'img'/f'{image_slug}-ai-hero.webp'
    if ai_hero.exists(): page['hero']=f'/assets/img/{image_slug}-ai-hero.webp'
    outdir=DIST if not page['slug'] else DIST/page['slug']
    outdir.mkdir(parents=True,exist_ok=True)
    html=tpl.render(page=page,related=related_pages(source_page),today=TODAY,wc=word_count(source_page),
                    schema_nodes=schema_nodes(source_page),page_by_slug=page_by_slug)
    (outdir/'index.html').write_text(html,encoding='utf-8')

# 404
(DIST/'404.html').write_text(env.get_template('404.html').render(),encoding='utf-8')

# robots
(DIST/'robots.txt').write_text(
'User-agent: *\nAllow: /\nDisallow: /go/\nSitemap: https://casinoelegance.nl/sitemap.xml\n',encoding='utf-8')

# sitemap + images
sm=['<?xml version="1.0" encoding="UTF-8"?>',
'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
for p in PAGES:
    pr='1.0' if p['type']=='home' else ('0.9' if p['type']=='money' else '0.7')
    freq='weekly' if p['type'] in ('home','money') else 'monthly'
    img=SITE_URL+p.get('og','/assets/img/home-og.png')
    sm += ['<url>',f'<loc>{canonical(p["slug"])}</loc>',f'<lastmod>{DATE_ISO}</lastmod>',
           f'<changefreq>{freq}</changefreq>',f'<priority>{pr}</priority>',
           f'<image:image><image:loc>{xml_escape(img)}</image:loc><image:title>{xml_escape(p["h1"])}</image:title></image:image>','</url>']
sm.append('</urlset>')
(DIST/'sitemap.xml').write_text('\n'.join(sm),encoding='utf-8')

manifest={"name":"Casino Elegance","short_name":"Casino Elegance","start_url":"/","display":"standalone",
"background_color":"#f7f6f1","theme_color":"#102a2a",
"icons":[{"src":"/assets/img/icon-192.png","sizes":"192x192","type":"image/png"},
{"src":"/assets/img/icon-512.png","sizes":"512x512","type":"image/png"}]}
(DIST/'site.webmanifest').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')

(DIST/'.well-known').mkdir()
(DIST/'.well-known/security.txt').write_text(
'Contact: mailto:redactie@casinoelegance.nl\nPreferred-Languages: nl, en\nCanonical: https://casinoelegance.nl/.well-known/security.txt\n',encoding='utf-8')

print(f'Built {len(PAGES)} pages')
for p in PAGES:
    if p['type'] in ('home','money','guide','hub'):
        print(f'{p["slug"] or "/"}: {word_count(p)} body words')
