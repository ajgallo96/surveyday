"""Builds the homepage (index.html) and the pages it links to (/pricing/, /about/, /how-it-works/) from the sections
in qa/tools/home-src.html, so every page shows the same content. Edit home-src.html, then run this.
Run: python3 qa/tools/make_layouts.py"""
import os, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
src = open(os.path.join(ROOT, "qa/tools/home-src.html")).read()
head = src[:src.index("<body>")]
sec = {m.group(1): m.group(0) for m in re.finditer(r'<section[^>]*id="([\w-]+)"[^>]*>.*?\n</section>', src, re.S)}
hero = sec["start"]
find = hero[hero.index('<div class="find">'):hero.index('<p class="resume"')]
demo = hero[hero.index('<figure class="demo"'):hero.index("</figure>") + 9]
contours = hero[hero.index('<svg class="contours"'):hero.index("</svg>") + 6]
shows = sec["snapshot"]; how = sec["how"]; proof = sec["proof"]; about = sec["about"]; voices = sec["voices"]
pricing = sec["pricing"]; faq = sec["faq"]
plans = pricing[pricing.index('<div class="plans">'):pricing.index('<div class="incl">')]
checks = proof[proof.index('<ul class="checks">'):proof.index("</ul>", proof.index('<ul class="checks">')) + 5]
howlist = how[how.index('<ol class="how">'):how.index("</ol>") + 5]
showlist = shows[shows.index('<div class="shows">'):shows.index('<div class="after">')]
details = re.findall(r"<details>.*?</details>", faq, re.S)
TICK = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'

EXAMPLE = '''<figure class="ex" aria-label="Example of a finished facility snapshot">
  <div class="card" aria-hidden="true">
    <div class="exh"><div><b>410 Sample Palm Way</b><small>Lake Worth Beach · Palm Beach County</small></div><span class="exlab">Example</span></div>
    <div class="s-grid"><div class="s-tile"><small>Evacuation zone</small><b>Zone B</b></div><div class="s-tile"><small>Flood zone</small><b>AE, high risk</b></div>
      <div class="s-tile"><small>Nuclear plant</small><b>48 mi · 50-mile zone</b></div><div class="s-tile"><small>Rail within 1 mile</small><b>Yes, FEC line</b></div></div>
    <div class="exrows"><div class="exrow"><span>Nearest hospital</span><b>2.4 mi · 7 min</b></div><div class="exrow"><span>Fire station</span><b>1.1 mi · 4 min</b></div>
      <div class="exrow"><span>Reviewed by</span><b>County emergency management</b></div><div class="exrow"><span>Review fee</span><b>$93.75</b></div></div>
    <div class="exdocs"><span>Documents to gather</span><b>9 items</b></div>
  </div>
  <figcaption>Example result for a made-up address</figcaption></figure>'''
pstrip = f'''<section class="sec paper" id="pricing"><div class="wrap"><div class="pstrip card">
  <div><span class="pill sun">Founding member</span><p class="pp"><b class="num">$199</b> per facility, per year</p><p class="mut">Locked for as long as you stay subscribed. <span data-spots>Limited to the first 100 facilities</span>.</p></div>
  <ul><li>{TICK}Everything included, no tiers</li><li>{TICK}20% off each with 3 or more facilities</li><li>{TICK}$299 after the first 100 facilities</li></ul>
  <div class="pcta"><a class="btn" href="#start" data-start-h>Start with a free snapshot</a><a class="link" href="/pricing/">See full pricing</a></div>
  <p class="pfine">One plan per licensed facility. Billed yearly. Cancel anytime before your renewal date. Approval is decided by your county's reviewers; Surveyday helps you meet the published requirements. See our <a href="/privacy/">privacy statement</a>.</p></div></div></section>'''
fnote = '''<section class="sec" id="about"><div class="wrap"><div class="fnote">
  <div class="portrait sm" id="portrait" aria-hidden="true"><span class="mono">SD</span></div>
  <div><p class="fq">“Built by an assisted living owner and administrator who files Florida CEMPs every year.”</p><p class="who" id="who"><b>Founder of Surveyday</b></p></div>
  <a class="btn quiet" href="/about/">Our story</a></div></div></section>'''
faqt = f'''<section class="sec" id="faq"><div class="wrap faq"><div><h2>Common questions</h2><p class="mut" style="margin-top:14px"><a href="/pricing/#faq">See all questions</a></p></div><div>{"".join(details[i] for i in (0, 1, 3))}</div></div></section>'''
heroB = f'''<section class="hero heroB" id="start">{contours}<div class="wrap">
  <h1>Your emergency plan, written for your county.</h1>
  <p class="lede">Start with your facility's address. See your zones, the nearest help, who reviews your plan and what they'll ask for. Then build the complete CEMP in one place.</p>
  {find}<p class="resume" id="resume" hidden></p>{demo}</div></section>'''
tabs = [("snapshot", "The free snapshot", showlist), ("how", "How it works", howlist), ("checks", "What we check", '<p class="tl">Built from county-approved plans, the counties\' published guides and AHCA\'s criteria.</p>' + checks.replace('class="checks"', 'class="checks lt"')), ("price", "Pricing", plans)]
explore = '<section class="sec paper" id="explore"><div class="wrap"><div class="lead"><h2>Everything in one place</h2><p>Pick a topic. Nothing here needs an account.</p></div><div class="tabs" role="tablist" aria-label="Explore Surveyday">' + "".join(f'<button type="button" role="tab" id="tab-{k}" aria-controls="tp-{k}" aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}">{t}</button>' for i, (k, t, _) in enumerate(tabs)) + "</div>" + "".join(f'<div class="tp" role="tabpanel" id="tp-{k}" aria-labelledby="tab-{k}"{"" if i == 0 else " hidden"}>{c}</div>' for i, (k, t, c) in enumerate(tabs)) + "</div></section>"
soon = '''<section class="sec" id="soon"><div class="wrap"><div class="lead"><h2>New tools, included in every plan</h2><p>As each one is released it joins every facility plan at no extra cost.</p></div><div class="soonlist">
  <div class="card"><b>EECP</b><p>Generator power and cooling plan, with the county's criteria.</p></div><div class="card"><b>Fire safety plan</b><p>Written for your fire authority's yearly approval.</p></div>
  <div class="card"><b>Generator checklists</b><p>Weekly and monthly testing logs, ready to print.</p></div><div class="card"><b>Licensing tools</b><p>Opening and renewing an assisted living license.</p></div></div></div></section>'''
