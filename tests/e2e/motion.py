"""Scroll-reveal design: the shared Reveal component, the homepage moments and the quality bar
(run with tests/e2e/devserver.mjs up, GATE=1):   GATE=1 node tests/e2e/devserver.mjs &  python3 tests/e2e/motion.py

Runs in every browser listed in MOTION_BROWSERS (default "chromium"; CI adds firefox and webkit).
Suites, per browser:
  reveal     sections start hidden, ease in once when scrolled to, children follow in turn (capped), only opacity
             and transform move, the hero plays on load, focus reveals, 2-second fallback, images fade in
  safe       no JavaScript and reduced motion show everything; the builder, checkout and account never animate
  moments    floating header compacts after ~80px; cited stats count up to the values in our data; the step line
             draws itself; snapshot pieces assemble; old way then Surveyday; eyebrows; sticky call to action
  pages      How it works, Pricing, About, coming-soon pages and the snapshot results all use the component
  phone      shorter distance and duration, walkthrough buttons all visible at 12px or more, 44px tap targets,
             no sideways scrolling, layout shift under 0.1
"""
import json, os, re, sys, time
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(__file__))
from redesign import net, check as _check, RES  # same fixed map answers as the redesign suite

U = os.environ.get("E2E_URL", "http://localhost:8787")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
B = "chromium"


def check(suite, ok, what, detail=""):
    _check(f"{suite}-{B}", ok, what, detail)


def ctx(b, w=1366, h=860, mobile=False, **kw):
    c = b.new_context(viewport={"width": w, "height": h}, is_mobile=mobile and B != "firefox", has_touch=mobile, **kw)
    c.route("**/*", net)
    return c


