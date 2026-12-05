"""Homepage redesign, free snapshot, pricing and the paywall (run with tests/e2e/devserver.mjs up, GATE=1):
     GATE=1 node tests/e2e/devserver.mjs &  python3 tests/e2e/redesign.py

Suites:
  home       the new homepage: snapshot address bar, pricing, founder, footer; none of the retired promises
  snapshot   address -> zones, nearest help, county reviewer, documents, send-back reasons, the price up front
  funnel     new visitor: snapshot -> Build this plan -> sign in -> license -> test checkout -> account -> builder
  paywall    the builder, AI, sync and reminders need a paid facility; one license = one plan; exports are stamped
  multi      the third facility makes every facility 20% off; founding spots count down; cancel keeps the year
  mobile     the homepage, snapshot and checkout fit a phone with no sideways scrolling
"""
import json, os, re, sys, time, urllib.request
from playwright.sync_api import sync_playwright

U = os.environ.get("E2E_URL", "http://localhost:8787")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
J = lambda p: json.loads(urllib.request.urlopen(U + p).read())
RES = {}
T = int(time.time())
ADDR = "100 Test Palm Way, Lake Worth, FL 33460"


def check(suite, ok, what, detail=""):
    RES.setdefault(suite, [0, 0])[0 if ok else 1] += 1
    print(("  PASS " if ok else "  FAIL ") + f"[{suite}] {what}" + (f"  [{str(detail)[:500]}]" if detail and not ok else ""))


def net(route):
    """public map services, answered with fixed data so the snapshot is the same every run"""
    u = route.request.url
    js = lambda o: route.fulfill(status=200, body=json.dumps(o), content_type="application/json")
    if u.startswith(U):
        return route.continue_()
    if "/api/ai" in u:
        return route.continue_()
    if "findAddressCandidates" in u and "category=" in u:
        if "Fire" in u:
            return js({"candidates": [{"attributes": {"PlaceName": "Test County Fire And Rescue Station 31", "Place_addr": ""}, "location": {"x": -80.112, "y": 26.611}}]})
        return js({"candidates": [{"attributes": {"PlaceName": "Lake Worth Police", "Place_addr": "120 N Test St, Lake Worth, Florida, 33460", "Phone": "(561) 555-0100"}, "location": {"x": -80.0605, "y": 26.6162}}]})
    if "findAddressCandidates" in u:
        if "Nowhere" in u:
            return js({"candidates": []})
        if "Ordinal" in u:
            return js({"candidates": [{"score": 100, "location": {"x": -80.0684, "y": 26.6168}, "attributes": {"Match_addr": "1100 SW 2ND AVE", "StAddr": "1100 SW 2ND AVE", "City": "Lake Worth", "Subregion": "Palm Beach County", "Region": "Florida", "Postal": "33460"}}]})
        for county, city, z in [("Okeechobee", "Okeechobee", "34972"), ("Broward", "Fort Lauderdale", "33301"), ("Lee", "Fort Myers", "33901"), ("Hillsborough", "Tampa", "33602")]:
            if county + "Test" in u:
                return js({"candidates": [{"score": 100, "location": {"x": -80.83, "y": 27.24}, "attributes": {"Match_addr": f"1 Test St, {city}, Florida, {z}", "StAddr": "1 Test St", "City": city, "Subregion": county + " County", "Region": "Florida", "Postal": z}}]})
        return js({"candidates": [{"score": 100, "location": {"x": -80.0684, "y": 26.6168}, "attributes": {"Match_addr": ADDR, "StAddr": "100 Test Palm Way", "City": "Lake Worth", "Subregion": "Palm Beach County", "Region": "Florida", "Postal": "33460"}}]})
    if "reverseGeocode" in u:
        return js({"address": {"Address": "4115 S TEST TRL", "City": "Lake Worth"}})
    if "suggest" in u:
        return js({"suggestions": [{"text": "100 Test Palm Way, Lake Worth, FL, 33460, USA", "magicKey": "mk1", "isCollection": False}]})
    if "Evacuation_Zones" in u:
        return js({"features": [{"attributes": {"FCODE": "Zone B"}}]})
    if "NFHL" in u:
        return js({"features": [{"attributes": {"FLD_ZONE": "AE", "ZONE_SUBTY": "", "SFHA_TF": "T"}}]})
    if "Rail_System" in u:
        return js({"features": [{"attributes": {"RRCO": "FEC"}, "geometry": {"paths": [[[-80.0784, 26.55], [-80.0784, 26.70]]]}}]})
    if "RCI_Layers" in u:
        return js({"features": []})
    if "Hospitals_hifld" in u:
        return js({"features": [{"attributes": {"NAME": "ST. JOSEPH'S TEST HOSPITAL", "ADDRESS": "2201 TEST ST", "CITY": "LAKE WORTH", "TYPE": "GENERAL ACUTE CARE", "STATUS": "OPEN"}, "geometry": {"x": -80.0739, "y": 26.6370}}]})
    if "tigerweb" in u:
        return js({"features": [{"attributes": {"NAME": "Lake Worth city", "FUNCSTAT": "A"}}]})
    if "osrm" in u:
        return js({"distances": [[0, 2600, 3900, 1500]], "durations": [[0, 420, 540, 300]]})
    if "openstreetmap.org" in u:
        return route.fulfill(status=200, body="<html></html>", content_type="text/html")
    return route.abort()