cta = '<section class="sec green" id="cta"><div class="wrap ctab"><h2>Start with your address</h2><p>The facility snapshot is free and takes about 30 seconds.</p><a class="btn sunbtn" href="/#start">Get your free snapshot</a></div></section>'

import seo
from seo import crumbs as _crumbs
SEO_DATE = "2026-12-05"  # sitemap lastmod: bump when page content changes
def page(path, title, body, desc, ld=(), noindex=False, cta=True, trail=None):
    """writes <path>/index.html: the shared head (seo.py), header, the page body and footer"""
    url = "/" + path.strip("/") + "/" if path else "/"
    if trail: ld = tuple(ld) + (_crumbs(*trail),)
    h = seo.head(url, title, desc, ld, noindex)
    body = body.strip(); first = body[:body.index(">") + 1]
    body = first + re.sub(r"<section(?![^>]*data-reveal)", "<section data-reveal", body[len(first):])  # every section after the first eases in (SD.reveal)
    out = h + '<body>\n<header id="top"></header>\n<script src="/assets/site.js"></script>\n<main' + (' data-cta' if cta else '') + '>\n' + body + '\n</main>\n<footer id="foot"></footer>\n<script src="/assets/home.js"></script>\n</body>\n</html>\n'
    d = os.path.join(ROOT, path); os.makedirs(d, exist_ok=True); open(os.path.join(d, "index.html"), "w").write("<!-- generated by qa/tools/make_layouts.py from qa/tools/home-src.html: edit that file, then run the script -->\n" + out)

ph = lambda t, p: f'<header class="pagehead"><div class="wrap rv-hero"><h1>{t}</h1><p>{p}</p></div></header>'
def brow(html, label):
    """the small pill label above a section's heading"""
    i = html.index("<h2"); return html[:i] + f'<span class="eyebrow">{label}</span>' + html[i:]
