"""Guided-path checks (run with tests/e2e/devserver.mjs up):  python3 tests/e2e/guided.py

Suites:
  modes      all uploads / manual only / mixed, through the admin "Load test facility" data
  progress   100% only when everything is complete; header, stepper, Overview and panel agree on every screen
  lookup     the address lookup updates Overview without navigating (geocoder mocked)
  exits      an exit on an inside wall fails the plan check; every route ends at an outside exit
  docs       uploaded document beats a looked-up value; a typed value is kept and flagged
  once       no data field has two inputs anywhere in the guided path
  readonly   Documents has no inputs
  dates      no Confirm buttons; the reminder switch enrolls every date
  email      test email: 200 and one email listing every date; a second click within 60 s gets the friendly 429
  migrate    a project saved before the overhaul opens with the same progress and the same documents
  mobile     manual mode through the guided path at 375 px with no sideways scrolling
  a11y       every input has a label, every button a name, the amber color passes WCAG AA
"""
import json, os, sys, time, urllib.request
from playwright.sync_api import sync_playwright

U = os.environ.get("E2E_URL", "http://localhost:8787")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
J = lambda p: json.loads(urllib.request.urlopen(U + p).read())
RES = {}
EM = f"e2e-{int(time.time())}@example.com"


def check(suite, ok, what, detail=""):
    RES.setdefault(suite, [0, 0])[0 if ok else 1] += 1
    print(("  PASS " if ok else "  FAIL ") + f"[{suite}] {what}" + (f"  [{detail}]" if detail and not ok else ""))


def page(b, w=1300, h=900, route=None):
    ctx = b.new_context(viewport={"width": w, "height": h})
    pg = ctx.new_page()
    pg._errs = []
    pg.on("pageerror", lambda e: pg._errs.append(str(e)))
    pg.route("**/*", route or (lambda r: r.continue_() if r.request.url.startswith(U) else r.abort()))
    pg.goto(U + "/cemp/")
    pg.evaluate("(async()=>{try{const m=await import('/pdfjs/pdf.mjs');m.GlobalWorkerOptions.workerSrc='/pdfjs/pdf.worker.mjs';window.pdfjsLib=m}catch(e){}})()")
    pg.wait_for_timeout(500)
    return pg


def load(pg, mode):
    pg.evaluate("Object.defineProperty(window.SDACCT,'admin',{get:()=>true})")
    pg.evaluate("m=>window.SDTEST.load(m)", "manual" if mode == "mixed" else mode)
    pg.wait_for_timeout(600)
    if mode == "mixed":  # typed answers, plus the EECP and the license uploaded
        pg.evaluate("""async()=>{const S=window.SDTEST,FS=window.ATT.FILES;const f=new File([S.pdf('Emergency Environmental Control Plan',[APP.d.name,APP.d.addr+', '+APP.d.city,'Make: Generac  Model: RG022  Size: 22 kW','[X] Fixed generator','Type of Fuel: [X] Propane','Fuel Distributor: Sunshine Propane'])],'Mixed EECP.pdf',{type:'application/pdf'});
          await FS.put('x_eecp',f);await S.read(f,'eecp');const l=new File([S.pdf('License',[APP.d.name,'Expiration Date: 1/6/2028'])],'Mixed license.pdf',{type:'application/pdf'});await FS.put('x_lic',l);await S.date(l,'x_lic');APP.refresh()}""")
        pg.wait_for_timeout(800)


def prog(pg):
    return pg.evaluate("planProgress().pct")


