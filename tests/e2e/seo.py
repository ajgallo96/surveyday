"""Search foundation, county pages and tool guides (run with tests/e2e/devserver.mjs up, GATE=1):
     GATE=1 node tests/e2e/devserver.mjs &  python3 tests/e2e/seo.py
Suites:
  files     robots.txt and sitemap.xml: allow all, block account/snapshot, every indexable page listed exactly once
  heads     every page: its own www canonical with a trailing slash, a unique title and description, Open Graph and
            Twitter tags with the 1200x630 image, valid JSON-LD (Organization everywhere, SoftwareApplication with $199
            and $299 offers, FAQPage on pricing, BreadcrumbList on inner pages); no duplicate homepage
  counties  /counties/ lists all 67; each county page has its H1, updated date, office, submission, fee, documents and
            send-back reasons with sources, the statewide list, a snapshot box for that county and the disclaimer;
            unverified counties say so; linked from the snapshot and the footer
  guides    the four guides: what it is, steps, mistakes, sources on every line, waitlist form
  pricing   the fine print reads "Billed yearly. Cancel anytime before your renewal date."
  fresh     the generated pages match their sources (make_layouts.py leaves nothing to commit)
"""
import html, json, os, re, struct, subprocess, sys, urllib.request
from playwright.sync_api import sync_playwright

U = os.environ.get("E2E_URL", "http://localhost:8787")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SITE = "https://www.mysurveyday.com"
RES = {}
def check(suite, ok, what, detail=""):
    RES.setdefault(suite, [0, 0])[0 if ok else 1] += 1
    print(("  PASS " if ok else "  FAIL ") + f"[{suite}] {what}" + (f"  [{str(detail)[:400]}]" if detail and not ok else ""))
get = lambda p: urllib.request.urlopen(U + p).read().decode()
sitemap_paths = lambda: re.findall(r"<loc>" + re.escape(SITE) + r"(/[^<]*)</loc>", open(os.path.join(ROOT, "sitemap.xml")).read())
COUNTY_JS = open(os.path.join(ROOT, "snapshot/counties.js")).read()
COUNTIES = json.loads(re.search(r"window\.SD_COUNTIES=(\[.*?\]);", COUNTY_JS, re.S).group(1))
slug = lambda n: re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", n.lower().replace(".", ""))) + "-county"


def files():
    r = open(os.path.join(ROOT, "robots.txt")).read()
    check("files", "User-agent: *" in r and "Allow: /" in r and "Disallow: /account/" in r and "Disallow: /snapshot/" in r and f"Sitemap: {SITE}/sitemap.xml" in r, "robots.txt allows everything except accounts, snapshots and private paths, and names the sitemap", r)
    sm = sitemap_paths()
    check("files", len(sm) == len(set(sm)) and all(p.endswith("/") for p in sm), "every sitemap URL is listed once, with a trailing slash")
    want = {"/", "/pricing/", "/how-it-works/", "/about/", "/counties/", "/eecp/", "/fire-plan/", "/generator-checklists/", "/licensing/", "/privacy/", "/terms/"} | {f"/counties/{slug(c['n'])}/" for c in COUNTIES}
    check("files", set(sm) == want, "the sitemap holds every public page (78) and nothing private", sorted(set(sm) ^ want))
    check("files", not any(p.startswith(("/account", "/snapshot", "/checkout", "/admin", "/cemp", "/emergency-plan")) for p in sm), "no private or redirected page in the sitemap")
    b = open(os.path.join(ROOT, "build.sh")).read()
    check("files", "robots.txt" in b and "sitemap.xml" in b and " counties " in b, "the build publishes robots.txt, sitemap.xml and the county pages")
    w, h = struct.unpack(">II", open(os.path.join(ROOT, "assets/og.png"), "rb").read()[16:24])
    check("files", (w, h) == (1200, 630), "the share image is 1200x630", (w, h))