TK = '<span class="tk"><svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></span>'
PIN = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 21s-7-6.3-7-11a7 7 0 0 1 14 0c0 4.7-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/></svg>'
LOOK = [("County and reviewer", "Palm Beach County"), ("Evacuation zone", "Zone B"), ("Flood zone", "AE"), ("Year built and construction", "1998 · CBS"), ("Nearest hospital", "2.4 mi · 7 min"), ("Fire authority", "PBC Fire Rescue")]
FIELDS = [("Licensed beds", "16"), ("Generator", "Generac 22 kW, propane"), ("Primary receiving facility", "Sample Harbor ALF")]
DATES = [("Dec 24", "CEMP annual renewal", ""), ("Jan 15", "Transportation agreement expires", "warn"), ("Mar 9", "Fire plan approval expires", ""), ("May 1", "Annual staff emergency training", "")]
STEPS = ["Your facility", "People & partners", "Building & maps", "Approvals & dates", "Review & send"]
IMP = [("Team and chain of command", "6 people"), ("Receiving facilities", "2 agreements"), ("Generator and fuel", "22 kW · 72 hours"), ("Transportation", "2 vehicles"), ("Drills and training", "4 dates")]
imp = "".join(f'<li style="--d:{1.7 + i * .42}s">{TK}<span>{a}</span><b>{v}</b></li>' for i, (a, v) in enumerate(IMP))
DONE = ["Written plan in AHCA's order", "Crosswalk filled in", "Location map, evacuation routes and floor plan", "Agreements and letters attached"]
done = "".join(f'<li style="--d:{1.2 + i * .45}s">{TK}{x}</li>' for i, x in enumerate(DONE))
RV = [("Facility and hazards", "Reviewed"), ("Team and chain of command", "Reviewed"), ("Evacuation and transportation", "1 fixed"), ("Power, fuel and supplies", "Reviewed")]
rv = "".join(f'<li style="--d:{5.2 + i * .3}s">{TK}<span>{a}</span><b>{v}</b></li>' for i, (a, v) in enumerate(RV))
look = "".join(f'<li style="--d:{1.9 + i * .38}s">{TK}<span>{a}</span><b>{v}</b></li>' for i, (a, v) in enumerate(LOOK))
fields = "".join(f'<div class="bf" style="--d:{.5 + i * 1.25}s"><label>{a}</label><div class="bi"><span class="ty" style="--n:{len(v)}">{v}</span></div><span class="auto">Saved</span></div>' for i, (a, v) in enumerate(FIELDS))
dates = "".join(f'<li class="{c}" style="--d:{.4 + i * .45}s"><span class="dd">{d}</span><span class="dt">{t}</span>{"<span class=dw>Renew before you submit</span>" if c else ""}</li>' for i, (d, t, c) in enumerate(DATES))
DEMO = f'''<figure class="walk live" aria-label="Example walkthrough of the CEMP Builder, included with every facility plan">
  <div class="wwin" aria-hidden="true">
    <div class="wbar"><span class="wdots"><i></i><i></i><i></i></span><span class="wtitle">The CEMP Builder</span><span class="exlab">Example</span></div>
    <div class="bchrome"><div class="btop"><span class="blogo"></span><span class="bname"><b>Sample Palms Assisted Living</b><small>Lake Worth Beach · Palm Beach County</small></span><span class="bpct"><i class="ring"></i><b id="bpct">0%</b></span></div>
      <div class="bsteps">{"".join(f'<span data-st="{i}">{s}</span>' for i, s in enumerate(STEPS))}</div></div>
    <div class="stage bstage">
      <div class="scene" data-s="0" data-dur="5600" data-pct="38" data-st="0">
        <p class="wlab">Start from the address</p>
        <div class="baddr">{PIN}<span class="ty" style="--n:38">410 Sample Palm Way, Lake Worth Beach</span><span class="bbtn">Look up</span></div>
        <p class="bnote">Filled in from public records</p><ul class="blook">{look}</ul>
      </div>
      <div class="scene" data-s="1" data-dur="5200" data-pct="64" data-st="1">
        <p class="wlab">Or bring last year's plan</p>
        <div class="bdrop"><span class="pdfi">PDF</span><span class="bdrop-w"><b>2025 CEMP - Sample Palms.pdf</b><small class="s1">Reading your plan…</small><small class="s2">Done: 5 sections filled in for you to check</small></span><span class="bbar"><i></i></span></div>
        <ul class="blook bimp">{imp}</ul>
        <div class="bhint"><b>You check, we fill</b> Every answer is marked so you can confirm it in seconds.</div>
      </div>
      <div class="scene" data-s="2" data-dur="5000" data-pct="86" data-st="3">
        <p class="wlab">Every date and expiration, tracked</p>
        <ul class="bdates">{dates}</ul>
        <div class="btoast">{TK}Reminder set: we'll email you 30 days before</div>
      </div>
      <div class="scene" data-s="3" data-dur="5600" data-pct="100" data-st="4">
        <p class="wlab">Checked like a county reviewer</p>
        <div class="brev"><span class="bbtn big">Check my plan</span><span class="bspin"><i></i>Reading your plan the way a reviewer does…</span></div>
        <div class="bfind"><span class="pill sun">Fix</span><span>Fuel covers 48 hours; 72 hours is required for your bed count.</span><span class="bbtn sm">Apply fix</span></div>
        <div class="bok">{TK}<b>Nothing needed before you send</b></div>
        <ul class="blook brv">{rv}</ul>
      </div>
      <div class="scene" data-s="4" data-dur="6200" data-pct="100" data-st="4">
        <p class="wlab">Your finished plan</p>
        <div class="bdoc">
          <div class="pages"><div class="pg p3"><i></i><i></i><i class="map"></i></div><div class="pg p2"><b>AHCA criteria crosswalk</b><i></i><i></i><i></i><i></i></div>
            <div class="pg p1"><small>Comprehensive Emergency Management Plan</small><b>Sample Palms Assisted Living</b><span>410 Sample Palm Way · AHCA license 12345</span><i></i><i></i><i></i></div></div>
          <ul class="bdone">{done}</ul>
        </div>
        <div class="bdl"><span class="bbtn">Download PDF</span><span class="bbtn ghost">Word file</span><span class="bbtn ghost">Print &amp; sign</span></div>
      </div>
      <div class="scene" data-s="5" data-dur="6400" data-pct="100" data-st="4">
        <p class="wlab">Paste into the county portal</p>
        <div class="bans"><div class="bah"><b>3.5.1 Evacuation</b><span class="bbtn sm copy"><span class="c1">Copy</span><span class="c2">Copied</span></span></div><p>Residents are moved to Sample Harbor ALF by contracted transport when Zone B is ordered to evacuate…</p></div>
        <div class="bportal"><small>County CEMP portal · Question 3.5.1</small><div class="bi"><span class="ty" style="--n:60;--d:1.6s">Residents are moved to Sample Harbor ALF by contracted transport…</span></div></div>
        <div class="bready">{TK}<b>Ready to submit</b><span>Every answer, attachment and signature page in order</span></div>
      </div>
    </div>
    <div class="wprog"><i id="wprog"></i></div>
  </div>
  <div class="wctl"><div class="steps3" role="group" aria-label="Walkthrough steps"><button type="button" data-go="0" aria-current="false">Address</button><button type="button" data-go="1" aria-current="false">Import</button><button type="button" data-go="2" aria-current="false">Dates</button><button type="button" data-go="3" aria-current="false">Check</button><button type="button" data-go="4" aria-current="false">Plan</button><button type="button" data-go="5" aria-current="false">Submit</button></div></div>
  <figcaption class="demo-cap">Example of the paid CEMP Builder, with a made-up sample facility.</figcaption></figure>'''
heroC = hero[:hero.index('<figure class="demo"')] + DEMO + hero[hero.index("</figure>") + 9:]
howC = how.replace('<li><h3>Add your facility</h3><p>Enter your AHCA license number. We match it to the state\'s list, so the plan is tied to your facility.</p></li>', '<li><h3>Add your facility</h3><p>Enter your AHCA license number. We match it to the state\'s list, so the plan is tied to your facility.</p><span class="pill sun tag" data-price-tag>$199/year per facility</span></li>')
assert howC != how