def ctx(b, w=1300, h=900, mobile=False):
    c = b.new_context(viewport={"width": w, "height": h}, is_mobile=mobile, has_touch=mobile)
    c.route("**/*", net)
    return c


def pg_of(c):
    p = c.new_page(); p._errs = []
    p.on("pageerror", lambda e: p._errs.append(str(e)))
    return p


def code_for(email):
    for m in reversed(J("/__mails")):
        to = m.get("to"); to = to[0] if isinstance(to, list) else to
        if to == email:
            x = re.search(r"code: (\d{6})", m.get("text", ""))
            if x: return x.group(1)
    return ""


def api(p, path, body=None):
    return p.evaluate("""async([path,body])=>{const r=await fetch(path,{method:body?'POST':'GET',headers:body?{'content-type':'application/json','x-surveyday':'1'}:{},body:body?JSON.stringify(body):undefined});let j={};try{j=await r.json()}catch(e){}return {status:r.status,j,url:r.url,redirected:r.redirected}}""", [path, body])


def signin_api(p, email):
    p.goto(U + "/account/"); api(p, "/api/auth/", {"action": "start", "email": email})
    r = api(p, "/api/auth/", {"action": "verify", "email": email, "code": code_for(email)})
    return r["status"] == 200


def buy(p, lic):
    r = api(p, "/api/billing/", {"action": "checkout", "license": lic})
    if r["status"] != 200: return r
    tok = r["j"]["url"].split("test=")[1]
    return api(p, "/api/billing/", {"action": "testpay", "token": tok})


# ---------------------------------------------------------------- home
def home(b):
    c = ctx(b); p = pg_of(c); p.goto(U + "/"); p.wait_for_timeout(900)
    txt = p.inner_text("body")
    gone = [s for s in ["Free during early access", "No account needed", "Stays in your browser", "Join the waitlist"] if s.lower() in txt.lower()]
    check("home", not gone, "none of the retired promises are on the page", gone)
    check("home", p.inner_text("label[for=addr]").strip() == "Get your free facility snapshot", "the hero's address bar is labeled 'Get your free facility snapshot'")
    check("home", not re.search(r"money.back|refund guarantee|guaranteed approval", txt, re.I), "no money-back or approval guarantee anywhere")
    check("home", "Approval is decided by your county's reviewers" in txt and "helps you meet the published requirements" in txt, "copy says approval is decided by county reviewers; Surveyday helps meet published requirements")
    check("home", "Independent company, not affiliated with AHCA or any county emergency management office." in txt, "footer carries the independence statement")
    check("home", p.locator("#pricing a[href='/privacy/']").count() >= 1 and p.locator("#foot a[href='/privacy/']").count() >= 1, "privacy statement linked from pricing and the footer")
    check("home", "$199" in txt and "$299" in txt and "20% off" in txt, "pricing shows founding $199, standard $299 and 20% off for 3+")
    p.wait_for_timeout(400)
    check("home", "Limited to the first 100 facilities" in p.inner_text("#pricing"), "until 20 founding spots are sold: 'Limited to the first 100 facilities', no countdown", p.inner_text("#pricing"))
    check("home", p.locator("#voices").is_hidden(), "the quotes section stays hidden until quotes are added")
    check("home", "Built from county-approved plans" in txt and "Palm Beach" not in p.inner_text("#proof h2") and p.locator("#proof .checks li").count() >= 8, "proof section lists what Surveyday checks")
    founder = p.inner_text("#about")
    check("home", "Palm Beach" not in founder and "Florida" in founder and not re.search(r"\b(ALF|Manor|Villa|Home|House|Cottage)\b\s+(of|at)\b|https?://", founder) and p.locator("#about a").count() == 0, "founder section names no facility and links nowhere")
    check("home", p.locator("img[src*='seal'],img[alt*='seal' i]").count() == 0 and p.evaluate("[...document.images].every(i=>i.getAttribute('src').startsWith('/assets/walk/'))"), "no photos or seals; the only images are screens of the builder")
    check("home", "andrewjgallo96" not in p.inner_text("body") and "mailto:" not in p.content(), "no personal email address on the page")
    check("home", p.locator("#foot form#contact textarea").count() == 1, "the footer has a contact form")
    # address -> snapshot
    p.fill("#addr", "100 Test Palm"); p.wait_for_selector("#acl li[data-i]", timeout=5000); p.click("#acl li[data-i]")
    p.wait_for_url("**/snapshot/**", timeout=5000)
    check("home", "/snapshot/?addr=" in p.url and "mk=mk1" in p.url, "picking an address opens the free snapshot", p.url)
    check("home", not p._errs, "no script errors", p._errs)
    c.close()


