"""Builds the homepage layout options (/options/a/, /b/, /c/) and the pages they link to (/pricing/, /about/,
/how-it-works/) from the sections of index.html, so every page shows the same content.
Run: python3 qa/tools/make_layouts.py"""
import os, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
src = open(os.path.join(ROOT, "index.html")).read()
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
  <div class="pcta"><a class="btn" href="#start" data-start-h>Start with a free snapshot</a><a class="link" href="/pricing/">See full pricing</a></div></div></div></section>'''
fnote = '''<section class="sec" id="about"><div class="wrap"><div class="fnote">
  <div class="portrait sm" id="portrait" aria-hidden="true"><span class="mono">SD</span></div>
  <div><p class="fq">“Built by an assisted living owner and administrator who files CEMPs in Palm Beach County every year.”</p><p class="who" id="who"><b>Founder of Surveyday</b></p></div>
  <a class="btn quiet" href="/about/">Our story</a></div></div></section>'''
faqt = f'''<section class="sec" id="faq"><div class="wrap faq"><div><h2>Common questions</h2><p class="mut" style="margin-top:14px"><a href="/pricing/#faq">See all questions</a></p></div><div>{"".join(details[i] for i in (0, 1, 3))}</div></div></section>'''
heroB = f'''<section class="hero heroB" id="start">{contours}<div class="wrap">
  <h1>Your emergency plan, written for your county.</h1>
  <p class="lede">Start with your facility's address. See your zones, the nearest help, who reviews your plan and what they'll ask for. Then build the complete CEMP in one place.</p>
  {find}<p class="resume" id="resume" hidden></p>{demo}</div></section>'''
tabs = [("snapshot", "The free snapshot", showlist), ("how", "How it works", howlist), ("checks", "What we check", '<p class="tl">Built from county-approved Palm Beach plans, the county\'s published guide and AHCA\'s criteria.</p>' + checks.replace('class="checks"', 'class="checks lt"')), ("price", "Pricing", plans)]
explore = '<section class="sec paper" id="explore"><div class="wrap"><div class="lead"><h2>Everything in one place</h2><p>Pick a topic. Nothing here needs an account.</p></div><div class="tabs" role="tablist" aria-label="Explore Surveyday">' + "".join(f'<button type="button" role="tab" id="tab-{k}" aria-controls="tp-{k}" aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}">{t}</button>' for i, (k, t, _) in enumerate(tabs)) + "</div>" + "".join(f'<div class="tp" role="tabpanel" id="tp-{k}" aria-labelledby="tab-{k}"{"" if i == 0 else " hidden"}>{c}</div>' for i, (k, t, c) in enumerate(tabs)) + "</div></section>"
soon = '''<section class="sec" id="soon"><div class="wrap"><div class="lead"><h2>New tools, included in every plan</h2><p>As each one is released it joins every facility plan at no extra cost.</p></div><div class="soonlist">
  <div class="card"><b>EECP</b><p>Generator power and cooling plan, with the county's criteria.</p></div><div class="card"><b>Fire safety plan</b><p>Written for your fire authority's yearly approval.</p></div>
  <div class="card"><b>Generator checklists</b><p>Weekly and monthly testing logs, ready to print.</p></div><div class="card"><b>Licensing tools</b><p>Opening and renewing an assisted living license.</p></div></div></div></section>'''
cta = '<section class="sec green" id="cta"><div class="wrap ctab"><h2>Start with your address</h2><p>The facility snapshot is free and takes about 30 seconds.</p><a class="btn sunbtn" href="/#start">Get your free snapshot</a></div></section>'

def page(path, title, body, desc=None, index=False):
    h = head.replace("<title>Surveyday · Emergency plans for Florida assisted living</title>", f"<title>{title}</title>")
    if path.startswith("options"): h = h.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="robots" content="noindex">')
    out = h + '<body>\n<header id="top"></header>\n<script src="/assets/site.js"></script>\n<main>\n' + body + '\n</main>\n<footer id="foot"></footer>\n<script src="/assets/home.js"></script>\n</body>\n</html>\n'
    d = os.path.join(ROOT, path); os.makedirs(d, exist_ok=True); open(os.path.join(d, "index.html"), "w").write("<!-- generated by qa/tools/make_layouts.py from index.html: do not edit -->\n" + out)

ph = lambda t, p: f'<header class="pagehead"><div class="wrap"><h1>{t}</h1><p>{p}</p></div></header>'
def banner(n, t):
    links = "".join(f'<a href="/options/{k.lower()}/"{" aria-current=page" if k == n else ""}>{k}</a>' for k in "ABC")
    return f'<div class="optbar" role="navigation" aria-label="Layout options"><div class="wrap"><span><b>Layout option {n}</b> · {t}</span><span class="optl">{links}<a href="/options/">All options</a></span></div></div>'
page("options/a", "Option A: Focused · Surveyday", banner("A", "Focused") + hero + shows + proof + pstrip + fnote)
page("options/b", "Option B: Guided story · Surveyday", banner("B", "Guided story") + heroB + how + about + pricing.replace(pricing[pricing.index('<div class="incl">'):pricing.index("</div>\n</section>")], "").replace('<div class="multi">', '<div class="multi">', 1) + faqt)
heroC = hero[:hero.index('<figure class="demo"')] + EXAMPLE + hero[hero.index("</figure>") + 9:]
howC = how.replace('<li><h3>Add your facility</h3><p>Enter your AHCA license number. We match it to the state\'s list, so the plan is tied to your facility.</p></li>', '<li><h3>Add your facility</h3><p>Enter your AHCA license number. We match it to the state\'s list, so the plan is tied to your facility.</p><span class="pill sun tag" data-price-tag>$199/year per facility</span></li>')
assert howC != how
page("options/c", "Option C · Surveyday", banner("C", "Focused, with your changes") + heroC + shows + howC + proof + about + pstrip)
page("pricing", "Pricing · Surveyday", ph("Pricing", "One plan for each licensed facility, billed once a year, with everything included.") + pricing.replace('<div class="lead"><h2>Simple pricing, per facility</h2><p>One plan for each licensed facility, billed once a year. Every plan includes everything.</p></div>', "") + soon + faq)
page("about", "About · Surveyday", ph("About Surveyday", "An independent company, built by an assisted living owner and administrator in Palm Beach County.") + about + voices)
page("how-it-works", "How it works · Surveyday", ph("How it works", "From your facility's address to a plan you can submit.") + shows + how + proof + cta)
OPTS = [("A", "Focused", "Hero with the moving sample, what the snapshot shows, proof, a price strip and a short founder note."),
        ("B", "Guided story", "Centered hero with the sample below, the four steps, the full founder quote, both price cards and three top questions."),
        ("C", "Focused, with your changes", "A's order plus the four steps (step 2 priced), the full founder quote before pricing, and an Example result in the hero instead of the moving sample.")]
cards = "".join(f'<a class="card optcard" href="/options/{k.lower()}/"><span class="pill{" sun" if k == "C" else ""}">Option {k}</span><h2>{t}</h2><p>{d}</p><span class="link">Open option {k}</span></a>' for k, t, d in OPTS)
page("options", "Layout options · Surveyday", ph("Homepage layout options", "For review only. These pages aren't linked from the live site.") + f'<section class="sec"><div class="wrap"><div class="optgrid">{cards}</div></div></section>')
print("built options a, b, c and pricing, about, how-it-works")
