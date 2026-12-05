"""The admin QA tools (Testability pass), plus regression tests no earlier suite covered.
   node tests/e2e/devserver.mjs &   python3 tests/e2e/qa_tools.py

  admin      an admin sees QA: Load scenario, Run checks, Copy report, Delete all test projects, What changed;
             a TEST project shows "Use test file" beside every upload box
  customer   a non-admin account never downloads qa/qa.js and sees none of it
  isolate    test projects: TEST badge, reminders refused by the server (no enrollment, no email; logged in the panel),
             not counted toward the project limit; a non-admin can't make one
  fixture    "Use test file" sends a fixture through the slot's normal upload and the accuracy report compares it
  delete     "Delete all test projects" asks in the page, lists count and names, removes only test projects;
             the admin clean-up refuses to remove real projects in bulk
  report     Run checks gives a plain-text PASS/FAIL report that Copy report puts on the clipboard
  regress    C-8 calls 911 right after a quick search; C-9 never locks or blocks exits
"""
import json, os, re, time, urllib.request
from playwright.sync_api import sync_playwright

U = os.environ.get("E2E_URL", "http://localhost:8787")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
WORKER = next((p for p in ["/tmp/srvroot/pdfjs/pdf.worker.mjs", os.path.join(ROOT, "node_modules/pdfjs-dist/build/pdf.worker.mjs")] if os.path.exists(p)), None)
J = lambda p: json.loads(urllib.request.urlopen(U + p).read())
RES = {}


def check(suite, ok, what, detail=""):
    RES.setdefault(suite, [0, 0])[0 if ok else 1] += 1
    print(("  PASS " if ok else "  FAIL ") + f"[{suite}] {what}" + (f"  [{str(detail)[:600]}]" if detail and not ok else ""))


def page(b, email=None):
    ctx = b.new_context(viewport={"width": 1300, "height": 900}, permissions=["clipboard-read", "clipboard-write"]); pg = ctx.new_page(); pg._errs = []; pg._qa = []
    pg.on("pageerror", lambda e: pg._errs.append(str(e)))
    pg.on("request", lambda r: pg._qa.append(r.url) if "/qa/" in r.url else None)
    def rt(r):
        u = r.request.url
        if "pdf.worker" in u and not u.startswith(U) and WORKER: return r.fulfill(status=200, content_type="text/javascript", body=open(WORKER).read())
        return r.continue_() if u.startswith(U) else r.abort()
    pg.route("**/*", rt)
    pg.add_init_script("import('/pdfjs/pdf.mjs').then(m=>{m.GlobalWorkerOptions.workerSrc='/pdfjs/pdf.worker.mjs';window.pdfjsLib=m}).catch(()=>{})")
    pg.goto(U + "/cemp/"); pg.wait_for_timeout(400)
    pg.click('[data-start="new"]'); pg.wait_for_timeout(250); pg.click('[data-intro="done"]'); pg.wait_for_timeout(250)
    if pg.is_visible("#ackChk"): pg.check("#ackChk"); pg.click("#ackGo"); pg.wait_for_timeout(250)
    if email:
        pg.evaluate("localStorage.setItem('sd-saveinfo','1')")
        pg.click("#acctBtn"); pg.wait_for_selector("#acEmail"); pg.fill("#acEmail", email); pg.click('[data-ac="start"]'); pg.wait_for_selector("#acCode")
        code = [w for w in J("/__mail")["subject"].split() if w.isdigit()][0]
        pg.fill("#acCode", code); pg.click('[data-ac="code"]'); pg.wait_for_timeout(1800)
        if pg.query_selector('[data-ac="savehere"]'): pg.click('[data-ac="savehere"]'); pg.wait_for_timeout(1200)
        pg.evaluate("document.querySelector('#acctOv')&&document.querySelector('#acctOv').remove()")
    return pg