def guided_screens(pg):
    pg.evaluate("guideGo(0)")
    pg.wait_for_timeout(300)
    out = []
    for _ in range(12):
        out.append(pg.evaluate("location.hash"))
        nx = pg.query_selector('#gbar [data-gmove="1"]')
        if not nx:
            break
        yield pg
        nx.click()
        pg.wait_for_timeout(350)
    yield pg


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None)
    t0 = time.time()

    # ---- modes + progress agreement
    for mode in ["uploads", "manual", "mixed"]:
        print(f"\n== mode: {mode}")
        pg = page(b)
        load(pg, mode)
        st = pg.evaluate("JSON.stringify({p:planProgress().pct,f:SDFLOOR.status(),docs:docCount(),dates:dateStats()})")
        s = json.loads(st)
        check("modes", s["p"] == 100, f"{mode}: plan progress 100%", st + " " + json.dumps(pg.evaluate("planProgress()"))[:400] + json.dumps([c["t"] for c in pg.evaluate("APP.checks()") if not c["ok"] and not c.get("na")])[:400])
        check("modes", s["f"]["ready"] and not s["f"]["issues"], f"{mode}: floor plan check passes", st)
        check("modes", s["docs"]["ready"] == s["docs"]["total"], f"{mode}: documents ready {s['docs']['ready']}/{s['docs']['total']}")
        check("modes", s["dates"]["dn"] == s["dates"]["t"], f"{mode}: dates set {s['dates']['dn']}/{s['dates']['t']}")
        bad = []
        for _ in guided_screens(pg):
            hd = pg.inner_text("#tbReady"); sp = pg.inner_text(".gprog")
            if "100%" not in hd or "100%" not in sp:
                bad.append((pg.evaluate("location.hash"), hd, sp))
        pg.evaluate("APP.go('home')"); pg.wait_for_timeout(300)
        ov = pg.inner_text("#v-home")
        check("progress", not bad and "Plan progress 100%" in ov, f"{mode}: header, stepper and Overview agree on every screen", json.dumps(bad)[:300])
        if mode == "manual":
            pg.evaluate("window.__fl=JSON.stringify(APP.d.att.floor);APP.d.att.floor={};APP.refresh()")
            p1 = prog(pg)
            pg.evaluate("APP.d.att.floor=JSON.parse(window.__fl);APP.d.licExp='';APP.refresh()")
            p2 = prog(pg)
            check("progress", p1 < 100 and p2 < 100, f"progress stays under 100% without a floor plan ({p1}%) or with a date missing ({p2}%)")
        check("modes", not pg._errs, f"{mode}: no page errors", "; ".join(pg._errs[:2]))
        pg.context.close()

    # ---- lookup refresh
    print("\n== lookup")
    GEO = {"candidates": [{"location": {"x": -80.0896, "y": 26.8337}, "score": 100, "attributes": {"Match_addr": "4404 Burns Rd, Palm Beach Gardens, Florida, 33410", "StAddr": "4404 Burns Rd", "City": "Palm Beach Gardens", "Subregion": "Palm Beach County", "Region": "Florida", "Postal": "33410", "Score": 100}}]}
    def rt(r):
        u = r.request.url
        if u.startswith(U): return r.continue_()
        if "findAddressCandidates" in u: return r.fulfill(status=200, content_type="application/json", body=json.dumps(GEO))
        return r.abort()
    pg = page(b, route=rt)
    pg.click('[data-start="new"]'); pg.wait_for_timeout(300); pg.click('[data-intro="done"]'); pg.wait_for_timeout(300)
    if pg.is_visible("#ackChk"): pg.check("#ackChk"); pg.click("#ackGo"); pg.wait_for_timeout(300)
    pg.evaluate("APP.go('home')"); pg.wait_for_timeout(300)
    before = pg.inner_text("#v-home .next")
    L = pg.locator("#homeAddr:visible"); L.fill("4404 Burns Rd, Palm Beach Gardens, FL 33410"); L.focus(); pg.keyboard.press("Enter")
    pg.wait_for_function("()=>!/address/i.test(document.querySelector('#v-home .next').innerText)", timeout=30000)
    after = pg.inner_text("#v-home .next")
    check("lookup", "address" in before.lower() and "address" not in after.lower(), "Overview 'Up next' updates after the lookup with no navigation", after[:80])
    pg.context.close()

    # ---- exits, docs, once, readonly, dates
    print("\n== plan, documents, dates")
    pg = page(b)
    load(pg, "manual")
    s = json.loads(pg.evaluate("JSON.stringify(SDFLOOR.status())"))
    check("exits", s["routes"] > 0 and s["endsOK"], f"every route ends at an outside exit ({s['routes']} routes)")
    pg.evaluate("APP.d.att.floor.vec.doors.find(x=>x.id==='d5').ext=true;APP.save()")
    s = json.loads(pg.evaluate("JSON.stringify(SDFLOOR.status())"))
    check("exits", any("inside wall" in i for i in s["issues"]) and s["endsOK"], "an exit on an inside wall fails the plan check, and routes still end at real exits", json.dumps(s))
    pg.evaluate("APP.d.att.floor.vec.doors.find(x=>x.id==='d5').ext=false;APP.save()")
    # uploaded document vs looked-up / typed values
    pg.evaluate("APP.d.fireAHJ='West Palm Beach';APP.d._auto=['fireAHJ'];APP.d._src={};APP.refresh()")
    pg.evaluate("""async()=>{const f=new File([window.SDTEST.pdf('Fire plan approval',['Approved by: City of West Palm Beach Fire Rescue','Approval date: '+new Date(APP.d.fireDate+'T12:00').toLocaleDateString('en-US')])],'Letter.pdf',{type:'application/pdf'});await window.ATT.FILES.put('x_fire',f);await window.SDTEST.read(f,'fire')}""")
    pg.wait_for_timeout(500)
    v = pg.evaluate("[APP.d.fireAHJ,(APP.d._srcPrev||{}).fireAHJ]")
    flags = [c["t"] for c in pg.evaluate("APP.checks()") if not c["ok"] and "match your fire plan" in c["t"]]
    check("docs", v[0].startswith("City of West Palm Beach") and v[1] == "West Palm Beach" and not flags, "uploaded document replaces a looked-up value (with Undo) and isn't flagged", json.dumps([v, flags]))
    pg.evaluate("APP.d.fireAHJ='Typed Fire Dept';APP.d._auto=[];APP.refresh()")
    flags = [c["t"] for c in pg.evaluate("APP.checks()") if not c["ok"] and "match your fire plan" in c["t"]]
    check("docs", len(flags) == 1, "a typed value that differs from the document is flagged", json.dumps(flags))
    # no field asked twice
    keys = {}
    for _ in guided_screens(pg):
        for k in pg.evaluate("[...document.querySelectorAll('.view:not([hidden]) [data-k]')].filter(e=>e.offsetParent!==null||e.type==='radio').map(e=>e.dataset.k)"):
            keys.setdefault(k, set()).add(pg.evaluate("location.hash") + "|" + pg.evaluate("(document.querySelector('#v-plan h1')||{}).innerText||''"))
    dup = {k: list(v) for k, v in keys.items() if len(v) > 1}
    check("once", not dup, f"each of {len(keys)} fields has one place in the guided path", json.dumps(dup)[:300])
    # documents: review only
    n = 0
    for i in pg.evaluate("Object.keys(ATT.gaps())"):
        pg.evaluate("id=>ATT.open(id)", i); pg.wait_for_timeout(250)
        n += pg.evaluate("[...document.querySelectorAll('#wsForm input,#wsForm select,#wsForm textarea,.ws-act input')].filter(e=>e.type!=='file'&&e.offsetParent!==null).length")
    pg.keyboard.press("Escape")
    check("readonly", n == 0, "Documents has no inputs", str(n))
    # dates
    pg.evaluate("APP.go('dates')"); pg.wait_for_timeout(600)
    check("dates", not pg.query_selector("[data-rok]"), "no Confirm buttons on Dates")
    check("dates", pg.evaluate("radarItems().filter(x=>x.date&&x.type!=='info').every(x=>x.ok)"), "every entered date counts as confirmed")
    pg.context.close()

    # ---- reminders + email (signed in)
    print("\n== reminders and email")
    pg = page(b)
    pg.evaluate("localStorage.setItem('sd-saveinfo','1')")
    if not pg.is_visible("#acEmail"):
        if pg.is_visible("#acctOv"):
            x = pg.query_selector('[data-ac="signin"]')
            x and x.click()
        else:
            pg.click("#acctBtn")
        pg.wait_for_selector("#acEmail")
    pg.fill("#acEmail", EM); pg.click('[data-ac="start"]'); pg.wait_for_selector("#acCode")
    code = [w for w in J("/__mail")["subject"].split() if w.isdigit()][0]
    pg.fill("#acCode", code); pg.click('[data-ac="code"]'); pg.wait_for_timeout(2000)
    if pg.query_selector('[data-ac="savehere"]'): pg.click('[data-ac="savehere"]'); pg.wait_for_timeout(1200)
    pg.keyboard.press("Escape"); pg.evaluate("document.querySelector('#acctOv')&&document.querySelector('#acctOv').remove()")
    load(pg, "manual")
    pg.evaluate("APP.go('dates')"); pg.wait_for_timeout(1500)
    sw = pg.query_selector("#rdAll")
    if sw: sw.check(); pg.wait_for_timeout(2500)
    rec = J("/__get?k=r2:u:" + EM) or {}
    items = [i for f in rec.get("facilities", {}).values() for i in f["items"]]
    want = pg.evaluate("radarItems().filter(x=>x.ok&&x.due&&x.type!=='info'&&x.due>=new Date().toLocaleDateString('en-CA')).length")
    check("dates", bool(sw) and rec.get("on") and len(items) == want, f"the one switch turns reminders on and enrolls every date ({len(items)}/{want})")
    pg.evaluate("APP.d.licExp=new Date(Date.now()+500*864e5).toLocaleDateString('en-CA');APP.refresh()"); pg.wait_for_timeout(1500)
    rec2 = J("/__get?k=r2:u:" + EM) or {}
    lic = [i["due"] for f in rec2.get("facilities", {}).values() for i in f["items"] if i["type"] == "license"]
    check("dates", lic and lic[0] == pg.evaluate("APP.d.licExp"), "changing a date re-enrolls it automatically", json.dumps(lic))
    n0 = len(J("/__mails"))
    pg.evaluate("APP.go('dates')"); pg.wait_for_timeout(600)
    with pg.expect_response(lambda r: "/api/remind" in r.url and "mytest" in (r.request.post_data or "")) as r1:
        pg.click("#rdMyTest")
    pg.wait_for_timeout(800)
    m = J("/__mails")[n0:]
    body = (m[0].get("text") or "") if m else ""
    check("email", r1.value.status == 200 and len(m) == 1 and body.count("\n- ") >= want - 1, f"test email: 200, one email, lists every date ({body.count(chr(10)+'- ')} lines)")
    pg.evaluate("APP.go('dates')"); pg.wait_for_timeout(500)
    with pg.expect_response(lambda r: "/api/remind" in r.url and "mytest" in (r.request.post_data or "")) as r2:
        pg.click("#rdMyTest")
    pg.wait_for_timeout(500)
    check("email", r2.value.status == 429 and "minute" in pg.inner_text("#reminders"), "a second test within 60 s gets 429 and a friendly message")
    pg.context.close()

    # ---- admin cleanup of QA data (signed in as an admin; removes the enrollment made above)
    print("\n== admin cleanup")
    pg = page(b)
    pg.evaluate("localStorage.setItem('sd-saveinfo','1')")
    if not pg.is_visible("#acEmail"):
        pg.click("#acctBtn"); pg.wait_for_selector("#acEmail")
    pg.fill("#acEmail", "e2e-manual@example.com"); pg.click('[data-ac="start"]'); pg.wait_for_selector("#acCode")
    code = [w for w in J("/__mail")["subject"].split() if w.isdigit()][0]
    pg.fill("#acCode", code); pg.click('[data-ac="code"]'); pg.wait_for_timeout(1500)
    pg.goto(U + "/admin/"); pg.wait_for_timeout(800)
    pg.click('[data-tab="clean"]'); pg.wait_for_selector('[data-cl="testy"]')
    listed = EM in pg.inner_text("#app")
    pg.click('[data-cl="testy"]'); pg.wait_for_timeout(200)
    pg.once("dialog", lambda d: d.accept())
    pg.click('[data-cl="rm"]'); pg.wait_for_function("()=>/Removed/.test(document.querySelector('.cl .note').textContent)", timeout=15000)
    gone = not J("/__get?k=r2:u:" + EM)
    check("admin", listed and gone and EM not in pg.inner_text("#app"), "admin lists test enrollments and projects and removes them in bulk", pg.inner_text(".cl .note"))
    pg.context.close()

    # ---- room-split suggestion after an import that came in as one big space
    print("\n== floor")
    pg = page(b)
    load(pg, "manual")
    pg.evaluate("""()=>{const V=APP.d.att.floor.vec;const xs=V.rooms.flatMap(r=>r.pts.map(p=>p[0])),ys=V.rooms.flatMap(r=>r.pts.map(p=>p[1]));const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);V.rooms=[{id:'big',name:'Building outline',living:true,pts:[[x0,y0],[x1,y0],[x1,y1],[x0,y1]]}];V.halls=[];APP.save()}""")
    pg.evaluate("APP.go('floor')"); pg.wait_for_timeout(1000)
    for t in pg.query_selector_all("[data-uptab],[data-fptab]"):
        if "Mark" in t.inner_text(): t.click(); pg.wait_for_timeout(600); break
    shown = pg.is_visible(".splitsug")
    if shown: pg.click('[data-upact="split"]'); pg.wait_for_timeout(600)
    names = pg.evaluate("APP.d.att.floor.vec.rooms.map(r=>r.name)")
    check("floor", shown and names == ["Bedroom wing", "Common area", "Dining"] and not pg.is_visible(".splitsug"), "one-tap room split is offered after a one-space import", json.dumps(names))
    pg.context.close()

    # ---- the drawing panel on a brand-new project must lay out normally (guide styles once squashed it)
    pg = page(b)
    pg.click('[data-start="new"]'); pg.wait_for_timeout(300); pg.click('[data-intro="done"]'); pg.wait_for_timeout(300)
    if pg.is_visible("#ackChk"): pg.check("#ackChk"); pg.click("#ackGo"); pg.wait_for_timeout(300)
    pg.evaluate("APP.go('floor')"); pg.wait_for_timeout(800)
    pg.locator("#v-floor button:has-text('Start drawing')").click(); pg.wait_for_timeout(800)
    w = pg.evaluate("Math.round(document.querySelector('#v-floor .gside .gh').getBoundingClientRect().width)")
    pg.click('#v-floor .gsteps [data-gstep="1"]'); pg.wait_for_timeout(400)
    check("floor", w > 200 and pg.evaluate("location.hash") == "#floor", f"drawing panel lays out normally on a new project (heading {w}px wide) and its step buttons stay on the floor plan")
    pg.context.close()

    # ---- migration
    print("\n== migration")
    pg = page(b)
    load(pg, "manual")
    new = pg.evaluate("JSON.stringify({p:planProgress().pct,docs:docCount(),html:Object.keys(ATT.gaps()).map(id=>id)})")
    html_new = pg.evaluate("Object.keys(ATT.gaps()).filter(id=>!['locmap','route1','route2','floor'].includes(id)).map(id=>{const x=ATT.title?id:id;return id+':'+(window.ATT.render?window.ATT.render(id).length:0)})")
    # the same facility the way it was stored before: vendor details on the vendor form, vehicles on the transport
    # form, host license # on the agreement, no migration marker
    pg.evaluate("""()=>{const d=APP.d;d.att.vendor={each:'Every vendor (one agreement each)',perv:Object.fromEntries(d.vend.map(v=>[v.role+': '+v.org,{vaddr:v.addr,qty:v.qty}]))};for(const v of d.vend){delete v.addr;delete v.qty}
      d.att.transport={list:d.tveh.map(r=>({...r,store:'Rear cargo area'}))};delete d.tveh;d.att.mutual1={hlic:d.host1Lic};d.att.mutual2={hlic:d.host2Lic};delete d.host1Lic;delete d.host2Lic;delete d._mig;delete d._reached;APP.save()}""")
    pg.reload(); pg.wait_for_timeout(800)
    old = pg.evaluate("JSON.stringify({p:planProgress().pct,docs:docCount()})")
    o = json.loads(old); n_ = json.loads(new)
    check("migrate", o["p"] == n_["p"] and o["docs"] == n_["docs"], f"older project opens with the same progress and documents ({old})", new)
    check("migrate", pg.evaluate("APP.d._mig===2&&APP.d.vend.every(v=>v.addr&&v.qty)&&APP.d.tveh.length===1&&!!APP.d.host1Lic"), "data moved to where each fact is now asked")
    pg.context.close()

    # ---- mobile
    print("\n== mobile 375 px")
    pg = page(b, 375, 780)
    pg.evaluate("Object.defineProperty(window.SDACCT,'admin',{get:()=>true})")
    load(pg, "manual")
    over = []
    for _ in guided_screens(pg):
        if pg.evaluate("document.documentElement.scrollWidth>innerWidth+2"): over.append(pg.evaluate("location.hash"))
    pg.evaluate("APP.go('dates')"); pg.wait_for_timeout(500)
    if pg.evaluate("document.documentElement.scrollWidth>innerWidth+2"): over.append("#dates")
    check("mobile", not over, "no sideways scrolling on any step at 375 px", json.dumps(over))
    check("mobile", not pg._errs, "no page errors on mobile", "; ".join(pg._errs[:2]))

    # ---- accessibility (axe isn't installed here; these are the checks it would fail on most)
    print("\n== accessibility")
    bad = []
    for _ in guided_screens(pg):
        bad += pg.evaluate("""[...document.querySelectorAll('.view:not([hidden]) input:not([type=hidden]),.view:not([hidden]) select,.view:not([hidden]) textarea')].filter(e=>e.offsetParent!==null&&!(e.labels&&e.labels.length)&&!e.getAttribute('aria-label')&&!e.getAttribute('aria-labelledby')&&!e.closest('label')).map(e=>location.hash+' '+(e.id||e.dataset.k||e.dataset.c||e.outerHTML.slice(0,60)))""")
        bad += pg.evaluate("""[...document.querySelectorAll('.view:not([hidden]) button,#side button,#gbar button')].filter(e=>e.offsetParent!==null&&!(e.textContent.trim()||e.getAttribute('aria-label')||e.title)).map(e=>location.hash+' button '+e.outerHTML.slice(0,60))""")
    check("a11y", not bad, "every visible input has a label and every button a name", json.dumps(bad[:8]))
    def lum(h):
        c = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    ratio = (lum("#ffffff") + 0.05) / (lum("#b45309") + 0.05)
    check("a11y", ratio >= 4.5, f"amber 'Needed before you send' text on white: {ratio:.2f}:1 (AA needs 4.5)")
    pg.context.close()
    b.close()

print("\nResults:", ", ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()), f"({time.time()-t0:.0f}s)")
sys.exit(1 if any(v[1] for v in RES.values()) else 0)