# ---- homepage moments for the scroll-reveal design ----
import json as _json
_CO = _json.loads(re.search(r"window\.SD_COUNTIES=(\[.*?\]);", open(os.path.join(ROOT, "snapshot/counties.js")).read(), re.S).group(1))
_REGS = _json.load(open(os.path.join(ROOT, "qa/regulations.json")))["items"]
N_CO, N_CONF, N_REQ = len(_CO), sum(1 for c in _CO if c.get("m")), sum(1 for r in _REGS if r.get("citation"))
STATS = f'''<section class="statsband" id="stats" aria-label="Surveyday at a glance"><div class="wrap"><ul class="stats">
  <li><b class="num" data-count="{N_CO}">{N_CO}</b><span>Florida counties, each with its reviewing office and contacts</span></li>
  <li><b class="num" data-count="{N_CONF}">{N_CONF}</b><span>counties with their submission method confirmed</span></li>
  <li><b class="num" data-count="{N_REQ}">{N_REQ}</b><span>Florida requirements tracked, each with its source cited</span></li>
  <li><b class="num code">3180-5006</b><span>AHCA's CEMP form, followed item by item, with Rules 59A-36.019 and 59A-36.025</span></li>
  <li id="sinceStat" hidden><b class="num" id="sinceYr"></b><span>years of filing assisted living CEMPs, by the owner and administrator who built Surveyday</span></li></ul>
  <p class="statsrc">Counts come from Surveyday's county and rule data, researched December 2026. Form 3180-5006 is required by Rule 59A-36.019(1), F.A.C.</p></div></section>'''
ICS = {h: i for i, h in re.findall(r'<span class="ic">(<svg.*?</svg>)</span><h3>([^<]+)</h3>', shows)}
SHOWL = "".join(f'<li><span class="ic">{ICS[h]}</span><div><h3>{h}</h3><p>{t}</p></div></li>' for h, t in [
  ("Location risks", "Hurricane evacuation zone, FEMA flood zone, distance to a nuclear plant and to the nearest railroad and interstate."),
  ("Nearest help", "The closest hospital emergency department, fire station and law enforcement agency, with drive times."),
  ("Who reviews your plan", "Your county's reviewing office, how plans are submitted, the review fee and anything extra your county asks for."),
  ("What it will take", "The documents your plan needs and the common reasons plans are sent back for corrections.")])
SP = '''<figure class="sprev" aria-label="Example of a free snapshot for a made-up address">
  <div class="card sp" aria-hidden="true">
    <div class="sp-h"><div><b>410 Sample Palm Way</b><small>Lake Worth Beach · Palm Beach County</small></div><span class="exlab">Example</span></div>
    <div class="sp-p"><small>Location risks</small><div class="sp-tiles"><span><i>Evacuation zone</i><b>Zone B</b></span><span><i>Flood zone</i><b>AE</b></span><span><i>Nearest railroad</i><b>0.6 mi</b></span><span><i>Nuclear plant</i><b>48 mi</b></span></div></div>
    <div class="sp-p"><small>Nearest help</small><div class="sp-rows"><span>Hospital emergency department<b>2.4 mi · 7 min</b></span><span>Fire station<b>1.1 mi · 4 min</b></span><span>Law enforcement<b>1.8 mi · 6 min</b></span></div></div>
    <div class="sp-p sp-co"><small>Who reviews your plan</small><div><b>County emergency management</b><span class="pill">Online portal</span></div><p>Review fee $93.75 per CEMP</p></div>
    <div class="sp-p"><small>Documents to gather</small><div class="sp-docs"><span>Fire plan approval</span><span>EECP approval</span><span>Receiving-facility agreements</span><span>Transportation agreement</span><span class="more">+ 5 more</span></div></div>
  </div><figcaption>Example result for a made-up address</figcaption></figure>'''
SNAP = f'''<section class="sec paper" id="snapshot"><div class="wrap snapgrid"><div>
  <div class="lead"><span class="eyebrow">Free snapshot</span><h2>What your free snapshot shows</h2><p>One address, checked against public maps and your county's own published requirements.</p></div>
  <ul class="showl">{SHOWL}</ul>
  <div class="after"><p><b>Free and yours to keep.</b> A facility plan unlocks the full builder when you're ready.</p><a class="btn quiet" href="#start" data-start-h>Run a free snapshot</a></div></div>
  {SP}</div></section>'''
HOWH = brow(howC, "How it works").replace('<section class="sec" id="how">', '<section class="sec tint" id="how">')
OLD = [("Retype last year's binder", "Copy answers from a PDF into a new template, section by section."),
  ("Look up every zone by hand", "Evacuation and flood zones, distances to rail and the nearest hospital, one website at a time."),
  ("Chase expiring agreements", "Dates live in a folder, so one lapsed letter is easy to miss."),
  ("Find gaps at review", "Missing items surface when the county sends the plan back.")]
NEW = [("Bring last year's plan", "It's read and filled in for you to confirm, answer by answer."),
  ("Start from the address", "Zones, distances and the nearest help come from public records."),
  ("Every date tracked", "Expiration Radar emails you before anything runs out."),
  ("Checked before you send", "A reviewer-style check flags common issues and cites the rule behind each one.")]
BINDER = '<svg width="40" height="40" viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="6" width="22" height="29" rx="2.5"/><path d="M13 6v29M17 13h10M17 18h10M17 23h6"/><path d="M6 11h4M6 18h4M6 25h4"/></svg>'
FLOW = '<svg width="40" height="40" viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="5" width="30" height="30" rx="9"/><path d="M20 11.5l7 2.6v5.5c0 4.5-3 7.4-7 8.3-4-.9-7-3.8-7-8.3v-5.5z"/><path d="M16.8 19.8l2.2 2.2 4.2-4.2"/></svg>'
_ol = lambda L: "".join(f"<li><b>{a}</b><span>{b}</span></li>" for a, b in L)
VS = f'''<section class="sec" id="compare"><div class="wrap"><div class="lead"><span class="eyebrow">The difference</span><h2>The binder way, and the Surveyday way</h2><p>The same plan for the same county requirements, with far less retyping and chasing.</p></div>
  <div class="vs"><div class="vs-old"><div class="vs-h">{BINDER}<div><h3>The old way</h3><small>Binders, PDFs and sticky notes</small></div></div><ol>{_ol(OLD)}</ol></div>
  <div class="vs-new"><div class="vs-h">{FLOW}<div><h3>With Surveyday</h3><small>One guided place for the whole plan</small></div></div><ol>{_ol(NEW)}</ol></div></div>
  <p class="vsfine">Approval is decided by your county's reviewers.</p></div></section>'''