# ---------------------------------------------------------------- snapshot
def snapshot(b):
    c = ctx(b); p = pg_of(c); p.goto(U + "/snapshot/?addr=" + urllib.request.quote(ADDR) + "&mk=mk1")
    p.wait_for_function("()=>document.getElementById('status').hidden", timeout=15000)
    t = lambda s: p.inner_text(s)
    check("snapshot", "Zone B" in t("#t-zone") and "AE" in t("#t-flood") and "high risk" in t("#t-flood"), "evacuation and flood zones", t("#t-zone") + " | " + t("#t-flood"))
    check("snapshot", "St. Lucie" in t("#t-nuke") and "miles away" in t("#t-nuke"), "nearest nuclear plant and its zone", t("#t-nuke"))
    check("snapshot", re.search(r"Florida East Coast Railway rail line 0\.\d mi", t("#t-trans")) and "Within 1 mile" in t("#t-trans"), "nearest railroad with its distance (Form 2.2.5)", t("#t-trans"))
    h = t("#help")
    check("snapshot", "St. Joseph's Test Hospital" in h and "Fire and Rescue Station 31" in h and "Lake Worth Police Department" in h and "min drive" in h, "nearest hospital, fire station and police with drive times", h[:300])
    co = t("#county")
    check("snapshot", "Palm Beach County Office of Emergency Management" in co and "CEMP Portal" in co and "$93.75" in co, "who reviews the plan, how to submit and the county fee", co[:300])
    check("snapshot", "Fire plan approved" in co, "county-specific requirements", co[:400])
    d = t("#docs")
    check("snapshot", all(x in d for x in ["AHCA license", "Fire safety plan", "EECP", "Two receiving-facility agreements", "AlertPBC", "Staff vehicle agreements"]), "documents this plan will need, with the county's", d[:400])
    bk = t("#back")
    check("snapshot", "60 days" in bk and "Source: PBC OEM Online CEMP Portal New User Guide" in bk, "common send-back reasons, each with its source", bk[:300])
    p.wait_for_function("()=>document.querySelector('#buyGo')", timeout=8000)
    buy_t = t("#buy")
    check("snapshot", "Build this plan" in buy_t and "$199" in buy_t and "Limited to the first 100 facilities" in buy_t and "20% off" in buy_t, "the price is up front: founding price, spots left, multi-facility discount", buy_t[:400])
    check("snapshot", "Seagrape Test Manor" in buy_t and "90001" in p.get_attribute("#buyGo", "href"), "the licensed facility at the address is recognized and carried to checkout", p.get_attribute("#buyGo", "href"))
    check("snapshot", not re.search(r"money.back|guarantee", p.inner_text("body"), re.I), "no guarantee language")
    # email me this snapshot (PDF): opt-in starts unchecked; the lead is kept with the choice made
    n0 = len(J("/__mails")); p.click("#keepOpen")
    check("snapshot", not p.is_checked("#keepOpt"), "the follow-up opt-in starts unchecked")
    em = f"lead-{T}@example.com"; p.fill("#keepEmail", em); p.click("#keepForm button[type=submit]")
    p.wait_for_function("()=>/Sent to/.test(document.querySelector('#keepForm .kmsg').textContent)", timeout=8000)
    m = [x for x in J("/__mails")[n0:] if em in json.dumps(x.get("to"))]
    import base64
    att = (m[0].get("attachments") or [{}])[0] if m else {}
    pdf = base64.b64decode(att.get("content", "")) if att else b""
    check("snapshot", bool(m) and att.get("filename", "").endswith(".pdf") and pdf.startswith(b"%PDF") and pdf.rstrip().endswith(b"%%EOF"), "the snapshot arrives as a PDF attachment", att.get("filename"))
    check("snapshot", b"Zone B" in pdf and b"Palm Beach County Office of Emergency Management" in pdf and b"Fire and Rescue Station 31" in pdf, "the PDF holds what the page shows")
    db = J("/__db"); leads = [J("/__get?k=lead:" + i) for i in db["sets"].get("leads", [])]
    ld = next((x for x in leads if x and x.get("email") == em), None)
    check("snapshot", ld and ld["addr"].startswith("100 Test Palm Way") and ld["county"] == "Palm Beach" and ld["optIn"] is False and ld["at"] and "unchecked" in ld["consent"], "the lead is stored: address, county, email, consent and date", ld)
    # a bad address explains itself
    p.goto(U + "/snapshot/?addr=1%20Nowhere%20Rd"); p.wait_for_timeout(1200)
    check("snapshot", "couldn't find that address" in p.inner_text("main"), "an address that can't be found says what to do")
    check("snapshot", not p._errs, "no script errors", p._errs)
    c.close()


