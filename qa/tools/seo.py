"""Search basics shared by every generated page: the <head> (title, description, canonical, Open Graph, Twitter,
JSON-LD), plus robots.txt and sitemap.xml. Used by make_layouts.py; nothing here is edited by hand in the pages.

Canonical host: https://www.mysurveyday.com, every path with a trailing slash. The homepage is its own canonical;
/emergency-plan/ redirects to it (301, vercel.json) until there's a separate page for every tool."""
import datetime, html, json, os, re

SITE = "https://www.mysurveyday.com"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OG_IMAGE = SITE + "/assets/og.png"
LOGO = SITE + "/assets/logo-512.png"
NAME = "Surveyday"
PAGES = []  # (path, priority) of every public, indexable page, collected as pages are written

ICON = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='9' fill='%230b5a43'/%3E%3Cpath d='M16 6.5l7.5 2.8v5.9c0 4.8-3.3 7.9-7.5 8.8-4.2-.9-7.5-4-7.5-8.8V9.3z' fill='none' stroke='white' stroke-width='2.2' stroke-linejoin='round'/%3E%3Cpath d='M12.6 15.4l2.4 2.4 4.4-4.4' fill='none' stroke='%23efb047' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E"

ORG = {"@type": "Organization", "@id": SITE + "/#org", "name": NAME, "url": SITE + "/", "logo": LOGO,
       "description": "Independent company that helps Florida assisted living facilities prepare their emergency plans. Not affiliated with AHCA or any county emergency management office.",
       "areaServed": {"@type": "State", "name": "Florida"}}

SOFTWARE = {"@type": "SoftwareApplication", "@id": SITE + "/#app", "name": "Surveyday CEMP Builder",
            "applicationCategory": "BusinessApplication", "operatingSystem": "Web browser",
            "description": "Builds a Florida assisted living facility's Comprehensive Emergency Management Plan (CEMP) for its county's reviewers, with a free facility snapshot to start.",
            "url": SITE + "/", "publisher": {"@id": SITE + "/#org"}, "areaServed": {"@type": "State", "name": "Florida"},
            "offers": [
                {"@type": "Offer", "name": "Founding member", "price": "199.00", "priceCurrency": "USD", "description": "Per facility, per year, for the first 100 facilities",
                 "priceSpecification": {"@type": "UnitPriceSpecification", "price": "199.00", "priceCurrency": "USD", "unitText": "facility per year", "billingDuration": "P1Y"}},
                {"@type": "Offer", "name": "Standard", "price": "299.00", "priceCurrency": "USD", "description": "Per facility, per year",
                 "priceSpecification": {"@type": "UnitPriceSpecification", "price": "299.00", "priceCurrency": "USD", "unitText": "facility per year", "billingDuration": "P1Y"}}]}


def crumbs(*items):
    """BreadcrumbList from (name, path) pairs, starting after Home"""
    full = [("Home", "/")] + list(items)
    return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate(full)]}


def faq(details_html):
    """FAQPage from <details><summary>Q</summary><p>A</p></details> blocks"""
    qs = []
    for q, a in re.findall(r"<details><summary>(.*?)</summary>(.*?)</details>", details_html, re.S):
        txt = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()
        qs.append({"@type": "Question", "name": txt(q), "acceptedAnswer": {"@type": "Answer", "text": txt(a)}})
    return {"@type": "FAQPage", "mainEntity": qs}


def head(path, title, desc, ld=(), noindex=False, extra_css=("/assets/home.css",), og_type="website"):
    assert len(desc) <= 175, f"description too long for {path}: {len(desc)}"
    url = SITE + path
    if not noindex:
        PAGES.append(path)
    e = lambda s: html.escape(s, quote=True)
    graph = {"@context": "https://schema.org", "@graph": [ORG] + [x for x in ld if x]}
    css = "".join(f'<link rel="stylesheet" href="{c}">\n' for c in extra_css)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{'<meta name="robots" content="noindex">' if noindex else '<meta name="robots" content="index,follow,max-image-preview:large">'}
<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{OG_IMAGE}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Surveyday: emergency plans for Florida assisted living">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{OG_IMAGE}">
<meta name="theme-color" content="#f6f7f4">
<link rel="icon" href="{ICON}">
<link rel="apple-touch-icon" href="/assets/logo-180.png">
<link rel="preload" href="/fonts/gelasio.woff" as="font" type="font/woff" crossorigin>
<link rel="preload" href="/fonts/dmsans.woff" as="font" type="font/woff" crossorigin>
<link rel="stylesheet" href="/assets/site.css">
{css}<script type="application/ld+json">{json.dumps(graph, separators=(",", ":"))}</script>
</head>
'''


def static_head(html_text, path, title, desc, ld=()):
    """Bring a hand-written page (privacy, terms) up to the same head: replaces everything between the managed markers"""
    block = head(path, title, desc, ld, extra_css=())
    inner = block[block.index("<title>"):block.index("</head>")].replace('<link rel="stylesheet" href="/assets/site.css">\n', "").replace('<link rel="preload" href="/fonts/gelasio.woff" as="font" type="font/woff" crossorigin>\n<link rel="preload" href="/fonts/dmsans.woff" as="font" type="font/woff" crossorigin>\n', "")
    managed = "<!-- seo:start (qa/tools/seo.py) -->\n" + inner + "<!-- seo:end -->\n"
    if "<!-- seo:start" in html_text:
        return re.sub(r"<!-- seo:start.*?<!-- seo:end -->\n", lambda m: managed, html_text, flags=re.S)
    t = re.sub(r"<title>.*?</title>(<meta name=\"robots\"[^>]*>)?", "", html_text, count=1, flags=re.S)
    t = re.sub(r'<link rel="icon"[^>]*>\n?', "", t, count=1)
    return t.replace('<meta name="viewport" content="width=device-width,initial-scale=1">', '<meta name="viewport" content="width=device-width,initial-scale=1">\n' + managed, 1)


def write_robots_and_sitemap(today=None):
    today = today or datetime.date.today().isoformat()
    open(os.path.join(ROOT, "robots.txt"), "w").write(
        "# Surveyday: every public page may be crawled; accounts and per-address snapshots are private or one-off.\n"
        "User-agent: *\nAllow: /\nDisallow: /account/\nDisallow: /snapshot/\nDisallow: /checkout/\nDisallow: /admin/\nDisallow: /api/\nDisallow: /cemp/\n\n"
        f"Sitemap: {SITE}/sitemap.xml\n")
    pri = lambda p: "1.0" if p == "/" else "0.9" if p in ("/pricing/", "/how-it-works/", "/counties/") else "0.8" if p.startswith("/counties/") or p in ("/eecp/", "/fire-plan/", "/generator-checklists/", "/licensing/") else "0.5"
    urls = "".join(f"  <url><loc>{SITE}{p}</loc><lastmod>{today}</lastmod><priority>{pri(p)}</priority></url>\n" for p in sorted(set(PAGES), key=lambda p: (p != "/", p)))
    open(os.path.join(ROOT, "sitemap.xml"), "w").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
    return len(set(PAGES))