PROOFH = brow(proof, "What we check")
ABOUTH = about.replace('<div class="founder">', '<div class="founder">', 1).replace("<blockquote>", '<span class="eyebrow">From the founder</span><blockquote>', 1)
PSTRIPH = pstrip.replace('<span class="pill sun">Founding member</span>', '<span class="eyebrow">Pricing</span><span class="pill sun">Founding member</span>', 1)
heroR = heroC.replace('<div class="wrap hgrid">\n    <div>', '<div class="wrap hgrid">\n    <div class="rv-hero">', 1).replace('<figure class="walk live"', '<figure class="walk live rv-late"', 1)
assert heroR.count("rv-hero") == 1 and "rv-late" in heroR
CEMP = heroR + STATS + SNAP + HOWH + VS + PROOFH + ABOUTH + PSTRIPH
# the homepage is the CEMP page; /emergency-plan/ redirects here (301, vercel.json) until there's a page for every tool
page("", "Florida ALF Emergency Plan (CEMP) Builder | Surveyday",
     CEMP, "Build your Florida assisted living facility's CEMP for your county's reviewers. Start free: zones, nearest help, who reviews your plan and the documents it needs.",
     ld=(seo.SOFTWARE,))
SOON = [("eecp", "EECP", "Your Emergency Environmental Control Plan", "The generator and cooling plan your county approves, written from the same facility details as your CEMP: generator size, fuel on hand, the cooled area for your bed count and the county's criteria.", ["At least 20 net square feet of cooled space per resident; you may count 80% of licensed beds (Rule 59A-36.025(1)(a), F.A.C.)", "Fuel on site for your bed count: 48 hours for 16 beds or fewer, 72 hours for 17 or more (Rule 59A-36.025(1)(b), F.A.C.)", "The county's EECP criteria answered item by item"]),
        ("fire-plan", "Fire safety plan", "A fire safety plan ready for your fire authority", "The yearly fire safety plan your local fire authority approves, with evacuation routes from your floor plan and the drills it expects.", ["Evacuation routes and exits drawn from your floor plan", "Staff duties by shift, and the drill schedule", "Ready to send for your fire authority's annual approval"]),
        ("generator-checklists", "Generator checklists", "Generator testing logs, without the clipboard", "Weekly and monthly generator checks with reminders, kept with your plan so the logs are ready when a surveyor or reviewer asks.", ["Weekly and monthly checks with reminders", "Logs you can print or attach to your EECP", "Fuel levels and service dates in one place"]),
        ("licensing", "Licensing tools", "Opening or renewing an assisted living license", "A step-by-step path through the license application or renewal: the forms, the documents and the deadlines, organized for your facility.", ["The forms and documents for your license type", "Deadlines and renewal reminders", "A checklist of what the state reviews"])]
pass  # the tool pages are full guides now (qa/tools/guides.py), written after the county data loads below

page("pricing", "Pricing: CEMP Builder for Florida ALFs | Surveyday", ph("Pricing", "One plan for each licensed facility, billed once a year, with everything included.") + pricing.replace('<div class="lead"><h2>Simple pricing, per facility</h2><p>One plan for each licensed facility, billed once a year. Every plan includes everything.</p></div>', "") + brow(soon, "Coming soon") + brow(faq, "Questions"), "One plan per licensed facility: $199 a year for founding members, $299 standard, 20% off each with 3 or more facilities. Everything included.", ld=(seo.SOFTWARE, seo.faq(faq)), trail=[("Pricing", "/pricing/")])
STORY = '''<section class="sec paper" id="story"><div class="wrap narrow story">
  <h2>Why Surveyday exists</h2>
  <p>Surveyday started with an assisted living owner and administrator who has filed emergency plans for their own facilities every year since 2014. Every renewal meant rebuilding the same plan, chasing the same expiring agreements and answering the same county checklist again.</p>
  <p>Surveyday turns that work into a guided process. It fills in what public records already know, keeps every document and date current, and checks the plan the way a county reviewer would, citing the rule or county guide behind each check.</p>
  <p>The goal is simple: less time on paperwork and upkeep, and more time with residents.</p>
  <ul class="facts"><li><b>Built by</b> an assisted living owner and administrator</li><li><b>Based in</b> Florida</li><li><b>Covers</b> all 67 Florida counties</li><li><b>Independent</b> not affiliated with AHCA or any county emergency management office</li></ul>
  </div></section>'''
page("about", "About Surveyday | Built by a Florida ALF owner", ph("About Surveyday", "An independent company, built by a Florida assisted living owner and administrator.") + brow(STORY, "Our story") + voices, "Surveyday is an independent Florida company built by an assisted living owner and administrator who has filed CEMPs every year since 2014.", trail=[("About", "/about/")])
HOW_STEPS = [("Your facility", "Confirm what public records found: zones, building, nearest help and your county's reviewer. Add your licensed beds and residents' needs (never names or health records).", "Looks up your address, the state's license list and county requirements."),
  ("People & partners", "Your team and chain of command, receiving facilities, transportation and suppliers.", "Reads signed agreements you upload and tracks their expiration dates."),
  ("Building & maps", "Upload any floor plan, even a phone photo, and mark exits and protected areas once.", "Draws the location map, evacuation routes to each receiving facility and the floor plan."),
  ("Approvals & dates", "Your fire safety plan and EECP approvals, drills and training dates.", "Builds your Expiration Radar and emails reminders before anything runs out."),
  ("Review & send", "Run the reviewer check, fix anything flagged, then download, print and sign.", "Writes the plan in your county's order, with portal-ready answers and every attachment.")]