# ---------------------------------------------------------------- funnel
def funnel(b):
    em = f"e2e-pay-funnel-{T}@example.com"
    c = ctx(b); p = pg_of(c)
    p.goto(U + "/snapshot/?addr=" + urllib.request.quote(ADDR) + "&mk=mk1")
    p.wait_for_function("()=>/license=90001/.test((document.querySelector('#buyGo')||{}).href||'')", timeout=15000); p.click("#buyGo"); p.wait_for_url("**/checkout/**")
    check("funnel", "license=90001" in p.url and "addr=" in p.url, "Build this plan opens checkout with the address and license", p.url)
    p.wait_for_selector("#siEmail"); p.fill("#siEmail", em); p.click(".si button[type=submit]")
    p.wait_for_selector("#siCode", state="visible"); p.wait_for_timeout(300); p.fill("#siCode", code_for(em)); p.click(".si2 button[type=submit]")
    p.wait_for_selector("#useFac", timeout=10000)
    check("funnel", "Seagrape Test Manor" in p.inner_text("#s2") and "Active license 90001" in p.inner_text("#s2"), "the license is matched against the state list", p.inner_text("#s2")[:200])
    p.click("#useFac"); p.wait_for_selector("#go")
    check("funnel", p.is_disabled("#go"), "checkout waits for the terms box")
    s = p.inner_text("#sum")
    check("funnel", "Founding member" in s and "$199" in s, "order summary: founding plan at $199", s)
    p.check("#ok"); p.click("#go"); p.wait_for_url("**/checkout/?test=**", timeout=8000); p.wait_for_selector("#pay", timeout=8000)
    check("funnel", "No card is collected and nothing is charged" in p.inner_text("main"), "test mode: no card, no charge")
    p.click("#pay"); p.wait_for_url("**/account/**", timeout=8000); p.wait_for_selector(".fc")
    a = p.inner_text("main")
    check("funnel", "Seagrape Test Manor is ready" in a and "Active" in a and "$199/yr" in a and "Renews" in a, "account shows the active plan, price and renewal date", a[:400])
    m = J("/__mails")[-1]
    check("funnel", "is active" in m.get("subject", "") and "cancel any time" in m.get("text", ""), "a confirmation email with renewal and cancel terms", m.get("subject"))
    # open the builder for the facility
    p.click("text=Open the builder"); p.wait_for_url("**/cemp/**", timeout=10000)
    p.wait_for_function("()=>window.APP&&APP.d&&APP.d._fac", timeout=20000)
    st = p.evaluate("({lic:APP.d.lic,fac:APP.d._fac,addr:APP.d.addr,stamp:APP.stamp(),ro:(document.querySelector('#f-lic')||{}).readOnly})")
    check("funnel", st["lic"] == "90001" and st["fac"]["name"] == "Seagrape Test Manor", "the builder opens on the paid facility's own project", json.dumps(st)[:300])
    check("funnel", st["stamp"] == "Prepared for Seagrape Test Manor · 100 Test Palm Way, Lake Worth, FL 33460 · AHCA license 90001", "exports carry name, address and license", st["stamp"])
    html = p.evaluate("APP.planHTML()")
    check("funnel", "Prepared for Seagrape Test Manor" in html and "AHCA license 90001" in html, "the written plan is stamped")
    meta = J("/__get?k=fac:90001")
    check("funnel", bool(meta and meta.get("projId")), "the facility is linked to one project", meta)
    # the license can't be changed in the builder
    p.evaluate("()=>{APP.d.lic='99999';APP.save()}")
    check("funnel", p.evaluate("APP.d.lic") == "90001", "the plan's license stays the paid one")
    c.close()


# ---------------------------------------------------------------- paywall
def paywall(b):
    c = ctx(b); p = pg_of(c)
    r = p.goto(U + "/cemp/"); p.wait_for_timeout(300)
    check("paywall", "/account/" in p.url and "next=" in p.url, "a visitor who isn't signed in is sent to sign in, not shown the builder", p.url)
    raw = urllib.request.urlopen(urllib.request.Request(U + "/cemp/index.html")).read().decode()
    check("paywall", "window.APP=" not in raw and "CO_BASE" not in raw, "the builder file isn't served to anyone without a plan")
    em = f"e2e-pay-none-{T}@example.com"; signin_api(p, em)
    p.goto(U + "/cemp/"); p.wait_for_timeout(500)
    check("paywall", "need=plan" in p.url and "The CEMP Builder opens with a facility plan" in p.inner_text("main"), "signed in without a plan: told to add a facility", p.url)
    r = api(p, "/api/ai/", {"task": "ask", "prompt": "x"})
    check("paywall", r["status"] == 402, "AI needs a plan", r)
    r = api(p, "/api/projects/", {"action": "create", "name": "x"})
    check("paywall", r["status"] == 402 and "one licensed facility" in r["j"].get("error", ""), "saving a project needs a plan", r)
    r = api(p, "/api/remind/", {"action": "get"})
    check("paywall", r["status"] == 402, "reminders need a plan", r)
    r = api(p, "/api/billing/", {"action": "verify", "license": "90005"})
    check("paywall", r["status"] == 400 and "Closed" in r["j"].get("error", ""), "an inactive license can't be used", r["j"])
    r = api(p, "/api/billing/", {"action": "verify", "license": "77777"})
    check("paywall", r["status"] == 400 and "couldn't find" in r["j"].get("error", ""), "an unknown license is refused", r["j"])
    r = api(p, "/api/billing/", {"action": "testpay", "token": "nope"})
    check("paywall", r["status"] == 404, "a made-up checkout can't activate a plan", r["j"])
    # pay for 90002; one project per license
    r = buy(p, "AL90002")
    check("paywall", r["status"] == 200 and r["j"]["facility"]["license"] == "90002", "AL-prefixed license numbers work", r)
    r1 = api(p, "/api/projects/", {"action": "create", "license": "90002"}); r2 = api(p, "/api/projects/", {"action": "create", "license": "90002"})
    check("paywall", r1["status"] == 200 and r2["j"].get("existing") and r2["j"]["meta"]["id"] == r1["j"]["meta"]["id"], "one license = one project (a second create returns the same one)", [r1["j"], r2["j"]])
    r = api(p, "/api/projects/", {"action": "create", "license": "90003"})
    check("paywall", r["status"] == 402, "a second license needs its own plan", r["j"])
    r = api(p, "/api/billing/", {"action": "verify", "license": "90002"})
    check("paywall", r["status"] == 409 and "already have an active plan" in r["j"].get("error", ""), "buying the same license twice is stopped", r["j"])
    em2 = f"e2e-pay-other-{T}@example.com"; c2 = ctx(b); p2 = pg_of(c2); signin_api(p2, em2)
    r = api(p2, "/api/billing/", {"action": "verify", "license": "90002"})
    check("paywall", r["status"] == 409 and "another account" in r["j"].get("error", ""), "another account can't buy a license that's already covered", r["j"])
    c2.close()
    r = api(p, "/api/ai/", {"task": "ask", "prompt": "x"})
    check("paywall", r["status"] != 402, "with a plan, AI is allowed through", r["status"])
    p.goto(U + "/cemp/?fac=90002"); p.wait_for_function("()=>window.APP&&APP.d&&APP.d._fac", timeout=20000)
    check("paywall", p.evaluate("APP.d._fac.license") == "90002" and p.evaluate("(document.querySelector('#f-lic')||{readOnly:true}).readOnly"), "the paid builder works for the facility")
    c.close()


