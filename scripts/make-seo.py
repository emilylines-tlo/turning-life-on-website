#!/usr/bin/env python3
"""Search-engine basics for every public page.

Run after adding or renaming a page:  python3 scripts/make-seo.py

It does three things, and nothing a visitor sees:
  1. Stamps a block between <!--SEO--> and <!--/SEO--> into each page's
     <head>: the page's preferred address (canonical) and the title,
     description and picture used when someone shares the link.
     The home page also gets a short JSON-LD description of Turning Life On
     as a Massachusetts nonprofit, which search engines read.
  2. Writes sitemap.xml, the list of pages search engines should index.
  3. Writes robots.txt, which points search engines at the sitemap.

Titles and descriptions come from each page's own <title> and
<meta name="description">, so edit those, then run this again.
Redirect pages (marked noindex) and placeholders are left out on purpose.
"""
import html, json, re, subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://www.turninglifeon.org/"
DEFAULT_IMAGE = "assets/img/about-hero.jpg"

# Public pages, in the order they appear in the sitemap, with the picture
# shown when the link is shared.
PAGES = {
    "index.html": DEFAULT_IMAGE,
    "about.html": "assets/img/governor-healey-signing.jpg",
    "communities.html": "assets/img/communities-hero.jpg",
    "learn.html": "assets/img/learn-hero.jpg",
    "get-involved.html": "assets/img/get-involved-hero.jpg",
    "events.html": "assets/img/events-hero.jpg",
    "support.html": DEFAULT_IMAGE,
    "screenings.html": "assets/img/your-attention-please.jpg",
    "community-grants/index.html": DEFAULT_IMAGE,
    "smartphone-alternatives/index.html": DEFAULT_IMAGE,
    "privacy/index.html": DEFAULT_IMAGE,
}

ORG = {
    "@context": "https://schema.org",
    "@type": "NGO",
    "name": "Turning Life On",
    "alternateName": "TLO",
    "url": SITE,
    "logo": SITE + "assets/img/logo.png",
    "description": ("Massachusetts nonprofit coalition of parent-led groups working for "
                    "healthier technology norms in families, schools and communities: "
                    "phone-free schools, safer social media, distraction-free learning "
                    "and a pause on AI for students."),
    "foundingDate": "2017",
    "areaServed": {"@type": "State", "name": "Massachusetts"},
    "address": {"@type": "PostalAddress", "addressLocality": "Concord",
                "addressRegion": "MA", "addressCountry": "US"},
    "email": "info@turninglifeon.org",
    "nonprofitStatus": "Nonprofit501c3",
    "sameAs": ["https://www.instagram.com/tlo_turninglifeon/",
               "https://www.facebook.com/turninglifeon",
               "https://papa.fournorms.com/turning-life-on"],
}


def url_for(path):
    if path == "index.html":
        return SITE
    if path.endswith("/index.html"):
        return SITE + path[: -len("index.html")]
    return SITE + path


def meta(s, name):
    m = re.search(r'<meta name="%s" content="([^"]*)"' % name, s)
    return html.unescape(m.group(1)) if m else ""


def block(path, s):
    title = html.unescape(re.search(r"<title>(.*?)</title>", s, re.S).group(1)).strip()
    desc = meta(s, "description")
    url = url_for(path)
    img = SITE + PAGES[path]
    e = lambda v: html.escape(v, quote=True)
    lines = [
        "<!--SEO-->",
        f'<link rel="canonical" href="{e(url)}">',
        '<meta property="og:site_name" content="Turning Life On">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:url" content="{e(url)}">',
        f'<meta property="og:title" content="{e(title)}">',
    ]
    if desc:
        lines.append(f'<meta property="og:description" content="{e(desc)}">')
    lines += [f'<meta property="og:image" content="{e(img)}">',
              '<meta name="twitter:card" content="summary_large_image">']
    if path == "index.html":
        lines.append('<script type="application/ld+json">' + json.dumps(ORG) + "</script>")
    lines.append("<!--/SEO-->")
    return "\n".join(lines)


def last_changed(path):
    out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", path],
                         cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return out or date.today().isoformat()


def main():
    for path in PAGES:
        f = ROOT / path
        s = f.read_text(encoding="utf-8")
        new = block(path, s)
        if "<!--SEO-->" in s:
            s = re.sub(r"<!--SEO-->.*?<!--/SEO-->", lambda m: new, s, flags=re.S)
        else:
            s = s.replace("</head>", new + "\n</head>", 1)
        f.write_text(s, encoding="utf-8")

    urls = "\n".join(
        f"  <url><loc>{url_for(p)}</loc><lastmod>{last_changed(p)}</lastmod></url>"
        for p in PAGES)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: " + SITE + "sitemap.xml\n", encoding="utf-8")
    print(f"Stamped {len(PAGES)} pages; wrote sitemap.xml and robots.txt")


if __name__ == "__main__":
    main()
