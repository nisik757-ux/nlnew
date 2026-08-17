# CasinoElegance.nl — final static production site

CasinoElegance.nl is a static-first Dutch editorial comparison site focused on casino payment methods. Public URLs never contain `.html`; physically every page is stored as a folder with `index.html`.

Examples:

- physical: `dist/mastercard-casino/index.html`
- public: `https://casinoelegance.nl/mastercard-casino/`

## What is included

- 28 indexable pages
- 10 focused payment money pages + homepage + supporting topical guides
- contextual internal linking, breadcrumbs, related guides, hub navigation and footer crawl graph
- no orphan indexable pages
- unique title, meta description, H1 and self-canonical on every page
- `Organization`, `WebSite`, `WebPage`, `BreadcrumbList` and `Article` JSON-LD where appropriate
- page-specific editorial hero art, 1200×630 Open Graph images, favicon, Apple icon and web manifest
- `robots.txt`, XML sitemap with image entries, custom 404 and `security.txt`
- restricted `/go/smartlink/<page>/<placement>/` affiliate route using a server-side 302
- `rel="sponsored nofollow"` on commercial links
- fixed affiliate destination; visitor input can never select a redirect domain
- no raw smartlink in indexable HTML
- no geo-blocking and no crawler-specific content
- responsive mobile-first design, minimal JavaScript and no external font/script dependency
- Nginx HTTPS config, security headers, asset caching and affiliate click logging
- automated QA for crawlability, orphans, broken links/images, metadata, canonicals, JSON-LD, sitemap, clean URLs and affiliate markup
- OpenAI build-time helper for text drafts and optional custom hero images; the live website never depends on an API call

## Local build

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 build.py
python3 scripts/qa.py
```

The deployable output is `dist/`.

## OpenAI API

Copy the environment template and insert the key locally/server-side. Never commit `.env`.

```bash
cp .env.example .env
nano .env
```

Defaults in this project:

```env
OPENAI_TEXT_MODEL=gpt-5.6
OPENAI_IMAGE_MODEL=gpt-image-2
```

The final Dutch texts are already bundled and do not require generation. The helper can create future editorial drafts from a factual brief:

```bash
python3 scripts/generate_ai.py text --keyword "mastercard casino" --brief brief.txt --out draft.txt
```

To replace the bundled abstract hero illustrations on the homepage and ten money pages with a coherent OpenAI-generated editorial image set:

```bash
python3 scripts/generate_ai.py batch-images
python3 build.py
python3 scripts/qa.py
```

Generated hero images are build-time assets. If the API is unavailable later, the live site is unaffected. If no generated WebP exists, the bundled SVG hero remains the fallback.

## Affiliate tracking

Fixed base destination:

`https://track.smartlink-gh.site/sl?id=654cf402045be0aa92e86eb9&pid=3935`

The browser only sees routes such as:

`/go/smartlink/mastercard-casino/main-card/`

Nginx sends a 302 and adds:

- `sub1=casinoelegance`
- `sub2=<landing-page-slug>`
- `sub3=nl`
- `sub4=<placement>`
- `sub5=payments`
- `sub6=<landing-page-slug>`

No name, email address or other direct personal identifier is placed in those SubID fields.

## Server launch order

These are the only external infrastructure/account steps.

1. Upload/clone the project to `/var/www/casinoelegance/`.
2. Point both `casinoelegance.nl` and `www.casinoelegance.nl` DNS to the server.
3. Build and QA:

```bash
cd /var/www/casinoelegance
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
./deploy/deploy.sh
```

4. Use `deploy/nginx-http-bootstrap.conf.example` temporarily to let Certbot issue the first certificate for both hostnames.
5. After the certificate exists, replace the bootstrap config with `deploy/nginx.conf.example` and reload Nginx.
6. Create or forward `redactie@casinoelegance.nl` so the published contact address receives mail.
7. Add `https://casinoelegance.nl/` to Google Search Console and submit `https://casinoelegance.nl/sitemap.xml`.

The final Nginx config assumes the standard Let's Encrypt paths:

- `/etc/letsencrypt/live/casinoelegance.nl/fullchain.pem`
- `/etc/letsencrypt/live/casinoelegance.nl/privkey.pem`

## Validation

Run at any time:

```bash
python3 scripts/qa.py
```

The checker requires:

- all 28 indexable pages reachable from the homepage
- no broken crawlable internal link
- no missing referenced image
- one correct H1 and self-canonical per page
- unique titles and descriptions
- valid JSON-LD and XML sitemap
- no public `.html` links
- no raw affiliate destination in page HTML
- correctly formatted sponsored affiliate routes
- minimum content depth on homepage and all ten target money pages

`deploy/nginx.conf.example` and the HTTP bootstrap config were syntax-tested against Nginx 1.26 before packaging.