# ---------------------------------------------------------------- multi
def multi(b):
    em = f"e2e-pay-multi-{T}@example.com"; c = ctx(b); p = pg_of(c); signin_api(p, em)
    q0 = api(p, "/api/billing/?view=quote")["j"]
    buy(p, "90003"); q1 = api(p, "/api/billing/?view=quote")["j"]
    check("multi", q1["foundingLeft"] == q0["foundingLeft"] - 1, "the founding counter goes down with each paid facility", [q0["foundingLeft"], q1["foundingLeft"]])
    check("multi", q1["next"]["price"] == 19900 and not q1["next"]["multi"], "the second facility is full price")
    buy(p, "90004"); q2 = api(p, "/api/billing/?view=quote")["j"]
    check("multi", q2["next"]["multi"] and q2["next"]["price"] == 15920, "the third facility is quoted 20% off ($159.20)", q2["next"])
    me = api(p, "/api/billing/?view=me")["j"]
    check("multi", all(f["price"] == 19900 and not f["multi"] for f in me["facilities"]), "two facilities: no discount yet", [f["price"] for f in me["facilities"]])
    buy(p, "90006"); me = api(p, "/api/billing/?view=me")["j"]
    check("multi", len(me["facilities"]) == 3 and all(f["price"] == 15920 and f["multi"] for f in me["facilities"]), "the third facility makes every facility 20% off", [(f["license"], f["price"]) for f in me["facilities"]])
    # cancel keeps the paid year, and the account stays entitled
    lic = me["facilities"][0]["license"]
    r = api(p, "/api/billing/", {"action": "cancel", "license": lic})
    check("multi", r["status"] == 200 and r["j"]["facility"]["status"] == "canceling" and "stays active" in r["j"]["note"], "turning off renewal keeps the plan through the paid year", r["j"])
    me = api(p, "/api/billing/?view=me")["j"]
    check("multi", me["entitled"] and any(f["status"] == "canceling" and f["active"] for f in me["facilities"]), "a canceling plan still opens the builder")
    r = api(p, "/api/billing/", {"action": "resume", "license": lic})
    check("multi", r["status"] == 200 and r["j"]["facility"]["status"] == "active", "renewal can be turned back on")
    # the reminder before renewal: once, 14 days ahead
    f = J(f"/__get?k=fac:{lic}"); due = f["renews"]
    import datetime
    day = (datetime.date.fromisoformat(due) - datetime.timedelta(days=10)).isoformat()
    n0 = len(J("/__mails")); s1 = J(f"/__renew?today={day}"); s2 = J(f"/__renew?today={day}")
    mails = J("/__mails")[n0:]
    check("multi", lic in s1 and lic not in s2 and any("renews on" in m.get("subject", "") for m in mails), "a renewal reminder is emailed once before the plan renews", [s1, s2])
    c.close()


# ---------------------------------------------------------------- mobile
def mobile(b):
    c = ctx(b, 390, 844, True); p = pg_of(c)
    for path in ["/", "/pricing/", "/snapshot/?addr=" + urllib.request.quote(ADDR), "/checkout/", "/account/"]:
        p.goto(U + path); p.wait_for_timeout(1500)
        w = p.evaluate("document.documentElement.scrollWidth")
        check("mobile", w <= 391, f"{path.split('?')[0]} fits a 390px phone (no sideways scroll)", w)
    p.goto(U + "/"); p.click(".menu"); p.wait_for_timeout(200)
    check("mobile", p.locator("#drawer").is_visible() and p.locator("#drawer a").count() >= 5, "the menu opens on a phone")
    c.close()