BEFORE = [("Your AHCA license number", "Matches your plan to the state's list."), ("Last year's plan, if you have one", "PDF, Word file or phone photos. Optional, but it saves the most time."),
  ("Signed agreements", "Receiving facilities, transportation and suppliers."), ("Approval letters", "Your fire safety plan and EECP approvals."), ("Your staff list with phone numbers", "For the chain of command and call-down list.")]
AFTER = [("Submit the way your county asks", "Portal, email or in person. Your snapshot and the builder show your county's method and fee.", ""),
  ("Answer any review comments", "Reviewers may ask for changes. Update the plan in the builder and send the new version.", ""),
  ("Send AHCA proof of your EECP approval", "Written proof of the county's approval goes to AHCA within 30 days.", "R025-3b"),
  ("Train your staff on the plan", "All staff are trained in their duties, and new staff within 30 days of starting.", "R019-3"),
  ("Review it every year", "The plan is reviewed and submitted every year, and significant changes within 30 days.", "R019-2a")]
_R = {i["id"]: i for i in __import__("json").load(open(os.path.join(ROOT, "qa/regulations.json")))["items"]}
howsteps = "".join(f'<li><h3>{t}</h3><p><b>You:</b> {y}</p><p><b>Surveyday:</b> {s}</p></li>' for t, y, s in HOW_STEPS)
before = "".join(f'<li>{TICK}<span><b>{t}</b>{d}</span></li>' for t, d in BEFORE)
after = "".join(f'<li><h3>{t}</h3><p>{d}</p>{("<small>Source: " + _R[c]["citation"] + "</small>") if c else ""}</li>' for t, d, c in AFTER)
HOWPAGE = f'''<section class="sec" id="before"><div class="wrap"><div class="lead"><span class="eyebrow">Preparation</span><h2>Before you start</h2><p>Have these nearby. You can add any of them later.</p></div><ul class="beforel">{before}</ul></div></section>
<section class="sec tint" id="steps"><div class="wrap"><div class="lead"><span class="eyebrow">In the builder</span><h2>The five steps in the builder</h2><p>What you do, and what Surveyday does for you, at each step.</p></div><ol class="how how5">{howsteps}</ol></div></section>
<section class="sec" id="after"><div class="wrap"><div class="lead"><span class="eyebrow">Next steps</span><h2>After you submit</h2><p>What comes next, and what Florida's rules ask of you.</p></div><ol class="afterl">{after}</ol></div></section>'''

page("how-it-works", "How the Florida ALF CEMP Builder Works | Surveyday", ph("How it works", "From your facility's address to a plan you can submit, and what happens after.") + HOWPAGE + brow(cta, "Free snapshot"), "From a facility address to a CEMP you can submit: what to have ready, the five builder steps, and what Florida rules ask of you after you submit.", trail=[("How it works", "/how-it-works/")])

# ---------------- county pages: /counties/ and /counties/<county>-county/, from the snapshot's own county data ----------------
import subprocess, html as _html
_CJ = _json.loads(subprocess.run(["node", os.path.join(ROOT, "qa/tools/county_pages.mjs")], capture_output=True, text=True, check=True).stdout)
_RI = {r["id"]: r for r in _REGS}
# what each county asks of the fire safety plan and the EECP, with the document each line comes from (qa/tools/make_county_rules.py)
_CR = _json.load(open(os.path.join(ROOT, "qa/county_rules.json")))
def _cr_items(cn, key):
    return (_CR["counties"].get(cn) or {}).get(key, [])
def _cr_li(rows):
    return "".join(f'<li><span class="bx" aria-hidden="true"></span><div><b>{_html.escape(t)}</b><small class="dsrc">Source: <a href="{_html.escape(u)}" target="_blank" rel="noopener">{_html.escape(src)}</a></small></div><span></span></li>' for t, src, u in rows)
STATEWIDE = ["R019-1", "R019-2a", "R019-3", "R019-4", "F-3.3.2", "F-3.5.2.1", "F-3.5.3.1", "F-4.5", "R025-1a", "R025-1b", "R025-3b", "R025-8"]
def _src_link(r):
    return f'<a href="{r["source"]}" target="_blank" rel="noopener">{r["citation"]}</a>' if r.get("source") else r["citation"]
statewide = "".join(f'<li><span class="bx" aria-hidden="true"></span><div><b>{_html.escape(_RI[i]["summary"])}</b><small class="dsrc">Source: {_src_link(_RI[i])}</small></div><span></span></li>' for i in STATEWIDE)
M_LABEL = {"portal": "online portal", "email": "email", "form": "online form", "invite": "portal, by invitation", "mail": "in person or by mail", "inperson": "in person or one emailed document", "ask": "ask the county"}
find_c = lambda cn: find.replace('Get your free facility snapshot', f'Run your free snapshot for a {cn} County facility').replace('placeholder="Facility street address"', f'placeholder="Facility street address in {cn} County"')
def _li_docs(L):
    return "".join(f'<li><span class="bx" aria-hidden="true"></span><div><b>{_html.escape(t)}</b>{f"<p>{_html.escape(w)}</p>" if w else ""}{f"<small class=dsrc>{_html.escape(s)}</small>" if s else ""}</div>{f"<span class=pill>{_html.escape(c)}</span>" if c else "<span></span>"}</li>' for t, w, c, s in L)
def _li_back(L):
    return "".join(f'<li><b>{_html.escape(t)}</b><p>{_html.escape(w)}</p><small>{_html.escape(s)}</small></li>' for t, w, s in L)