def heads(b):
    pg = b.new_page()
    titles, descs = {}, {}
    for p in sitemap_paths():
        t = get(p)
        can = re.search(r'<link rel="canonical" href="([^"]+)"', t)
        title = html.unescape((re.search(r"<title>(.*?)</title>", t) or [None, ""])[1])
        desc = html.unescape((re.search(r'<meta name="description" content="([^"]*)"', t) or [None, ""])[1])
        titles.setdefault(title, []).append(p); descs.setdefault(desc, []).append(p)
        og = all(re.search(f'<meta property="{k}" content="[^"]+"', t) for k in ["og:title", "og:description", "og:url", "og:image", "og:type"]) and f'<meta property="og:url" content="{SITE}{p}"' in t and 'content="1200"' in t and 'content="630"' in t
        tw = '<meta name="twitter:card" content="summary_large_image">' in t and "twitter:image" in t
        ld = [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)]
        types = [g["@type"] for x in ld for g in x.get("@graph", [x])]
        bc = p == "/" or "BreadcrumbList" in types
        ok = can and can.group(1) == SITE + p and title and 30 <= len(desc) <= 175 and og and tw and "Organization" in types and bc and 'content="noindex"' not in t
        if not ok or p in ("/", "/pricing/", "/counties/", "/counties/broward-county/", "/fire-plan/"):
            check("heads", ok, f"{p}: own www canonical, title, description, Open Graph, Twitter, Organization{'' if p == '/' else ' and breadcrumbs'} JSON-LD", [can and can.group(1), len(desc), og, tw, types])
    dup_t = {k: v for k, v in titles.items() if len(v) > 1}; dup_d = {k: v for k, v in descs.items() if len(v) > 1}
    check("heads", not dup_t and not dup_d, f"all {len(titles)} titles and descriptions are unique", [dup_t, dup_d])
    for p in ["/", "/pricing/"]:
        ld = [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', get(p), re.S)]
        g = {x["@type"]: x for y in ld for x in y["@graph"]}
        sw = g.get("SoftwareApplication", {})
        prices = sorted(o["price"] for o in sw.get("offers", []))
        check("heads", prices == ["199.00", "299.00"] and all(o["priceSpecification"]["unitText"] == "facility per year" for o in sw["offers"]), f"{p}: SoftwareApplication offers $199 and $299 per facility per year", prices)
    g = {x["@type"]: x for y in [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', get("/pricing/"), re.S)] for x in y["@graph"]}
    faq = g.get("FAQPage", {}).get("mainEntity", [])
    pg.goto(U + "/pricing/"); shown = pg.eval_on_selector_all("#faq summary", "a=>a.map(e=>e.textContent.trim())")
    check("heads", len(faq) >= 6 and [q["name"] for q in faq] == shown, "pricing: FAQPage markup matches the questions on the page", [len(faq), len(shown)])
    for p in ["/snapshot/", "/account/", "/checkout/"]:
        check("heads", 'name="robots" content="noindex"' in get(p), f"{p} is kept out of search results")
    for p in ["/privacy/", "/terms/"]:
        t = get(p); check("heads", f'<link rel="canonical" href="{SITE}{p}">' in t and t.count("<title>") == 1 and t.count('name="description"') == 1, f"{p}: the hand-written page has the same head, once")
    pg.close()


def counties(b):
    p = b.new_page(); errs = []; p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto(U + "/counties/")
    links = p.eval_on_selector_all("#clist a", "a=>a.map(x=>x.getAttribute('href'))")
    check("counties", len(links) == 67 and len(set(links)) == 67, "the index lists all 67 counties", len(links))
    p.fill("#cfilter", "okee"); vis = p.eval_on_selector_all("#clist li:not([hidden])", "a=>a.length")
    check("counties", vis == 1, "typing filters the list", vis)
    regs = json.load(open(os.path.join(ROOT, "qa/regulations.json")))["items"]
    for c in COUNTIES:
        t = get(f"/counties/{slug(c['n'])}/")
        h1 = f"<h1>{c['n']} County ALF CEMP requirements</h1>" in t
        parts = all(x in t for x in ["Updated ", "Reviewing office", "How to submit", "Review fee", "Documents your", "Common reasons plans are sent back", "AHCA's statewide requirements", f"Run your free snapshot for a {c['n']} County facility", "independent company, not affiliated with AHCA"])
        srcs = t.count('class="dsrc"') >= 8 and t.count("Source:") >= 10
        ver = bool(c.get("cx", {}) and c["cx"].get("verified") and not c["cx"].get("partial"))
        honest = ("not yet verified" not in t) if ver else ("verified" in t and ("We haven't verified" in t or "but not yet everything it adds" in t))
        if not (h1 and parts and srcs and honest) or c["n"] in ("Palm Beach", "Baker", "Okeechobee", "Miami-Dade"):
            check("counties", h1 and parts and srcs and honest, f"{c['n']} County page: H1, date, office, submission, fee, documents and send-back reasons with sources, statewide list, snapshot box, disclaimer{'' if ver else ', and says what is not verified'}", [h1, parts, srcs, honest])
    p.goto(U + f"/counties/{slug('Baker')}/"); p.fill("#addr", "123 Main St"); p.wait_for_timeout(300)
    check("counties", not errs and p.locator("#find").count() == 1, "the snapshot box works on a county page (no errors)", errs)
    p.goto(U + "/"); p.wait_for_timeout(400)
    check("counties", p.locator('#foot a[href="/counties/"]').count() == 1, "the footer links to the county pages")
    p.close()
    snap = open(os.path.join(ROOT, "snapshot/index.html")).read()
    check("counties", "/counties/${SDC.slug(CO.n)}/" in snap and "assets/countyinfo.js" in snap, "the snapshot links to its county's page, and both read the same county code")


def guides(b):
    for slug_ in ["fire-plan", "eecp", "generator-checklists", "licensing"]:
        t = get(f"/{slug_}/")
        sec = all(f'id="{x}"' in t for x in ["what", "covers", "steps", "mistakes", "waitlist"])
        lines = re.findall(r"<li>(?:(?!</li>).)*?</li>|<li><span class=\"bx\".*?</li>", t, re.S)
        cited = all(("Source:" in x or "Surveyday recommendation" in x) for x in re.findall(r'<li><(?:h3|b)>.*?</li>', t.split('id="waitlist"')[0], re.S))
        check("guides", sec and cited and 'class="card notify"' in t and t.count("<h1>") == 1, f"/{slug_}/: what it is, what it covers, steps, mistakes and the waitlist, with a source or 'Surveyday recommendation' on every line", [sec, cited])
    t = get("/fire-plan/")
    check("guides", "Rule 69A-40.038" in t and "4.8.2.1" in t and "shelter-in-place" in t.lower() and "Miami-Dade County" in t and "Okaloosa County" in t, "the fire plan guide names the state rules, the code's plan contents, shelter-in-place and county additions")
    t = get("/eecp/")
    check("guides", "Rule 59A-36.025(1)(a)" in t and "81°F" in t and "Broward County" in t, "the EECP guide cites the rule and lists county additions")


def pricing():
    want = "Billed yearly. Cancel anytime before your renewal date."
    pages = {p: get(p) for p in ["/", "/pricing/"]}
    bad = [p for p, t in pages.items() if want not in t or "Payments are non-refundable; cancelling stops" in t]
    check("pricing", not bad, "home and pricing fine print: 'Billed yearly. Cancel anytime before your renewal date.'", bad)
    check("pricing", want in open(os.path.join(ROOT, "snapshot/index.html")).read(), "the snapshot's price card uses the same line")


def privacy():
    """no name, address, phone or person from the founder's own facilities, anywhere in the code or the site"""
    terms = ["Amazing Grace", "Beeline Distributors", "Carambola", "Staimford", "Gallo", "818-5790", "371-4350", "Greenview Shores", "Gunshefski"]
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    hits = []
    for f in files:
        if f in ("tests/e2e/seo.py", "tests/e2e/companion.py") or f.endswith((".png", ".woff", ".pdf", ".jpg")): continue
        try: t = open(os.path.join(ROOT, f), errors="ignore").read()
        except Exception: continue
        hits += [f"{f}: {x}" for x in terms if re.search(r"(?<![A-Za-z])" + re.escape(x) + r"(?![A-Za-z])", t, re.I)]
    check("privacy", not hits, "no facility name, address, phone or person from the founder's own plans appears in the code or the site", hits[:10])


def fresh():
    st = lambda: "\n".join(l for l in subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines() if "__pycache__" not in l)
    before = st()
    r = subprocess.run([sys.executable, "qa/tools/make_layouts.py"], cwd=ROOT, capture_output=True, text=True)
    after = st()
    check("fresh", r.returncode == 0 and before == after, "the generated pages, sitemap and county pages match their sources", (r.stderr or "")[-300:] + " " + str(set(after.splitlines()) ^ set(before.splitlines())))


if __name__ == "__main__":
    want = sys.argv[1:] or ["files", "heads", "counties", "guides", "pricing", "privacy", "fresh"]
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=CHROME)
        for n in want:
            print("==", n)
            try: (globals()[n](b) if n in ("heads", "counties", "guides") else globals()[n]())
            except Exception as e: check(n, False, "suite crashed", repr(e)[:400])
        b.close()
    print("\nResults: " + " ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()))