def layouts(b):
    c = ctx(b); p = pg_of(c)
    p.goto(U + "/"); p.wait_for_timeout(1200)
    check("layouts", p.locator(".hero figure input").count() == 0 and "Example" in p.inner_text(".hero .wbar") and p.get_attribute(".wwin", "aria-hidden") == "true", "the walkthrough is a labeled example with no real input in it")
    seen = set()
    for _ in range(14):
        seen.add(p.evaluate("[...document.querySelectorAll('.scene')].findIndex(s=>s.classList.contains('on'))")); p.wait_for_timeout(1000)
    check("layouts", seen >= {0, 1, 2} and p.locator(".wplay").count() == 0, "the walkthrough loops address -> snapshot -> documents on its own, no pause button", sorted(seen))
    check("layouts", "$199" not in p.inner_text(".util"), "the top strip carries no price")
    check("layouts", p.locator(".hero input").count() == 1, "the only input in the hero is the real address bar")
    order = p.evaluate("[...document.querySelectorAll('main > section')].map(s=>s.id)")
    check("layouts", order == ["start", "stats", "snapshot", "how", "compare", "proof", "about", "pricing"], "homepage order: hero, stats, snapshot, steps, old way vs Surveyday, proof, founder quote, price", order)
    check("layouts", p.inner_text("[data-price-tag]").strip() == "$199/year per facility" and "Add your facility" in p.inner_text("#how li:nth-child(2)"), "step 2 is tagged with the price")
    check("layouts", p.inner_text("#about .portrait").strip() == "SD" and p.locator("#about img, #about svg").count() == 0, "founder block shows the SD monogram, no image")
    p.goto(U + "/options/"); check("layouts", "nf" in p.inner_text("body") or p.locator(".optcard").count() == 0, "the layout review pages are gone")
    p.goto(U + "/"); p.wait_for_timeout(800)
    check("layouts", "Limited to the first 100 facilities" in p.inner_text("#pricing"), "price strip: limited to the first 100")
    n0 = len(J("/__mails")); p.fill("#fcName", "Pat Tester"); p.fill("#fcEmail", "pat@example.com"); p.fill("#fcMsg", "Do you cover Broward?"); p.click("#contact button[type=submit]")
    p.wait_for_function("()=>/Sent/.test(document.querySelector('.fcm').textContent)", timeout=6000)
    mm = J("/__mails")[n0:]
    check("layouts", mm and "Pat Tester" in mm[-1].get("subject", "") and mm[-1].get("reply_to") == "pat@example.com", "the footer contact form reaches the owner, with a reply-to", mm[-1:] )
    for path in ["/", "/pricing/", "/about/", "/how-it-works/"]:
        p.goto(U + path); p.wait_for_timeout(700)
        t = p.inner_text("body")
        check("layouts", "Independent company, not affiliated with AHCA" in t and not p._errs, f"{path} loads with the footer and no script errors", p._errs)
    p.click(".ddb"); p.wait_for_timeout(200)
    check("layouts", p.locator("#ddp").is_visible() and "Emergency plan (CEMP)" in p.inner_text("#ddp .feat") and p.locator("#ddp .ddr a").count() == 4 and "Coming soon" in p.inner_text("#ddp"), "the Solutions menu shows the CEMP as available and the four coming tools")
    p.keyboard.press("Escape"); p.wait_for_timeout(100)
    check("layouts", p.locator("#ddp").is_hidden(), "Escape closes the dropdown")
    c.close()


def counter(b):
    fake = [f"88{i:03d}" for i in range(25)]
    for l in fake: urllib.request.urlopen(U + "/__sadd?k=founding:lics&v=" + l)
    c = ctx(b); p = pg_of(c); p.goto(U + "/pricing/"); p.wait_for_function("()=>!document.getElementById('meter').hidden", timeout=5000)
    q = J("/api/billing/?view=quote")
    t = p.inner_text("#meter")
    check("counter", f"{q['foundingLeft']} of 100 founding spots left" in t and p.locator("#meter .bar").is_visible(), "after 20 founding spots are sold, the live count and bar show", t)
    for l in fake: urllib.request.urlopen(U + "/__srem?k=founding:lics&v=" + l)
    c.close()


def structure(b):
    c = ctx(b); p = pg_of(c)
    p.goto(U + "/"); p.wait_for_timeout(800)
    check("structure", p.locator("#start #addr").count() == 1 and p.locator("main > section").count() == 8 and not p._errs, "the CEMP landing page is the homepage")
    rd = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "vercel.json"))).get("redirects", [])
    check("structure", {"source": "/emergency-plan/", "destination": "/", "statusCode": 301} in rd and not os.path.exists(os.path.join(os.path.dirname(__file__), "..", "..", "emergency-plan")), "/emergency-plan/ redirects to the homepage (301), so there's no duplicate page", rd)
    p.goto(U + "/"); p.wait_for_timeout(500)
    check("structure", p.get_attribute("link[rel=canonical]", "href") == "https://www.mysurveyday.com/", "the homepage is its own canonical (www, trailing slash)")
    p.click(".ddb"); hrefs = p.eval_on_selector_all("#ddp a", "a=>a.map(x=>x.getAttribute('href'))")
    check("structure", hrefs == ["/", "/eecp/", "/fire-plan/", "/generator-checklists/", "/licensing/"], "the Solutions menu has a page for every tool", hrefs)
    for h in hrefs[1:]:
        p.goto(U + h); p.wait_for_timeout(300)
        check("structure", "coming to surveyday" in p.inner_text("main").lower() and p.locator("form.notify").count() == 1 and p.locator("meta[name=robots][content=noindex]").count() == 0 and p.locator("#steps li").count() >= 4 and not p._errs, f"{h} is a full guide that ends with the waitlist form, and is indexable")
    p.goto(U + "/licensing/"); em = f"notify-{T}@example.com"; p.fill("form.notify input", em); p.click("form.notify button")
    p.wait_for_function("()=>/Thanks/.test(document.querySelector('.nmsg').textContent)", timeout=5000)
    ld = J("/__get?k=lead:n-licensing-" + re.sub(r"[^a-z0-9]", "", em))
    check("structure", ld and ld["tool"] == "licensing" and ld["kind"] == "notify", "a notify request is kept as a lead for that tool", ld)
    p.goto(U + "/pricing/"); p.click("[data-start]"); p.wait_for_url("**/#start", timeout=5000)
    check("structure", p.url.endswith("/#start"), "Free snapshot from another page goes to the homepage's address bar", p.url)
    c.close()