DISCLAIM = "Surveyday is an independent company, not affiliated with AHCA or any county emergency management office. Requirements change; confirm with the county before you submit. Approval is decided by the county's reviewers."
for c in _CJ["counties"]:
    cn = c["n"]; url = f'/counties/{c["slug"]}/'
    status = (f'<span class="pill">Checked against the county\'s published pages, {c["updated"]}</span>' if c["verified"] else
              '<span class="pill sun">Submission method confirmed; other details not yet verified</span>' if c["method"] else '<span class="pill sun">County details not yet verified</span>')
    unver = "" if c["verified"] else (f'''<div class="note warn cnote"><b>We've confirmed how {cn} County accepts plans, but not yet everything it adds.</b> Follow AHCA's statewide requirements below as well, and call {c["office"]}{(" at " + c["ph"]) if c["ph"] else ""} if anything is unclear.</div>''' if c["method"] else "") or f'''<div class="note warn cnote"><b>We haven't verified {cn} County's own requirements yet.</b> Until we do, follow AHCA's statewide requirements below, and call {c["office"]}{(" at " + c["ph"]) if c["ph"] else ""} to confirm how it accepts plans, any fee and anything it adds. The builder drafts that email for you.</div>'''
    _fr, _er, _or = _cr_items(cn, "fire"), _cr_items(cn, "eecp"), _cr_items(cn, "other")
    _fh = (f'<h3 class="feh">Fire safety plan</h3><ul class="checklist">{_cr_li(_fr)}</ul>' if _fr else
           f"<p>{cn} County doesn't publish fire plan items beyond the statewide code that we've found. Your fire department or district may add its own, so ask them before you submit. See the <a href=\"/fire-plan/\">fire safety plan guide</a>.</p>")
    _eh = (f'<h3 class="feh">Emergency Environmental Control Plan (EECP)</h3><ul class="checklist">{_cr_li(_er)}</ul>' if _er else
           f"<p>For the EECP, {cn} County follows Rule 59A-36.025 and AHCA's sample format, as far as we've found. See the <a href=\"/eecp/\">EECP guide</a>.</p>")
    _oh = f'<h3 class="feh">How {cn} County handles them</h3><ul class="checklist">{_cr_li(_or)}</ul>' if _or else ""
    fe = f'''<section class="sec" id="fire-eecp"><div class="wrap narrow"><span class="eyebrow">Appendix F and G</span><h2>Fire safety plan and EECP in {cn} County</h2><p class="mut clead">What {cn} County publishes for these two attachments, beyond the statewide rules. Checked {_CR["checked"]}.</p>{_fh}{_eh}{_oh}</div></section>'''
    body = f'''<header class="pagehead chead"><div class="wrap rv-hero"><span class="eyebrow">County guide</span><h1>{cn} County ALF CEMP requirements</h1>
  <p>Who reviews assisted living emergency plans in {cn} County, how to submit them, what to include and the common reasons plans are sent back.</p>
  <p class="cupd">Updated {c["updated"]} · {status}</p></div></header>
<section class="sec" id="office"><div class="wrap cgrid"><div>{unver}
  <div class="card cblk"><h2>Reviewing office and how to submit</h2>{c["countyHTML"]}</div></div>
  <aside class="card csnap"><h2>Run your free snapshot</h2><p>See your facility's zones, the nearest help and the documents its plan needs, from its address.</p>{find_c(cn)}</aside></div></section>
<section class="sec paper" id="documents"><div class="wrap narrow"><span class="eyebrow">Documents</span><h2>Documents your {cn} County plan needs</h2><p class="mut clead">Gather these before you submit. Signed agreements must still be current on the day you submit.</p><ul class="checklist">{_li_docs(c["docs"])}</ul></div></section>
{fe}<section class="sec" id="sent-back"><div class="wrap narrow"><span class="eyebrow">Avoid delays</span><h2>Common reasons plans are sent back</h2><p class="mut clead">{_html.escape(c["back"]["why"])}</p><ul class="back">{_li_back(c["back"]["list"])}</ul></div></section>
<section class="sec tint" id="statewide"><div class="wrap narrow"><span class="eyebrow">Every Florida county</span><h2>AHCA's statewide requirements</h2><p class="mut clead">Every assisted living facility in Florida follows these, whatever its county adds.</p><ul class="checklist">{statewide}</ul></div></section>
<section class="sec" id="more"><div class="wrap narrow"><p class="cdisc">{DISCLAIM}</p><p class="cmore"><a href="/counties/">All 67 Florida counties</a> · <a href="/how-it-works/">How the CEMP Builder works</a> · <a href="/pricing/">Pricing</a></p></div></section>'''
    fee = f", the fee ({c['fee'].split(' (')[0][:40]})" if c["fee"] and len(c["fee"]) < 60 else ""
    desc = f"Who reviews assisted living CEMPs in {cn} County, how to submit, the documents you need and why plans are sent back. Updated {c['updated']}."
    page(url.strip("/"), f"{cn} County ALF CEMP Requirements | Surveyday", body, desc, trail=[("Counties", "/counties/"), (f"{cn} County", url)])
_rows = "".join(f'<li data-n="{c["n"].lower()}"><a href="/counties/{c["slug"]}/"><b>{c["n"]} County</b><span>{"Submission method confirmed" if c["verified"] and c["method"] else "Contacts and statewide requirements" if not c["verified"] else "Checked against county pages"}</span></a></li>' for c in _CJ["counties"])
n_ver = sum(1 for c in _CJ["counties"] if c["verified"])
page("counties", "Florida ALF CEMP Requirements by County | Surveyday",
     ph("CEMP requirements by county", f"Who reviews assisted living emergency plans in each of Florida's 67 counties, how to submit and what each county adds. {n_ver} counties are checked against their own published pages.")
     + f'''<section class="sec paper" id="all"><div class="wrap"><label class="lbl" for="cfilter">Find your county</label><input class="inp cfilter" id="cfilter" type="search" placeholder="Type a county name" autocomplete="off" data-cfilter>
  <ul class="clist" id="clist">{_rows}</ul><p class="cdisc">{DISCLAIM}</p></div></section>''' + brow(cta, "Free snapshot"),
     f"Assisted living CEMP requirements for all 67 Florida counties: reviewing office, how to submit, fees and county additions. {n_ver} checked against county pages.",
     trail=[("Counties", "/counties/")])