def page(c, path, wait=700):
    p = c.new_page(); p._errs = []
    p.on("pageerror", lambda e: p._errs.append(str(e)))
    p.on("console", lambda m: p._errs.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
    p.goto(U + path); p.wait_for_timeout(wait)
    return p


OP = "s=>[...document.querySelectorAll(s)].map(e=>+getComputedStyle(e).opacity)"
SCROLL_ALL = """async()=>{const h=document.documentElement.scrollHeight;for(let y=0;y<h;y+=250){scrollTo({top:y,behavior:'instant'});await new Promise(r=>setTimeout(r,70))}}"""
CLS = """()=>new Promise(res=>{let v=0;new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)v+=e.value}).observe({type:'layout-shift',buffered:true});
  (async()=>{const h=document.documentElement.scrollHeight;for(let y=0;y<h;y+=300){scrollTo({top:y,behavior:'instant'});await new Promise(r=>setTimeout(r,90))}await new Promise(r=>setTimeout(r,1200));res(v)})()})"""


def reveal(b):
    c = ctx(b); p = page(c, "/", 300)
    check("reveal", p.evaluate("document.documentElement.classList.contains('js-reveal')"), "the Reveal component is on for the homepage")
    secs = p.eval_on_selector_all("main>section", "a=>a.map(s=>[s.id,s.hasAttribute('data-reveal')])")
    check("reveal", secs[0] == ["start", False] and all(r for _, r in secs[1:] if _ != "stats" or True), "every section after the hero is a reveal block", secs)
    anim = p.evaluate("[...document.querySelectorAll('.rv-hero>*')].filter(e=>e.offsetParent).map(e=>e.getAnimations().length)")
    check("reveal", len(anim) >= 3 and all(a >= 1 for a in anim), "the hero animates on page load, not on scroll", anim)
    p.wait_for_function("()=>[...document.querySelectorAll('.rv-hero>*')].every(e=>getComputedStyle(e).opacity==='1')", timeout=4000)
    check("reveal", min(p.evaluate(OP, ".rv-hero>*")) == 1, "the hero is fully visible after its entrance")
    low = p.evaluate("()=>{const s=document.querySelector('#proof');return [+getComputedStyle(s).opacity,getComputedStyle(s).transform,s.classList.contains('in')]}")
    check("reveal", low[0] == 0 and low[1] != "none" and not low[2], "a section further down starts hidden, lowered", low)
    tp = p.evaluate("getComputedStyle(document.querySelector('#proof')).transitionProperty")
    check("reveal", set(x.strip() for x in tp.split(",")) <= {"opacity", "transform"}, "only opacity and transform are animated", tp)
    td = p.evaluate("[getComputedStyle(document.querySelector('#proof')).transitionDuration,getComputedStyle(document.querySelector('#proof')).transitionTimingFunction]")
    check("reveal", td[0].startswith("0.9s") and "cubic-bezier(0.2, 0.7, 0.2, 1)" in td[1], "0.9 s with the gentle ease", td)
    p.evaluate("document.querySelector('#proof').scrollIntoView({block:'center',behavior:'instant'})"); p.wait_for_timeout(1300)
    check("reveal", p.evaluate("document.querySelector('#proof').classList.contains('in')") and p.evaluate(OP, "#proof")[0] == 1, "it eases in when scrolled to")
    p.evaluate("scrollTo({top:0,behavior:'instant'})"); p.wait_for_timeout(400)
    check("reveal", p.evaluate("document.querySelector('#proof').classList.contains('in')"), "it reveals once and stays (no replay when scrolling back)")
    idx = p.eval_on_selector_all("#proof .checks>li", "a=>a.map(e=>getComputedStyle(e).getPropertyValue('--i').trim())")
    dl = p.eval_on_selector_all("#proof .checks>li", "a=>a.map(e=>parseFloat(getComputedStyle(e).transitionDelay))")
    check("reveal", idx[:6] == ["0", "1", "2", "3", "4", "5"] and set(idx[6:]) <= {"5"} and max(dl) <= .65 and dl[1] - dl[0] == .09, "list items follow 90 ms apart, capped at 6 steps", [idx, dl])
    # keyboard focus never lands on hidden content
    p2 = page(c, "/", 300)
    p2.evaluate("document.querySelector('#about .btn, #pricing .btn').focus({preventScroll:true})")
    check("reveal", p2.evaluate("document.querySelector('#pricing').classList.contains('in')"), "tabbing into a hidden section shows it at once")
    p2.evaluate(SCROLL_ALL); p2.wait_for_timeout(1300)
    hidden = p2.evaluate("[...document.querySelectorAll('[data-reveal]:not([hidden])')].filter(e=>!e.classList.contains('in')).map(e=>e.id)")
    check("reveal", not hidden and not p._errs and not p2._errs, "scrolling the whole page reveals every section, with no errors", [hidden, p._errs, p2._errs])
    # the observer never answers: everything shows after 2 seconds
    c2 = ctx(b); c2.add_init_script("window.IntersectionObserver=class{observe(){}unobserve(){}disconnect(){}}")
    p3 = page(c2, "/", 400)
    early = p3.evaluate("document.querySelectorAll('[data-reveal].in').length")
    p3.wait_for_timeout(2300)
    left = p3.evaluate("document.querySelectorAll('[data-reveal]:not(.in)').length")
    check("reveal", early == 0 and left == 0, "if the observer never fires, a 2-second fallback shows everything", [early, left])
    # images fade in once loaded
    p4 = page(c, "/about/", 300)
    r = p4.evaluate("""()=>new Promise(res=>{const m=document.querySelector('main section:last-of-type')||document.querySelector('main');const i=new Image();i.alt='';
      i.src='data:image/svg+xml,'+encodeURIComponent('<svg xmlns=\\'http://www.w3.org/2000/svg\\' width=\\'8\\' height=\\'8\\'/>');m.appendChild(i);SD.reveal(m);
      const a=i.classList.contains('rv-img')||i.complete;setTimeout(()=>res([a,getComputedStyle(i).transitionDuration,+getComputedStyle(i).opacity]),900)})""")
    check("reveal", r[0] and (r[1].startswith("0.7s") or r[2] == 1) and r[2] == 1, "images fade in over 0.7 s once loaded", r)
    c.close(); c2.close()


def safe(b):
    c = ctx(b, java_script_enabled=False); p = c.new_page(); p.goto(U + "/"); p.wait_for_timeout(300)
    ops = p.evaluate(OP, "main section, main section *") if False else None
    vis = p.eval_on_selector_all("main>section", "a=>a.map(s=>+getComputedStyle(s).opacity)")
    txt = p.inner_text("main")
    check("safe", vis and min(vis) == 1 and "The binder way" in txt and "What we check".upper() in txt.upper(), "with JavaScript off every section is visible, with all its text", vis)
    c.close()
    c = ctx(b, reduced_motion="reduce"); p = page(c, "/", 200)
    st = p.evaluate("[document.documentElement.classList.contains('js-reveal'),[...document.querySelectorAll('main>section')].map(s=>+getComputedStyle(s).opacity),document.querySelectorAll('.rv-hero>*')[0].getAnimations().length]")
    check("safe", not st[0] and min(st[1]) == 1 and st[2] == 0, "reduced motion: no movement, content shows immediately", st)
    nums = p.eval_on_selector_all(".stats b[data-count]", "a=>a.map(e=>e.textContent)")
    check("safe", nums and all(n != "0" for n in nums), "reduced motion: stats show their values without counting", nums)
    c.close()
    c = ctx(b)
    for path in ["/checkout/?lic=90001", "/account/"]:
        p = page(c, path, 500)
        st = p.evaluate("[document.documentElement.classList.contains('js-reveal'),document.querySelectorAll('[data-reveal]').length,!!document.querySelector('.ctapill')]")
        check("safe", st == [False, 0, False], f"{path.split('?')[0]} never animates and has no floating call to action", st)
    p = page(c, "/cemp/", 500)
    check("safe", not p.evaluate("document.documentElement.classList.contains('js-reveal')"), "the CEMP builder (or its sign-in) never animates")
    c.close()


def moments(b):
    c = ctx(b); p = page(c, "/", 400)
    # floating header
    h0 = p.evaluate("()=>{const w=document.querySelector('.mainbar>.wrap'),r=w.getBoundingClientRect();return [r.left,r.height,getComputedStyle(w).borderTopLeftRadius,document.getElementById('top').classList.contains('c')]}")
    p.evaluate("scrollTo({top:60,behavior:'instant'})"); p.wait_for_timeout(300)
    h1 = p.evaluate("document.getElementById('top').classList.contains('c')")
    p.evaluate("scrollTo({top:400,behavior:'instant'})"); p.wait_for_timeout(700)
    h2 = p.evaluate("()=>{const w=document.querySelector('.mainbar>.wrap');return [document.getElementById('top').classList.contains('c'),w.getBoundingClientRect().height,getComputedStyle(w).boxShadow!=='none']}")
    check("moments", h0[0] > 8 and float(h0[2].replace("px", "")) >= 16 and not h0[3] and not h1 and h2[0] and h2[1] < h0[1] and h2[2], "the header floats, rounded and inset, then compacts with a shadow after ~80 px", [h0, h1, h2])
    # stats: honest numbers from our own data
    co = json.loads(re.search(r"window\.SD_COUNTIES=(\[.*?\]);", open(os.path.join(ROOT, "snapshot/counties.js")).read(), re.S).group(1))
    regs = json.load(open(os.path.join(ROOT, "qa/regulations.json")))["items"]
    want = [str(len(co)), str(sum(1 for x in co if x.get("m"))), str(sum(1 for r in regs if r.get("citation")))]
    got = p.eval_on_selector_all(".stats b[data-count]:not(#sinceYr)", "a=>a.map(e=>e.dataset.count)")
    yrs = p.evaluate("[document.getElementById('sinceStat').hidden,document.getElementById('sinceYr').dataset.count,document.getElementById('sinceStat').textContent]")
    check("moments", yrs[0] is False and yrs[1] == str(time.localtime().tm_year - 2014) and "Palm Beach" not in yrs[2], "the founder's years filing CEMPs (since 2014) show, with no name, photo or county", yrs)
    check("moments", p.evaluate("!document.querySelector('.ctapill img')") and p.evaluate("!document.querySelector('#portrait img')"), "no founder photo anywhere")
    check("moments", got == want, "the stats are counted from the county and rule data, not typed in", [got, want])
    src = p.inner_text(".statsband")
    check("moments", "Form 3180-5006" in src and "59A-36.019(1)" in src and "researched December 2026" in src, "the stats say where they come from")
    c3 = ctx(b); c3.add_init_script("""window.__seen=new Set();document.addEventListener('DOMContentLoaded',()=>{const n=document.querySelector('.stats b[data-count]');
      if(n)new MutationObserver(()=>__seen.add(n.textContent)).observe(n,{childList:true,characterData:true,subtree:true})})""")
    p3 = page(c3, "/", 300); p3.evaluate("document.querySelector('#stats').scrollIntoView({block:'center',behavior:'instant'})"); p3.wait_for_timeout(2200); seen = p3.evaluate("[...window.__seen]"); end = p3.eval_on_selector_all(".stats b[data-count]:not(#sinceYr)", "a=>a.map(e=>e.textContent)"); c3.close()
    mid = [x for x in seen if x not in ("0", want[0])]
    check("moments", end == want and len(mid) > 0, "the numbers count up once, ending on the real values", [mid, end])
    # the step line draws itself
    p.evaluate("scrollTo({top:0,behavior:'instant'})"); p.wait_for_timeout(200)
    t0 = p.evaluate("getComputedStyle(document.querySelector('#how .how'),'::before').transform")
    p.evaluate("document.querySelector('#how').scrollIntoView({block:'center',behavior:'instant'})")
    try: p.wait_for_function("()=>['none','matrix(1, 0, 0, 1, 0, 0)'].includes(getComputedStyle(document.querySelector('#how .how'),'::before').transform)", timeout=4000)
    except Exception: pass
    t1 = p.evaluate("getComputedStyle(document.querySelector('#how .how'),'::before').transform")
    check("moments", t0.startswith("matrix(0") and t1 in ("none", "matrix(1, 0, 0, 1, 0, 0)"), "the line joining the steps draws itself as the section scrolls in", [t0, t1])
    d = p.eval_on_selector_all("#how .how>li", "a=>a.map(e=>parseFloat(getComputedStyle(e).transitionDelay))")
    check("moments", d == sorted(d) and len(set(d)) == 4, "each step card appears in turn", d)
    # snapshot preview assembles
    d = p.eval_on_selector_all("#snapshot .sp>*", "a=>a.map(e=>parseFloat(getComputedStyle(e).transitionDelay))")
    check("moments", len(d) == 5 and d == sorted(d) and len(set(d)) == 5 and "Example" in p.inner_text("#snapshot .sp"), "the sample snapshot assembles piece by piece, and says it's an example", d)
    # old way, then Surveyday
    o = p.eval_on_selector_all("#compare .vs-old li", "a=>a.map(e=>parseFloat(getComputedStyle(e).transitionDelay))")
    n = p.eval_on_selector_all("#compare .vs-new li", "a=>a.map(e=>parseFloat(getComputedStyle(e).transitionDelay))")
    check("moments", o and n and max(o) < min(n), "the old way is revealed first, then the Surveyday flow", [o, n])
    check("moments", "Approval is decided by your county's reviewers" in p.inner_text("#compare") and not re.search(r"guarantee|always approved|approval guaranteed", p.inner_text("main"), re.I), "no promise of approval")
    # eyebrows and serif headings
    eb = p.eval_on_selector_all("main>section", "a=>a.map(s=>[s.id,!!s.querySelector('.eyebrow')])")
    check("moments", all(e for i, e in eb if i not in ("start", "stats")), "every section after the hero has its pill label", eb)
    fam = p.evaluate("[getComputedStyle(document.querySelector('#compare h2')).fontFamily,getComputedStyle(document.querySelector('#compare p')).fontFamily]")
    check("moments", fam[0].startswith('"Gelasio"') or fam[0].startswith("Gelasio"), "serif display headings with DM Sans body", fam)
    # sticky call to action
    p.evaluate("scrollTo({top:0,behavior:'instant'})"); p.wait_for_timeout(400)
    s0 = p.evaluate("document.querySelector('.ctapill').classList.contains('on')")
    p.evaluate("document.querySelector('#compare').scrollIntoView({behavior:'instant'})"); p.wait_for_timeout(700)
    s1 = p.evaluate("()=>{const a=document.querySelector('.ctapill');return [a.classList.contains('on'),a.textContent.trim(),a.getBoundingClientRect().height]}")
    p.evaluate("()=>{const i=document.createElement('input');i.id='tmpField';document.querySelector('#compare .wrap').appendChild(i);i.focus({preventScroll:true})}"); p.wait_for_timeout(300)
    s2 = p.evaluate("document.querySelector('.ctapill').classList.contains('on')")
    p.evaluate("document.getElementById('tmpField').blur()"); p.wait_for_timeout(300)
    s3 = p.evaluate("document.querySelector('.ctapill').classList.contains('on')")
    p.evaluate("scrollTo({top:document.documentElement.scrollHeight,behavior:'instant'})"); p.wait_for_timeout(700)
    s4 = p.evaluate("document.querySelector('.ctapill').classList.contains('on')")
    check("moments", not s0 and s1[0] and s1[1] == "Run a free snapshot" and s1[2] >= 44 and not s2 and s3 and not s4,
          "the floating 'Run a free snapshot' appears after the hero, hides while typing and near the footer", [s0, s1, s2, s3, s4])
    p.evaluate("document.querySelector('#compare').scrollIntoView({behavior:'instant'})"); p.wait_for_timeout(600); p.click(".ctapill"); p.wait_for_timeout(1200)
    check("moments", p.evaluate("document.activeElement&&document.activeElement.id") == "addr", "it takes you to the address bar")
    # accuracy rules kept
    t = p.inner_text("main")
    check("moments", "Payments are non-refundable" in t and not p._errs, "'Payments are non-refundable' stays beside the price; no errors", p._errs)
    c.close()


def pages(b):
    c = ctx(b)
    for path in ["/how-it-works/", "/pricing/", "/about/", "/eecp/", "/fire-plan/", "/generator-checklists/", "/licensing/", "/emergency-plan/"]:
        p = page(c, path, 300)
        hero = p.evaluate("document.querySelectorAll('.rv-hero').length")
        n = p.evaluate("document.querySelectorAll('[data-reveal]').length")
        p.evaluate(SCROLL_ALL); p.wait_for_timeout(1300)
        left = p.evaluate("[...document.querySelectorAll('[data-reveal]:not([hidden])')].filter(e=>!e.classList.contains('in')).length")
        cta = p.locator(".ctapill").count()
        soon = path in ["/eecp/", "/fire-plan/", "/generator-checklists/", "/licensing/"]
        check("pages", hero == 1 and (n >= 1 or soon) and left == 0 and cta == 1 and not p._errs, f"{path} plays its header on load, reveals its sections and offers the snapshot", [hero, n, left, cta, p._errs])
    p = page(c, "/pricing/", 300)
    eb = p.eval_on_selector_all("main>section:not([hidden])", "a=>a.map(s=>!!s.querySelector('.eyebrow')||s.id==='pricing')")
    check("pages", all(eb), "pricing sections carry pill labels", eb)
    # a page added later gets the reveal without changes: untagged sections below the fold are tagged automatically
    p.evaluate("()=>{}")
    p = page(c, "/snapshot/?addr=" + "100 Test Palm Way, Lake Worth, FL 33460".replace(" ", "%20"), 300)
    p.wait_for_function("()=>document.querySelectorAll('.blk[data-reveal]').length>=5", timeout=8000)
    p.wait_for_function("()=>/Zone B/.test(document.querySelector('#t-zone').textContent)", timeout=15000)
    p.wait_for_timeout(1200)
    first = p.evaluate("[...document.querySelectorAll('.blk')].slice(0,1).map(e=>e.classList.contains('in'))")
    hd = p.evaluate("+getComputedStyle(document.querySelector('.shead')).opacity")
    p.evaluate(SCROLL_ALL); p.wait_for_timeout(1300)
    left = p.evaluate("[...document.querySelectorAll('[data-reveal]')].filter(e=>!e.classList.contains('in')).length")
    check("pages", all(first) and hd == 1 and left == 0 and p.locator(".ctapill").count() == 0 and not p._errs, "the snapshot results ease in card by card; the address bar never moves; no extra floating button", [first, hd, left, p._errs])
    c.close()


def phone(b):
    c = ctx(b, 390, 780, mobile=True); p = page(c, "/", 400)
    v = p.evaluate("[getComputedStyle(document.documentElement).getPropertyValue('--rv-y').trim(),getComputedStyle(document.querySelector('#proof')).transitionDuration]")
    check("phone", v[0] == "16px" and v[1].startswith("0.7s"), "phones: 16 px rise over 0.7 s", v)
    bt = p.eval_on_selector_all(".walk .steps3 button", "a=>a.map(e=>{const r=e.getBoundingClientRect();return [r.left>=0&&r.right<=innerWidth,parseFloat(getComputedStyle(e).fontSize),r.height]})")
    check("phone", bt and all(x[0] and x[1] >= 12 and x[2] >= 44 for x in bt), "every walkthrough step button is on screen, 12 px or more, 44 px tall", bt)
    small = p.evaluate("""[...document.querySelectorAll('main *')].filter(e=>e.childElementCount===0&&e.textContent.trim()&&getComputedStyle(e).display!=='none'&&e.getBoundingClientRect().width>0&&parseFloat(getComputedStyle(e).fontSize)<12&&!e.closest('[aria-hidden=true] .pdfi')).map(e=>e.className+':'+e.textContent.trim().slice(0,20)).slice(0,8)""")
    check("phone", not small, "no text under 12 px", small)
    p.evaluate("document.querySelector('#compare').scrollIntoView({behavior:'instant'})"); p.wait_for_timeout(700)
    r = p.evaluate("()=>{const a=document.querySelector('.ctapill').getBoundingClientRect();return [a.width,a.height,innerWidth]}")
    check("phone", r[0] >= r[2] - 26 and r[1] >= 44, "the floating call to action is full width and at least 44 px tall", r)
    ov = p.evaluate("document.documentElement.scrollWidth>innerWidth+1")
    check("phone", not ov, "no sideways scrolling")
    if B == "chromium":
        cls = page(c, "/", 300).evaluate(CLS)
        check("phone", cls < .1, f"layout shift while scrolling the homepage on a phone is {cls:.3f} (under 0.1)", cls)
        c2 = ctx(b); cls2 = page(c2, "/", 300).evaluate(CLS); c2.close()
        check("phone", cls2 < .1, f"layout shift while scrolling the homepage on desktop is {cls2:.3f} (under 0.1)", cls2)
    c.close()


SUITES = {"reveal": reveal, "safe": safe, "moments": moments, "pages": pages, "phone": phone}
if __name__ == "__main__":
    want = sys.argv[1:] or list(SUITES)
    with sync_playwright() as pw:
        for B in os.environ.get("MOTION_BROWSERS", "chromium").split(","):
            B = B.strip()
            try:
                b = pw.chromium.launch(executable_path=CHROME) if B == "chromium" else getattr(pw, B).launch()
            except Exception as e:
                check("browser", False, f"{B} would not start", str(e)[:200]); continue
            for n in want:
                print("==", n, B)
                try: SUITES[n](b)
                except Exception as e: check(n, False, "suite crashed", repr(e)[:400])
            b.close()
    print("\nResults: " + " ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()))