def snap(p, addr):
    p.goto(U + "/snapshot/?addr=" + urllib.request.quote(addr)); p.wait_for_function("()=>document.getElementById('status').hidden", timeout=15000); p.wait_for_timeout(300)
    return {k: p.inner_text(sel) for k, sel in [("county", "#county"), ("docs", "#docs"), ("back", "#back"), ("main", "main")]}


def fixpass(b):
    """REDESIGN FIX PASS 1: accuracy, citations, trust, phone"""
    c = ctx(b); p = pg_of(c)
    # B4 Okeechobee: in person (tabbed binder) or one emailed document; no review fee
    o = snap(p, "1 OkeechobeeTest St, Okeechobee, FL 34972")
    check("fixpass", "In person (tabbed binder) or one emailed document" in o["county"] and "None (no plan review fee)" in o["county"], "Okeechobee: tabbed binder or one emailed document; no review fee", o["county"][:400])
    # B5 / B6 / B9 outside Palm Beach: transport wording, receiving-facility wording, real citations
    check("fixpass", "facility-owned vehicles need none" in o["docs"] and "tropical-storm-force winds" in o["docs"] and "seating for every resident" not in o["main"], "transportation: contracted or staff-owned vehicles; seats or trips before tropical-storm-force winds (Form 3.5.3.1, 3.5.4.1)")
    check("fixpass", "Receiving-facility agreement(s)" in o["docs"] and "Two receiving-facility agreements" not in o["docs"] and "same license type" not in o["main"], "outside Palm Beach: 'Receiving-facility agreement(s)', no Palm Beach-only rule")
    lines = p.eval_on_selector_all("#docs li, #back li", "ls=>ls.map(l=>l.innerText)")
    bad = [l[:60] for l in lines if not re.search(r"Source: |Site recommendation", l)]
    check("fixpass", not bad and "Common across Florida counties" not in o["main"] and "Form 3180-5006, 3.3.2" in o["back"], "every document and send-back line cites a source or says 'Site recommendation' (food and water: Form 3.3.2)", bad)
    # B10 Broward: the workshop step; the EECP listed once
    br = snap(p, "1 BrowardTest St, Fort Lauderdale, FL 33301")
    check("fixpass", "CEMP Portal Workshop" in br["county"] and len(re.findall(r"Environmental Control Plan|EECP", br["docs"])) <= 2 and br["docs"].count("Emergency Environmental Control Plan") == 1, "Broward: the required CEMP Portal Workshop; the EECP listed once", br["docs"][:500])
    for nm in ["Lee", "Hillsborough"]:
        x = snap(p, f"1 {nm}Test St, Tampa, FL 33602")
        check("fixpass", f"{nm} County" in x["county"] and "same license type" not in x["main"] and "within the past year" not in x["main"], f"{nm}: county details, no Palm Beach-only rules")
    # B8 / B11 / C12 / C13 across pages
    pages = {}
    for path in ["/", "/pricing/", "/how-it-works/", "/about/", "/eecp/", "/terms/", "/privacy/", "/snapshot/?addr=" + urllib.request.quote(ADDR)]:
        p.goto(U + path); p.wait_for_timeout(1200 if "snapshot" in path else 500); pages[path] = p.inner_text("body")
    hits = [(k, w) for k, t in pages.items() for w in ["approved within the past year", "Four maps", "four maps", "seating for every resident", "andrewjgallo96", "gmail.com"] if w in t]
    check("fixpass", not hits, "no page says 'approved within the past year', 'Four maps', 'seating for every resident' or shows a personal Gmail", hits)
    check("fixpass", "20 net square feet" in pages["/eecp/"] and "80% of licensed beds" in pages["/eecp/"] and "59A-36.025(1)(a)" in pages["/eecp/"], "EECP page: at least 20 net sq ft per resident, 80% of licensed beds (Rule 59A-36.025(1)(a))")
    nr = [k for k in ["/", "/pricing/", "/snapshot/?addr=" + urllib.request.quote(ADDR)] if "Billed yearly. Cancel anytime before your renewal date." not in pages[k] or "Payments are non-refundable; cancelling" in pages[k]]
    check("fixpass", not nr, "the price fine print reads 'Billed yearly. Cancel anytime before your renewal date.' (home, pricing, snapshot)", nr)
    check("fixpass", "privacy policy" not in " ".join(pages.values()).lower(), "one name everywhere: privacy statement")
    check("fixpass", "Before you start" in pages["/how-it-works/"] and "After you submit" in pages["/how-it-works/"] and "Rule 59A-36.025(3)(b)" in pages["/how-it-works/"], "How it works has its own content (before you start, the five steps, after you submit, with citations)")
    check("fixpass", "Why Surveyday exists" in pages["/about/"] and p.locator(".mono").count() == 0 if p.goto(U + "/about/") else True, "About: a short story, no 'SD' placeholder")
    # C14 snapshot email from a general address; C15 notify confirmation
    p.goto(U + "/snapshot/?addr=" + urllib.request.quote(ADDR)); p.wait_for_function("()=>document.getElementById('status').hidden", timeout=15000)
    n0 = len(J("/__mails")); p.click("#keepOpen"); p.fill("#keepEmail", f"from-{T}@example.com"); p.click("#keepForm button[type=submit]")
    p.wait_for_function("()=>/Sent to/.test(document.querySelector('#keepForm .kmsg').textContent)", timeout=8000)
    m = J("/__mails")[n0:]
    check("fixpass", m and "hello@" in m[-1].get("from", "") and "reminders@" not in m[-1].get("from", ""), "the snapshot email comes from hello@, not the reminders address", m[-1].get("from") if m else None)
    p.goto(U + "/eecp/"); em = f"conf-{T}@example.com"; n0 = len(J("/__mails"))
    for _ in range(2):
        p.fill("form.notify input", em); p.click("form.notify button"); p.wait_for_function("()=>/Thanks/.test(document.querySelector('.nmsg').textContent)", timeout=5000); p.wait_for_timeout(300)
    conf = [x for x in J("/__mails")[n0:] if em in json.dumps(x.get("to"))]
    check("fixpass", len(conf) == 1 and "on the list" in conf[0].get("subject", ""), "a coming-soon signup gets one short confirmation email (not one per click)", [x.get("subject") for x in conf])
    # A2 test copy: test-mode banner and the build in the footer
    p.goto(U + "/checkout/"); p.wait_for_timeout(1200)
    check("fixpass", "Test mode: no charge." in p.inner_text("main") and "build " in p.inner_text("#foot"), "checkout shows 'Test mode: no charge' and the footer shows the build", p.inner_text("#foot")[-200:])
    # D19: matched city, casing, fire station address
    p.goto(U + "/snapshot/?addr=" + urllib.request.quote("100 Test Palm Way, Typo Town, FL 33460")); p.wait_for_function("()=>document.getElementById('status').hidden", timeout=15000)
    check("fixpass", "Matched: Lake Worth, FL 33460" in p.inner_text(".shead"), "when the matched city differs from what was typed, the snapshot says so")
    check("fixpass", "no interstate within 5 mi" in p.inner_text("#t-trans") and "not checked" not in p.inner_text("#t-trans"), "no interstate nearby reads as 'none within 5 mi', not 'not checked'", p.inner_text("#t-trans"))
    p.goto(U + "/snapshot/?addr=" + urllib.request.quote("1 Ordinal Test, Lake Worth, FL 33460")); p.wait_for_timeout(1500)
    check("fixpass", p.inner_text("#title") == "1100 SW 2nd Ave", "ordinal street names keep lower case (2nd, not 2Nd)", p.inner_text("#title"))
    h = p.inner_text("#help")
    check("fixpass", "St. Joseph's Test Hospital" in h and "4115 S Test Trl" in h, "place names cased properly and fire stations show a street address", h[:300])
    p.goto(U + "/account/"); p.wait_for_timeout(600)
    check("fixpass", p.title().startswith("Sign in") and p.locator("main").count() == 1, "the sign-in page is titled 'Sign in' and has a main landmark", p.title())
    c.close()
    # D17 / D18 phones
    c = ctx(b, 390, 844, True); p = pg_of(c); p.goto(U + "/"); p.wait_for_timeout(800)
    r = p.evaluate("""()=>{const W=e=>e.scrollWidth<=e.clientWidth+1;const fs=[...document.querySelectorAll('.walk *')].filter(e=>!e.closest('.pdfi')&&e.getClientRects().length&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())).map(e=>parseFloat(getComputedStyle(e).fontSize));
      const links=[...document.querySelectorAll('#foot a')].filter(a=>a.offsetParent).map(a=>Math.round(a.getBoundingClientRect().height));
      return {steps:W(document.querySelector('.steps3')),bar:W(document.querySelector('.bsteps')),minFont:Math.min(...fs),minLink:Math.min(...links)}}""")
    check("fixpass", r["steps"] and r["bar"] and r["minFont"] >= 12, "phones: walkthrough step buttons and the builder step bar fit, and its text is 12px or more", r)
    check("fixpass", r["minLink"] >= 44, "phones: every footer link is at least 44px tall", r)
    c.close()


SUITES = {"fixpass": fixpass, "structure": structure, "layouts": layouts, "home": home, "snapshot": snapshot, "funnel": funnel, "paywall": paywall, "multi": multi, "mobile": mobile, "counter": counter}
if __name__ == "__main__":
    want = sys.argv[1:] or list(SUITES)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=CHROME) if os.path.exists(CHROME) else pw.chromium.launch()
        for s in want:
            print(f"== {s}")
            try:
                SUITES[s](b)
            except Exception as e:
                check(s, False, "suite crashed", repr(e)[:400])
        b.close()
    print("\nResults: " + " ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()))
    sys.exit(1 if sum(v[1] for v in RES.values()) else 0)
