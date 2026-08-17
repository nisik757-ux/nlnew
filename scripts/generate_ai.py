#!/usr/bin/env python3
"""Build-time OpenAI helper. The live website never calls OpenAI.

Examples after copying .env.example to .env:
  python3 scripts/generate_ai.py text --keyword "mastercard casino" --brief brief.txt --out draft.txt
  python3 scripts/generate_ai.py image --slug mastercard-casino --title "Mastercard casino"
  python3 scripts/generate_ai.py batch-images

`batch-images` creates editorial hero WebP files for homepage + the 10 money pages.
The build automatically uses an AI hero when that file exists, otherwise the bundled SVG remains the fallback.
"""
import os,argparse,base64,sys
from pathlib import Path
from dotenv import load_dotenv

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.data.pages import PAGES
load_dotenv(ROOT/'.env')
EDITORIAL="""Je bent redacteur van CasinoElegance.nl, een Nederlandstalige editorial site over casino-betaalmethoden.
Schrijf natuurlijk Nederlands: concreet, ritmisch en zonder generieke AI-openingen. Geen keyword stuffing, geen opgeblazen adjectieven en geen herhalende conclusie.
Verzin NOOIT operatorfeiten, bonussen, licenties, betaalondersteuning, minimumstortingen, limieten of verwerkingstijden.
Gebruik alleen feiten die expliciet in de brief staan. Als iets ontbreekt, benoem dat het per operator verschilt of laat het weg.
Schrijf voor een volwassen lezer die storting én withdrawal wil begrijpen. Commerciële intentie mag zichtbaar zijn, maar geen verkooppraatje.
"""

def get_client():
    from openai import OpenAI
    key=os.getenv('OPENAI_API_KEY')
    if not key:
        raise SystemExit('OPENAI_API_KEY ontbreekt. Zet hem alleen in .env, nooit in GitHub.')
    return OpenAI(api_key=key)

def gen_text(keyword,brief):
    model=os.getenv('OPENAI_TEXT_MODEL','gpt-5.6')
    prompt=EDITORIAL+f"\n\nPrimair zoekwoord: {keyword}\n\nFeiten en brief:\n{brief}\n\nSchrijf een volledige conceptpagina met natuurlijke H2-structuur, korte alinea’s, concrete vergelijkingen en FAQ. Geen Markdown-tabellen tenzij tabeldata expliciet in de brief staat."
    r=get_client().responses.create(model=model,input=prompt)
    return r.output_text

def gen_image(slug,title):
    model=os.getenv('OPENAI_IMAGE_MODEL','gpt-image-2')
    prompt=f"""Premium Dutch editorial illustration for Casino Elegance. Topic: {title}.
Refined European financial-comparison publication aesthetic, abstract payment interface, tactile paper-like forms, clean geometry, subtle architectural shapes, soft natural depth, generous negative space.
Warm ivory, deep forest green and restrained terracotta accents. Sophisticated, calm and trustworthy, not flashy.
No people, no roulette, no slot machine, no chips, no coins, no logos, no trademarks, no readable text, no fake UI labels. Wide hero composition."""
    r=get_client().images.generate(model=model,prompt=prompt,size='1536x1024')
    raw=base64.b64decode(r.data[0].b64_json)
    png=ROOT/'assets'/'img'/f'{slug}-ai-hero.png'
    webp=ROOT/'assets'/'img'/f'{slug}-ai-hero.webp'
    png.write_bytes(raw)
    from PIL import Image
    with Image.open(png) as im:
        im.convert('RGB').save(webp,'WEBP',quality=86,method=6)
    png.unlink(missing_ok=True)
    return webp

def batch_images():
    targets=[p for p in PAGES if p['type'] in ('home','money')]
    for i,p in enumerate(targets,1):
        slug=p['slug'] or 'home'
        out=gen_image(slug,p['h1'])
        print(f'[{i}/{len(targets)}] {out.relative_to(ROOT)}')
    print('Done. Run: python3 build.py && python3 scripts/qa.py')

def main():
    ap=argparse.ArgumentParser(); sp=ap.add_subparsers(dest='cmd',required=True)
    t=sp.add_parser('text'); t.add_argument('--keyword',required=True); t.add_argument('--brief',required=True); t.add_argument('--out')
    i=sp.add_parser('image'); i.add_argument('--slug',required=True); i.add_argument('--title',required=True)
    sp.add_parser('batch-images')
    a=ap.parse_args()
    if a.cmd=='text':
        txt=gen_text(a.keyword,Path(a.brief).read_text(encoding='utf-8'))
        if a.out: Path(a.out).write_text(txt,encoding='utf-8')
        else: print(txt)
    elif a.cmd=='image':
        print(gen_image(a.slug,a.title))
    else: batch_images()
if __name__=='__main__': main()