def api(pg, path, body=None):
    return pg.evaluate("async([p,b])=>{const r=await fetch(p,b?{method:'POST',headers:{'content-type':'application/json','x-surveyday':'1'},body:JSON.stringify(b)}:{cache:'no-store'});let j={};try{j=await r.json()}catch(e){}return {status:r.status,j}}", [path, body])


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None)
    t0 = time.time()

    # =================== a customer sees nothing ===================
    print("\n== customer")
    pg = page(b, "qa-customer@example.org"); pg.wait_for_timeout(1500)
    r = pg.evaluate("({qa:typeof window.__qa,btn:!!document.querySelector('#qaBtn'),pick:!!document.querySelector('.qa-pick'),tag:!!document.querySelector('.qatag')})")
    check("customer", r == {"qa": "undefined", "btn": False, "pick": False, "tag": False} and not pg._qa, "a non-admin account never loads the QA tools and sees none of them", json.dumps([r, pg._qa[:3]]))
    c = api(pg, "/api/projects/", {"action": "create", "name": "Sneaky", "test": True})
    lst = api(pg, "/api/projects/")["j"]["projects"]
    check("customer", c["status"] == 402 or not any(x.get("test") for x in lst), "a non-admin can't make a test project", json.dumps([c, lst]))
    pg.context.close()

    # =================== admin: the panel ===================
    print("\n== admin")
    pg = page(b, "e2e-manual@example.com"); pg.wait_for_function("()=>window.__qa", timeout=20000)
    real = pg.evaluate("window.SDACCT.projId()")
    pg.click("#qaBtn"); pg.wait_for_selector("#qaP"); pg.wait_for_timeout(1200)
    t = pg.inner_text("#qaP")
    want = ["Load scenario", "Run checks", "Copy report", "Delete all test projects", "What changed", "Last CI run", "Replay"]
    check("admin", all(w in t for w in want), "the QA panel has Load scenario, Run checks, Copy report, Delete all test projects, What changed, the CI result and the AI mode", [w for w in want if w not in t])
    n_sc = pg.evaluate("document.querySelectorAll('#qaScn option').length")
    check("admin", n_sc == 13, f"Load scenario lists the 13 scenarios ({n_sc})")

    # =================== a test project ===================
    print("\n== isolate")
    users0 = J("/__get?k=user:e2e-manual@example.com") or {}
    pg.select_option("#qaScn", "S07"); pg.click('[data-qa="load"]'); pg.wait_for_timeout(2500)
    pg.wait_for_function("()=>window.__qa&&__qa.last()&&__qa.last().scenario==='S07'", timeout=120000)
    tp = pg.evaluate("window.SDACCT.projId()")
    meta = J(f"/__get?k=proj:{tp}") or {}
    badge = pg.evaluate("(document.querySelector('#acctBtn')||{}).innerText||''")
    users1 = J("/__get?k=user:e2e-manual@example.com") or {}
    check("isolate", meta.get("test") and meta.get("scenario") == "S07" and "TEST" in badge and tp != real, "Load scenario makes a new project marked TEST (badge on the account button)", json.dumps([meta.get("test"), badge[:40]]))
    check("isolate", users1.get("projects") == users0.get("projects"), "a test project isn't counted toward the account's projects", json.dumps([users0.get("projects"), users1.get("projects")]))
    m0 = len(J("/__mails"))
    r = pg.evaluate("""async()=>{const b={action:'optin',types:['annual'],consentVer:'x',facility:{key:'p'+SDACCT.projId(),name:'Test',items:[]}};const r=await fetch('/api/remind/',{method:'POST',headers:{'content-type':'application/json','x-surveyday':'1'},body:JSON.stringify(b)});return await r.json()}""")
    rec = J("/__get?k=r2:u:e2e-manual@example.com") or {}
    pg.wait_for_timeout(300)
    logged = pg.evaluate("__qa.log.mail.length")
    check("isolate", r.get("test") and ("p" + tp) not in (rec.get("facilities") or {}) and len(J("/__mails")) == m0 and logged >= 1, "reminders for a test project: the server enrolls nothing and sends no email; the QA panel logs it", json.dumps([r.get("skipped"), list((rec.get("facilities") or {}).keys()), logged]))

    # =================== Use test file ===================
    print("\n== fixture")
    pg.evaluate("APP.go('submit')"); pg.wait_for_timeout(1200)
    n_pick = pg.evaluate("document.querySelectorAll('#v-submit .qa-pick').length"); n_up = pg.evaluate("document.querySelectorAll('#v-submit input[data-myfile]').length")
    check("fixture", n_pick >= 1 and n_pick == n_up, f"every upload box on Review & send has “Use test file” ({n_pick}/{n_up})")
    sel = pg.locator('#v-submit .qa-pick[data-slot="license"]').first
    print("    license pickers:", pg.locator('#v-submit .qa-pick[data-slot="license"]').count(), pg.evaluate("[...document.querySelectorAll('#v-submit .qa-pick')].map(s=>s.dataset.slot).join(',')"))
    sel.select_option("ahca-license.pdf"); pg.wait_for_timeout(500)
    pg.wait_for_function("()=>/ahca-license\\.pdf/.test((document.querySelector('#v-submit')||{}).innerText||'')", timeout=30000)
    pg.wait_for_timeout(2500)
    msg = pg.inner_text("#qaP") if pg.query_selector("#qaP") else ""
    acc = pg.evaluate("__qa.accuracy(['ahca-license.pdf'])")
    check("fixture", "ahca-license.pdf" in pg.inner_text("#v-submit") and len(acc) == 3, "the test file goes into the license slot through its normal upload, and its values are compared with the truth file", json.dumps(acc))
    print("    accuracy:", "; ".join(f"{x['label']}: {'ok' if x['ok'] else 'expected ' + x['want'] + ', got ' + (x['got'] or 'blank')}" for x in acc))

    # =================== Run checks / Copy report ===================
    print("\n== report")
    if not pg.query_selector("#qaP"): pg.click("#qaBtn")
    pg.click('[data-qa="run"]'); pg.wait_for_function("()=>__qa.last()&&!__qa.last().scenario||(__qa.last()&&Date.now()-Date.parse(__qa.last().at)<60000)", timeout=120000); pg.wait_for_timeout(500)
    L = pg.evaluate("__qa.last()")
    lines = L["text"].splitlines()
    check("report", L["text"].startswith("Surveyday QA report") and any(l.strip().startswith(("PASS", "FAIL")) for l in lines) and "Performance" in L["text"], "Run checks gives a plain-text report of PASS/FAIL lines with performance numbers")
    pg.click('[data-qa="copy"]'); pg.wait_for_timeout(400)
    clip = pg.evaluate("navigator.clipboard.readText().catch(()=>'')")
    check("report", clip.startswith("Surveyday QA report"), "Copy report puts the plain-text report on the clipboard")

    # =================== Simulate AI outage (FIX PASS 4) ===================
    print("\n== outage")
    if not pg.query_selector("#qaP"): pg.click("#qaBtn"); pg.wait_for_timeout(400)
    pct0 = pg.evaluate("planProgress().pct"); need0 = pg.evaluate("APP.sendModel().need")
    pg.click('[data-qa="outage"]'); pg.wait_for_timeout(1200)
    btn = pg.evaluate("document.querySelector('#qaBtn').textContent")
    al = J("/__get?k=aialert")
    check("outage", "AI DOWN" in btn and not al, "Simulate AI outage shows the AI DOWN badge in this tab only: nothing in the real alert log", json.dumps([btn, al])[:300])
    pg.evaluate("(async()=>{APP.d.aiReview=null;await APP.rev.run()})()"); pg.wait_for_function("()=>APP.rev.state()!=='running'", timeout=60000)
    pg.evaluate("APP.go('submit')"); pg.wait_for_timeout(800)
    rv = pg.evaluate("(document.querySelector('#revSec')||{}).innerText||''")
    check("outage", "couldn't run right now. Your plan is still complete" in rv and "Last checked" not in rv and pg.evaluate("planProgress().pct") == pct0 and pg.evaluate("APP.sendModel().need") == need0, "with the AI down, the reviewer shows the couldn't-run message (not 'Last checked') and the plan's progress and needed count don't change", rv[:300])
    imp = pg.evaluate("(async()=>{try{await APP.aiTask('import',{text:'x'});return 'answered'}catch(e){return APP.aiErr(e)}})()")
    check("outage", "enter this yourself" in imp, "an import with the AI down falls back to typing, with a clear message", imp)
    if not pg.query_selector("#qaP"): pg.click("#qaBtn"); pg.wait_for_timeout(300)
    pg.click('[data-qa="outage"]'); pg.wait_for_timeout(500)
    btn2 = pg.evaluate("document.querySelector('#qaBtn').textContent")
    check("outage", "AI DOWN" not in btn2 and not J("/__get?k=aialert") and not [m for m in J("/__mails") if "Simulated" in m.get("subject", "")], "turning it off clears the badge; no alert is stored and no email is sent", btn2)

    # =================== Delete all test projects ===================
    print("\n== delete")
    bulk = api(pg, "/api/admin/", {"action": "cleanup", "enrollments": [], "projects": [{"owner": "e2e-manual@example.com", "id": real}, {"owner": "e2e-manual@example.com", "id": tp}]})
    check("delete", bulk["status"] == 400 and J(f"/__get?k=proj:{real}"), "the admin clean-up refuses to remove real projects in bulk", json.dumps(bulk))
    pg.click('[data-qa="dellist"]'); pg.wait_for_selector("#qaP .confirm"); conf = pg.inner_text("#qaP .confirm")
    check("delete", re.search(r"Delete \d+ test project", conf) and "S07" in conf, "Delete all test projects asks in the page, with the count and the names", conf[:200])
    pg.click('[data-qa="delyes"]'); pg.wait_for_timeout(2500)
    check("delete", not J(f"/__get?k=proj:{tp}") and J(f"/__get?k=proj:{real}"), "only test projects are removed; the real project stays")
    pg.context.close()

    # =================== regressions not covered elsewhere ===================
    print("\n== regress")
    pg = page(b)
    pg.evaluate("Object.defineProperty(window.SDACCT,'admin',{get:()=>true})"); pg.evaluate("window.SDTEST.load('manual')"); pg.wait_for_timeout(800)
    S = dict((x[0], x[2]) for x in pg.evaluate("APP.sops()"))
    c8, c9 = S.get("C-8", ""), S.get("C-9", "")
    check("regress", re.search(r"quick, organized search", c8) and re.search(r"calls 911 immediately", c8) and "Don't wait to call" in c8, "C-8 (missing resident): a quick search, then 911 immediately", c8[:300])
    check("regress", re.search(r"never locked or blocked", c9) and not re.search(r"\block (the|all|every) (door|room)s?\b", c9, re.I), "C-9 (active threat): rooms are never locked and exits stay usable", c9[:300])
    # FIX PASS 2: live reviewer findings on S12, each now answered in the text
    allS = "\n".join(S.values())
    check("regress", "as required" not in allS, "no SOP says AHCA or the health department are notified 'as required' (C-7, C-8)", [k for k, v in S.items() if "as required" in v])
    check("regress", re.search(r"same day calls the AHCA Field Office", c8), "C-8 names who reports to AHCA and when", c8[:400])
    check("regress", "two-way radio" not in allS, "the communications SOP doesn't rely on radios the plan never lists (C-11 vs 3.4.6)")
    gasS = next((v for k, v in S.items() if re.search(r"smell of gas", v)), "")
    check("regress", "propane supplier" in gasS, "with propane fuel, the gas-leak SOP calls the propane supplier (C-5)", gasS[:300])
    c4 = next((v for k, v in S.items() if re.search(r"81°F", v) and "generator" in v), "")
    check("regress", re.search(r"within 2 hours", c4) and re.search(r"less than 24 hours|gas service to the generator stops", c4), "the power-outage SOP has a decision point for moving residents (C-4)", c4[:400])
    c11 = next((v for k, v in S.items() if v.startswith("Trigger: phones, internet or water")), "")
    check("regress", "email only while the internet is up" in c11, "the phones/internet SOP doesn't rely on email when the internet is down (C-11)", c11[:300])
    pg.evaluate("()=>{APP.d.receive='Yes';APP.d.receiveN=4;APP.d.ex=[{month:'March',type:'Tabletop exercise'},{month:'September',type:'Fire drill'},{month:'October',type:'Functional exercise'}];APP.save();APP.refresh()}")
    A = pg.evaluate("Object.fromEntries(answers().flatMap(s=>s[1]).map(x=>[x[0],x[2]]))")
    check("regress", re.search(r"plus at least \d+ more for up to 4 evacuees", A.get("3.6.5", "")), "3.6.5 gives a number of extra staff for the evacuees", A.get("3.6.5", "")[:300])
    t371 = A.get("3.7.1", "")
    check("regress", "clears the area for re-entry" in t371 and "immediate needs" in t371 and "when required" not in t371, "3.7.1 follows Rule 59A-36.019(4): county clearance and residents' immediate needs", t371[:300])
    pg.evaluate("()=>{APP.d.tveh=[APP.d.tveh&&APP.d.tveh[0]||{src:'Contracted company',seats:8}];APP.save();APP.refresh()}")
    t3541 = pg.evaluate("(answers().flatMap(s=>s[1]).find(x=>x[0]==='3.5.4.1')||[])[2]||''")
    check("regress", "It seats" in t3541 and "Together they seat" not in t3541, "3.5.4.1 with one vehicle doesn't say 'Together they seat'", t3541[:300])
    t333 = A.get("3.3.3", "")
    check("regress", re.search(r"covered for the full \d+ days of supplies in Section 3.3.2", t333), "3.3.3 oxygen backup matches the plan's supply days (3.3.2)", t333[:400])
    t45 = A.get("4.5", "")
    check("regress", "Fire drills (September)" in t45 and "• September" not in t45, "4.5 lists fire drills separately from the two CEMP exercises", t45[:400])
    pg.context.close()
    b.close()

print("\nResults: " + ", ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()) + f" ({int(time.time()-t0)}s)")
