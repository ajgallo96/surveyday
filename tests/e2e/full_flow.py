"""End-to-end check of the whole builder, in both test-facility modes.

    node tests/e2e/devserver.mjs &          # local site + real API handlers, in-memory KV, fake email
    python3 tests/e2e/full_flow.py          # both modes; or: python3 tests/e2e/full_flow.py manual

For each mode ("uploads" and "manual"):
  create a project (sign in as an admin test account, save this browser's work to it)
  -> Load test facility from the account panel
  -> floor plan check passes -> every document is ready -> every date is confirmed
  -> reminders turned on and synced to the server, including dates typed by hand with no document attached
  -> "Email me a test" returns 200 and exactly one email is sent.
Needs: pip install playwright (and a Chrome/Chromium). Set CHROME=/path/to/chrome if it isn't found.
Runs in about a minute per mode.
"""
import json, os, sys, time, urllib.request
from playwright.sync_api import sync_playwright

U = os.environ.get("E2E_URL", "http://localhost:8787")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
J = lambda p: json.loads(urllib.request.urlopen(U + p).read())
FAILS = []


def check(ok, what, detail=""):
    print(("  PASS " if ok else "  FAIL ") + what + (f"  [{detail}]" if detail and not ok else ""))
    if not ok:
        FAILS.append(what)


def run(mode, browser):
    email = f"e2e-{mode}@example.com"
    t0 = time.time()
    print(f"\n== {mode} ==")
    ctx = browser.new_context(viewport={"width": 1300, "height": 900})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    # outside services (maps, geocoding, CDNs) are not part of this test
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(U) else r.abort())
    pg.goto(U + "/cemp/")
    pg.evaluate("(async()=>{try{const m=await import('/pdfjs/pdf.mjs');m.GlobalWorkerOptions.workerSrc='/pdfjs/pdf.worker.mjs';window.pdfjsLib=m}catch(e){}})()")
    pg.wait_for_timeout(500)
    pg.evaluate("localStorage.setItem('sd-saveinfo','1')")

    # create the project: sign in and keep this browser's (empty) work as the account's project
    if not pg.is_visible("#acEmail"):
        if pg.is_visible("#acctOv"):
            b = pg.query_selector('[data-ac="signin"],[data-ac="start-in"]')
            if b: b.click()
        else:
            pg.click("#acctBtn")
        pg.wait_for_selector("#acEmail", timeout=10000)
    pg.fill("#acEmail", email)
    if pg.query_selector("#acOpt"):
        pg.check("#acOpt")
    pg.click('[data-ac="start"]')
    pg.wait_for_selector("#acCode")
    code = [w for w in J("/__mail")["subject"].split() if w.isdigit()][0]
    pg.fill("#acCode", code)
    pg.click('[data-ac="code"]')
    pg.wait_for_timeout(2000)
    if pg.query_selector('[data-ac="savehere"]'):
        pg.click('[data-ac="savehere"]')
        pg.wait_for_timeout(1500)
    if not pg.query_selector(f'[data-ac="test-{mode}"]'):
        pg.click("#acctBtn")
        pg.wait_for_timeout(500)
    check(bool(pg.query_selector(f'[data-ac="test-{mode}"]')), "admin sees Load test facility")

    # load the test facility
    pg.click(f'[data-ac="test-{mode}"]')
    pg.wait_for_function("()=>/Loaded|Couldn't/.test((document.getElementById('acTestS')||{}).textContent||'')", timeout=60000)
    check("Loaded" in pg.inner_text("#acTestS"), "test facility loaded", pg.inner_text("#acTestS"))
    pg.keyboard.press("Escape")
    pg.evaluate("document.querySelector('#acctOv')&&document.querySelector('#acctOv').remove()")

    # floor plan
    fl = pg.evaluate("JSON.stringify(SDFLOOR.status())")
    f = json.loads(fl)
    check(f["ready"] and not f["issues"] and not f["stuck"], "floor plan check passes", fl)

    # review checks and documents
    open_ = [c["t"] for c in pg.evaluate("APP.checks()") if not c["ok"] and not c["na"] and c["lvl"] != "tip"]
    check(not open_, "no reviewer check would send the plan back or needs fixing", "; ".join(open_)[:300])
    st = pg.evaluate("ATT.stats()")
    check(st["ready"] == st["total"], f"documents ready ({st['ready']}/{st['total']})")

    # EECP / fire plan details: read from the sample PDFs, or typed
    v = pg.evaluate("({g:APP.d.genMake,f:APP.d.fuel,e:APP.d.eecp,fd:APP.d.fireDate,a:APP.d.fireAHJ,src:Object.keys(APP.d._src||{}),files:Object.keys(APP.d.myFiles||{})})")
    check(bool(v["g"] and v["f"] and v["e"] and v["fd"] and v["a"]), "EECP and fire plan details present", json.dumps(v))
    if mode == "uploads":
        check("genMake" in v["src"] and "fireDate" in v["src"], "details came from the uploaded plans", json.dumps(v["src"]))
    else:
        check(not v["files"] and not v["src"], "manual mode: nothing uploaded, nothing read from files", json.dumps(v))

    # dates
    pg.evaluate("APP.go('dates')")
    pg.wait_for_timeout(1200)
    if pg.is_visible("#ackChk"):
        pg.check("#ackChk"); pg.click("#ackGo"); pg.evaluate("APP.go('dates')"); pg.wait_for_timeout(800)
    unconf = pg.evaluate("Object.entries(APP.d.radarOK||{}).length")
    check(unconf > 5, f"dates confirmed ({unconf})")

    # reminders: turn on, then check the server copy
    for c in pg.query_selector_all("[data-rtype]"):
        if not c.is_checked():
            c.check()
    pg.click("#rdOn")
    pg.wait_for_timeout(2500)
    rec = J("/__get?k=r2:u:" + email)
    items = [i for fac in (rec or {}).get("facilities", {}).values() for i in fac["items"]]
    types = sorted({i["type"] for i in items})
    check(rec and rec.get("on"), "reminders on")
    for t in ["license", "fire", "eecp", "agreements", "cemp", "drills"]:
        check(t in types, f"reminder synced: {t}", ",".join(types))
    if mode == "manual":
        nodoc = [i["id"] for i in items if i["type"] in ("license", "fire", "eecp") and not i.get("doc")]
        check(len(nodoc) >= 3, "manual-only dates (no document) are synced for reminders", json.dumps(nodoc))

    # test email
    n0 = len(J("/__mails"))
    pg.evaluate("APP.go('dates')")
    pg.wait_for_timeout(800)
    with pg.expect_response(lambda r: "/api/remind" in r.url and r.request.method == "POST" and "mytest" in (r.request.post_data or "")) as resp:
        pg.click("#rdMyTest")
    status = resp.value.status
    pg.wait_for_timeout(800)
    sent = len(J("/__mails")) - n0
    check(status == 200 and sent == 1, "test email returns 200 with 1 email", f"status {status}, {sent} emails")
    check(not errs, "no page errors", "; ".join(errs[:3]))
    print(f"  ({time.time() - t0:.0f}s)")
    ctx.close()


modes = sys.argv[1:] or ["uploads", "manual"]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None)
    for m in modes:
        run(m, b)
    b.close()
print("\nALL PASSED" if not FAILS else f"\n{len(FAILS)} FAILED: " + "; ".join(FAILS))
sys.exit(1 if FAILS else 0)