from guides import GUIDES
def _cite(rid):
    if not rid: return "Source: county requirements (see By county below)"
    r = _RI[rid]
    return "Surveyday recommendation" if r["class"] == "SITE POLICY" else f'Source: {_src_link(r)}'
def guide_page(slug):
    G = GUIDES[slug]
    facts = "".join(f'<li><small>{a}</small><b>{b}</b><span class="gsrc">{_cite(c)}</span></li>' for a, b, c in G["facts"])
    what = "".join(f"<p>{p}</p>" for p in G["what"])
    covers = "".join(f'<li><span class="bx" aria-hidden="true"></span><div><b>{t}</b><p>{w}</p><small class="dsrc">{_cite(c)}</small></div><span></span></li>' for t, w, c in G["covers"])
    steps = "".join(f'<li><h3>{t}</h3><p>{w}</p><small>{_cite(c)}</small></li>' for t, w, c in G["steps"])
    mist = "".join(f'<li><b>{t}</b><p>{w}</p><small>{_cite(c)}</small></li>' for t, w, c in G["mistakes"])
    county = ""
    if G["county_kw"]:
        rows = []
        for c in _CJ["counties"]:
            ck = G.get("county_key")
            xs = list(_cr_items(c["n"], ck)) if ck else [(e, "", "") for e in c["extras"] if re.search(G["county_kw"], e, re.I)]
            if xs: rows.append(f'<li><a href="/counties/{c["slug"]}/"><b>{c["n"]} County</b></a><span>{"; ".join(_html.escape(t) + (f' <small class="dsrc">(<a href="{_html.escape(u)}" target="_blank" rel="noopener">{_html.escape(src)}</a>)</small>' if u else "") for t, src, u in xs)}</span></li>')
        if rows:
            county = f'''<section class="sec" id="by-county"><div class="wrap narrow"><span class="eyebrow">By county</span><h2>What counties add</h2><p class="mut clead">From each county's own published requirements, checked {_CR['checked']}. Your county isn't listed? It hasn't published anything extra that we've found; follow the statewide requirements above, and see <a href="/counties/">your county's page</a>.</p><ul class="cty-add">{"".join(rows)}</ul></div></section>'''
    builder = "".join(f"<li>{TICK}{x}</li>" for x in G["builder"])
    body = f'''<section class="hero soon-h guide-h"><div class="wrap narrow rv-hero"><span class="eyebrow">Guide</span><h1>{G["h1"]}</h1><p class="lede">{G["lede"]}</p>
  <ul class="gfacts">{facts}</ul></div></section>
<section class="sec paper" id="what"><div class="wrap narrow gprose"><span class="eyebrow">What it is</span><h2>What it is, and who approves it</h2>{what}</div></section>
<section class="sec" id="covers"><div class="wrap narrow"><span class="eyebrow">What it covers</span><h2>What goes in it</h2><ul class="checklist">{covers}</ul></div></section>
<section class="sec tint" id="steps"><div class="wrap narrow"><span class="eyebrow">Step by step</span><h2>How to get it done</h2><ol class="afterl">{steps}</ol></div></section>
<section class="sec" id="mistakes"><div class="wrap narrow"><span class="eyebrow">Avoid delays</span><h2>Common mistakes</h2><ul class="back">{mist}</ul></div></section>
{county}
<section class="sec green" id="waitlist"><div class="wrap narrow gwait"><span class="eyebrow">Coming to Surveyday</span><h2>The {G["tool"]}</h2><p>Included in every facility plan at no extra cost when it's released.</p><ul class="soonpts">{builder}</ul>
  <form class="card notify" data-tool="{slug}" novalidate><label for="nf-{slug}"><b>Email me when it's ready</b></label><div class="nrow"><input class="inp" id="nf-{slug}" type="email" autocomplete="email" placeholder="you@yourfacility.com"><button class="btn" type="submit">Notify me</button></div><p class="nmsg" role="status" aria-live="polite"></p>
  <p class="nfine">We'll only use your email to tell you when it's ready.</p></form>
  <p class="soonnow">Available now: <a href="/">the emergency plan (CEMP) builder</a> and a <a href="/#start">free facility snapshot</a>.</p></div></section>
<section class="sec" id="note"><div class="wrap narrow"><p class="cdisc">{DISCLAIM.replace("the county's reviewers", "the reviewing authority")} Fire codes quoted here are the Florida Fire Prevention Code's NFPA editions; your fire authority's interpretation governs.</p></div></section>'''
    page(slug, G["title"], body, G["desc"], trail=[(G["name"], f"/{slug}/")])
for _g in GUIDES: guide_page(_g)

# hand-written pages get the same head
for f, path, title, desc in [("privacy/index.html", "/privacy/", "Privacy statement | Surveyday", "What Surveyday's website and CEMP Builder keep, why, and your choices. Never enter resident names or health information."),
                             ("terms/index.html", "/terms/", "Terms of use | Surveyday", "The terms for using Surveyday's website, free facility snapshot and CEMP Builder for Florida assisted living facilities.")]:
    fp = os.path.join(ROOT, f); t = seo.static_head(open(fp).read(), path, title, desc, (_crumbs((title.split(" |")[0], path)),)); open(fp, "w").write(t)
n = seo.write_robots_and_sitemap(SEO_DATE)
print(f"built the homepage, pricing, about, how-it-works, the tool pages and the county pages; sitemap has {n} pages")
