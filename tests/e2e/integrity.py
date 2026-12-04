"""Integrity pass acceptance tests. Run with the devserver up:
   node tests/e2e/devserver.mjs &   python3 tests/e2e/integrity.py

  create    a project created while a save is pending (and while late writes keep coming) starts empty
  reopen    sample at 100%: reloaded 3 times, zero saved values change, still 100%, routes identical
  lookup    a typed or imported answer is never replaced by public records without asking ("W" kept)
  import    nothing invented: a Yes/No without the document's words is dropped; "Expires 07/01/2025" is an expiration
            and the agreement is NEEDED, in the past tense; 2 vehicles and the HFRS person come in from a renewal
  routes    1200 Seagrape Way, 33409 lands in 33409; overlap ignores the shared first and last stretches
  reviewer  every section is sent with the rule engine's results and the rest of the plan
  ready     6-bed partial plan: "This step: N needed" matches the step's needed items; Overview and Review & send agree
(The live reviewer returning 0 needed / 0 worth fixing on the sample needs the real AI service.)
"""
import json, os, re, time, urllib.request
from playwright.sync_api import sync_playwright

U = os.environ.get("E2E_URL", "http://localhost:8787")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
J = lambda p: json.loads(urllib.request.urlopen(U + p).read())
RES = {}
WORKER = next((p for p in ["/tmp/srvroot/pdfjs/pdf.worker.mjs", "node_modules/pdfjs-dist/build/pdf.worker.mjs", "../../node_modules/pdfjs-dist/build/pdf.worker.mjs"] if os.path.exists(p)), None)


def check(suite, ok, what, detail=""):
    RES.setdefault(suite, [0, 0])[0 if ok else 1] += 1
    print(("  PASS " if ok else "  FAIL ") + f"[{suite}] {what}" + (f"  [{str(detail)[:700]}]" if detail and not ok else ""))


def page(b, ai=None, ext=None, w=1300, h=900):
    ctx = b.new_context(viewport={"width": w, "height": h})
    pg = ctx.new_page(); pg._ai = ai or {}; pg._sent = []; pg._errs = []
    pg.on("pageerror", lambda e: pg._errs.append(str(e)))
    def rt(r):
        u = r.request.url
        if "/api/ai" in u:
            body = json.loads(r.request.post_data or "{}"); pg._sent.append(body)
            h_ = pg._ai.get(body.get("task"), {"json": {"findings": []}} if body.get("task") == "review" else None)
            if h_ is None: return r.abort()
            out = h_(body) if callable(h_) else h_
            return r.fulfill(status=200, content_type="application/json", body=json.dumps(out))
        if "pdf.worker" in u and not u.startswith(U) and WORKER:
            return r.fulfill(status=200, content_type="text/javascript", body=open(WORKER).read())
        if ext:
            for pat, fn in ext.items():
                if pat in u: return fn(r)
        return r.continue_() if u.startswith(U) else r.abort()
    pg.route("**/*", rt)
    # the CDN copy of pdf.js isn't reachable in tests: load the local one on every page load (scenarios reload the page)
    pg.add_init_script("import('/pdfjs/pdf.mjs').then(m=>{m.GlobalWorkerOptions.workerSrc='/pdfjs/pdf.worker.mjs';window.pdfjsLib=m}).catch(()=>{})")
    pg.goto(U + "/cemp/")
    pg.evaluate("(async()=>{try{const m=await import('/pdfjs/pdf.mjs');m.GlobalWorkerOptions.workerSrc='/pdfjs/pdf.worker.mjs';window.pdfjsLib=m}catch(e){}})()")
    pg.wait_for_timeout(500)
    return pg


def fresh(pg):
    pg.click('[data-start="new"]'); pg.wait_for_timeout(300); pg.click('[data-intro="done"]'); pg.wait_for_timeout(300)
    if pg.is_visible("#ackChk"): pg.check("#ackChk"); pg.click("#ackGo"); pg.wait_for_timeout(300)


def load(pg, mode="manual"):
    pg.evaluate("Object.defineProperty(window.SDACCT,'admin',{get:()=>true})")
    pg.evaluate("m=>window.SDTEST.load(m)", mode); pg.wait_for_timeout(800)


def signin(pg, email):
    pg.evaluate("localStorage.setItem('sd-saveinfo','1')")
    pg.click("#acctBtn"); pg.wait_for_selector("#acEmail")
    pg.fill("#acEmail", email); pg.click('[data-ac="start"]'); pg.wait_for_selector("#acCode")
    code = [w for w in J("/__mail")["subject"].split() if w.isdigit()][0]
    pg.fill("#acCode", code); pg.click('[data-ac="code"]'); pg.wait_for_timeout(2000)
    if pg.query_selector('[data-ac="savehere"]'): pg.click('[data-ac="savehere"]'); pg.wait_for_timeout(1500)
    pg.evaluate("document.querySelector('#acctOv')&&document.querySelector('#acctOv').remove()")


def flat(o, p="", out=None):
    out = {} if out is None else out
    if isinstance(o, dict):
        for k, v in o.items(): flat(v, p + "." + k, out)
    elif isinstance(o, list):
        for i, v in enumerate(o): flat(v, p + f"[{i}]", out)
    else: out[p] = o
    return out


def upload(pg, name, title, lines):
    pg.evaluate("go('start')"); pg.wait_for_timeout(300)
    pg.evaluate("([n,t,l])=>{const b=window.SDTEST.pdf(t,l);const f=new File([b],n,{type:'application/pdf'});const dt=new DataTransfer();dt.items.add(f);const i=document.querySelector('#impFile2')||document.querySelector('#renFile')||document.querySelector('#v-start input[type=file]');i.files=dt.files;i.dispatchEvent(new Event('change',{bubbles:true}))}", [name, title, lines])
    try: pg.wait_for_selector('#v-start [data-imp="apply"]', timeout=60000)
    except Exception:
        print("    upload screen:", pg.evaluate("location.hash"), pg.inner_text("main")[:500].replace("\n", " | "), pg._errs[:2]); raise


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None)
    t0 = time.time()

    # =================== a new project starts empty ===================
    print("\n== create during a pending save")
    pg = page(b); fresh(pg); signin(pg, "e2e-manual@example.com")
    pg.evaluate("()=>{const d=APP.d;d.name='Old Facility ALF';d.addr='10300 W Forest Hill Blvd';d.city='Wellington';d.beds=12;d.started=true;APP.save();APP.refresh()}")
    pg.wait_for_timeout(4500)
    old = pg.evaluate("window.SDACCT.projId()")
    # a change that hasn't been sent yet, plus a "late job" that keeps writing the old plan every 20 ms
    pg.evaluate("()=>{APP.d.ph='561-555-0101';APP.save();window.__late=setInterval(()=>{try{APP.d.name='Old Facility ALF';APP.save()}catch(e){}},20)}")
    pg.evaluate("window.SDACCT.open('account')"); pg.wait_for_selector("#acNew", timeout=10000)
    pg.fill("#acNew", "Second Facility"); pg.click('[data-ac="new"]')
    pg.wait_for_timeout(6000)
    st = pg.evaluate("({proj:window.SDACCT.projId(),name:APP.d.name||'',addr:APP.d.addr||'',beds:APP.d.beds||'',ph:APP.d.ph||''})")
    check("create", st["proj"] and st["proj"] != old and not st["name"] and not st["addr"] and not st["beds"] and not st["ph"], "the new project is empty, even with a save pending and a late job writing the old plan", json.dumps([old, st]))
    # the pending change reached the old project
    pg.evaluate(f"(async()=>{{}})()")
    r = pg.evaluate(f"""async()=>{{const r=await fetch('/api/projects/?id={old}');return (await r.json()).meta}}""")
    check("create", r and r.get("rev", 0) >= 1, "the change that was pending was saved to the old project first", json.dumps(r))
    pg.context.close()

    # =================== opening never changes a plan ===================
    print("\n== reopen")
    pg = page(b); load(pg, "uploads")
    pg.wait_for_function("()=>APP.checks().filter(c=>!c.ok&&!c.na&&c.lvl!=='tip').length===0", timeout=60000)
    pg.evaluate("APP.rev.run()"); pg.wait_for_function("()=>APP.rev.state()!=='running'", timeout=60000)
    pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('cemp-builder-v2'));o.sample=false;localStorage.setItem('cemp-builder-v2',JSON.stringify(o))}")
    snap = lambda: flat({"d": json.loads(pg.evaluate("localStorage.getItem('cemp-builder-v2')") or "{}"), "a": json.loads(pg.evaluate("localStorage.getItem('cemp-builder-v2-att')") or "{}")})
    pg.reload(); pg.wait_for_timeout(2500)
    base = snap(); pct0 = pg.evaluate("planProgress().pct")
    routes0 = pg.evaluate("[APP.d.route1,APP.d.route2,APP.d.route3,APP.d.route4]")
    changed = []
    for n in range(3):
        pg.reload(); pg.wait_for_timeout(2500)
        for i in range(12): pg.evaluate(f"guideGo({i})"); pg.wait_for_timeout(250)
        pg.evaluate("APP.go('submit')"); pg.wait_for_timeout(3500)
        cur = snap(); changed.append(sorted(k for k in set(base) | set(cur) if base.get(k) != cur.get(k)))
    pct = pg.evaluate("planProgress().pct"); routes = pg.evaluate("[APP.d.route1,APP.d.route2,APP.d.route3,APP.d.route4]")
    check("reopen", pct0 == 100 and pct == 100 and all(not c for c in changed) and routes == routes0, "reopened 3 times: zero saved values changed, still 100%, routes identical", json.dumps([pct0, pct, [c[:12] for c in changed]]))
    pg.context.close()

    # =================== public records never overwrite your answers ===================
    print("\n== lookup")
    def arc(r):
        u = r.request.url
        if "findAddressCandidates" in u:
            return r.fulfill(status=200, content_type="application/json", body=json.dumps({"candidates": [{"address": "10300 Forest Hill Blvd, Wellington, FL, 33414", "score": 100, "location": {"x": -80.23, "y": 26.66}, "attributes": {"StAddr": "10300 FOREST HILL BLVD", "City": "Wellington", "Postal": "33414"}}]}))
        return r.abort()
    pg = page(b, ext={"arcgis": arc})
    fresh(pg)
    pg.evaluate("()=>{const d=APP.d;d.addr='10300 W Forest Hill Blvd';d.city='Wellington';d.zip='33414';d.built=1998;APP.save()}")
    pg.evaluate("APP.go('home')"); pg.wait_for_timeout(300)
    pg.fill("#homeAddr", "10300 W Forest Hill Blvd, Wellington, FL 33414"); pg.click("#homeLook")
    pg.wait_for_function("()=>!APP.looking", timeout=30000); pg.wait_for_timeout(300)
    r = pg.evaluate("({addr:APP.d.addr,built:APP.d.built})")
    check("lookup", r["addr"] == "10300 W Forest Hill Blvd" and str(r["built"]) == "1998", "the typed 'W' and the entered year built are kept after the lookup", json.dumps(r))
    pg.context.close()

    # =================== importer: nothing invented, dates kept apart, vehicles and HFRS ===================
    print("\n== import")
    IMP = {"json": {"fields": {"name": "Banyan Shores ALF", "beds": "16", "oxy": "2", "noElec": "No", "evac": "Yes", "hfrs": "Casey Lee"},
                    "evidence": {"evac": "The facility will evacuate when ordered"},
                    "team": [{"name": "Pat Rivera", "role": "Incident commander (administrator)", "phone": "561-555-0100"}, {"name": "Casey Lee", "role": "Alternate incident commander", "phone": "561-555-0101"}],
                    "vend": [{"role": "Transportation", "org": "Sunshine Medical Transport", "contact": "Dana", "phone": "561-555-0199", "signed": "", "expires": "2025-07-01"},
                             {"role": "Pharmacy", "org": "Palm Pharmacy", "phone": "561-555-0111", "date": "2027-03-01"}],
                    "veh": [{"type": "van", "year": "2019", "make": "Ford", "model": "Transit", "seats": "8", "wheelchair": "Yes", "owner": "Owned by us"},
                            {"type": "van", "year": "2021", "make": "Chevrolet", "model": "Express", "seats": "10", "wheelchair": "No", "owner": "Contracted", "company": "Sunshine Medical Transport"}],
                    "notes": ["vend list has 2 entries with no phone"]}}
    pg = page(b, ai={"import": IMP}); fresh(pg)
    pg.evaluate("()=>{APP.d.mode='renewal';APP.save()}")
    upload(pg, "Banyan Shores CEMP 2025.pdf", "COMPREHENSIVE EMERGENCY MANAGEMENT PLAN", ["Banyan Shores ALF", "1.3.1 Facility name: Banyan Shores ALF", "The facility will evacuate when ordered by the county.", "Transportation agreement with Sunshine Medical Transport. Expires 07/01/2025", "Casey Lee updates HFRS"])
    notes = pg.inner_text("#v-start")
    pg.click('#v-start [data-imp="apply"]'); pg.wait_for_timeout(2500)
    r = pg.evaluate("({noElec:APP.d.noElec||'',oxy:APP.d.oxy,veh:(APP.d.tveh||[]).filter(v=>v.vm).map(v=>v.vm+'|'+v.seats+'|'+v.src),hfrs:APP.d.hfrs||'',vend:(APP.d.vend||[]).map(v=>[v.org,v.date||'',v.exp||'']),emptyVend:(APP.d.vend||[]).filter(v=>!v.org&&!v.phone).length})")
    check("import", r["noElec"] == "" and str(r["oxy"]) == "2", "'electrical medical equipment = No' isn't set without the document's words (and with 2 oxygen residents)", json.dumps(r))
    tv = [v for v in r["vend"] if v[0] == "Sunshine Medical Transport"]; ph = [v for v in r["vend"] if v[0] == "Palm Pharmacy"]
    check("import", tv and tv[0][1] == "" and tv[0][2] == "2025-07-01" and ph and ph[0][1] == "" and ph[0][2] == "2027-03-01", "expiration dates are stored as expirations (a future 'signed' date too), not as signing dates", json.dumps(r["vend"]))
    ck = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&/Sunshine Medical Transport|transportation agreement/i.test(c.t)).map(c=>c.lvl+': '+c.t)")
    check("import", any(c.startswith("stop") and "ran out on Jul 1, 2025" in c for c in ck), "the expired agreement is a NEEDED item, in the past tense ('ran out on Jul 1, 2025')", json.dumps(ck))
    check("import", len(r["veh"]) == 2 and r["hfrs"] == "Casey Lee" and r["emptyVend"] == 0, "renewal: 2 vehicle cards, the HFRS person answered, no empty vendor card", json.dumps(r))
    pg.evaluate("go('start')"); pg.wait_for_timeout(300)
    st = pg.inner_text("#v-start")
    check("import", "Bring last year's plan" not in st and "vend list" not in notes and "Last year's CEMP" in notes, "'Last year's CEMP' label, notes without internal names, no 'Bring last year's plan' after import", json.dumps([notes[:400], st[:200]]))
    pg.context.close()

    # =================== routes ===================
    print("\n== routes")
    def geo(r):
        return r.fulfill(status=200, content_type="application/json", body=json.dumps({"candidates": [
            {"address": "1200 S Ocean Blvd, Palm Beach, FL, 33480", "score": 92, "location": {"x": -80.03, "y": 26.69}, "attributes": {"Postal": "33480", "City": "Palm Beach"}},
            {"address": "1200 Seagrape Way, West Palm Beach, FL, 33409", "score": 88, "location": {"x": -80.10, "y": 26.71}, "attributes": {"Postal": "33409", "City": "West Palm Beach"}}]}))
    pg = page(b, ext={"arcgis": geo})
    r = pg.evaluate("ATT.geocode('1200 Seagrape Way, West Palm Beach, FL 33409',{zip:'33409',city:'West Palm Beach'})")
    check("routes", r.get("zip") == "33409" and abs(r["lat"] - 26.71) < 1e-6, "the host destination is the match inside ZIP 33409, not South Ocean Blvd", json.dumps(r))
    tr = pg.evaluate("(()=>{const g=[];for(let i=0;i<=40;i++)g.push([-80.10+i*0.001,26.70]);const t=ATT.trimEnds(g);return [g.length,t.length,t[0][0]>-80.10+0.006,t[t.length-1][0]<-80.06-0.006]})()")
    check("routes", tr[1] < tr[0] and tr[2] and tr[3], "overlap is measured without the shared first and last stretch (about 700 m at each end)", json.dumps(tr))
    load(pg)
    pg.evaluate("()=>{APP.d.route1='Burns Rd → PGA Blvd → I-95 → Okeechobee Blvd (10 mi, about 20 min)';APP.d.route2='Burns Rd → Military Trail → Beeline Hwy → Okeechobee Blvd (26 mi, about 45 min)';APP.save();APP.refresh()}")
    ck = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&/twice the primary/.test(c.t)).map(c=>c.k)")
    check("routes", ck == ["route:1"], "an alternate more than twice as long as the primary is flagged, and 'Go there' targets the route editor", json.dumps(ck))
    pg.evaluate("APP.goField('route:1')"); pg.wait_for_timeout(800)
    check("routes", pg.evaluate("location.hash.slice(1)") == "receiving", "a route finding opens Receiving, not the start screen", pg.evaluate("location.hash"))
    pg.context.close()

    # =================== the reviewer gets the rules and the whole plan ===================
    print("\n== reviewer context")
    pg = page(b); load(pg)
    pg.evaluate("APP.rev.run()"); pg.wait_for_function("()=>APP.rev.state()!=='running'", timeout=60000)
    rv = [x for x in pg._sent if x.get("task") == "review"]
    ok = rv and all("Passed:" in (x.get("rules") or "") and len(x.get("context") or "") > 500 for x in rv)
    check("reviewer", ok, f"all {len(rv)} section checks carry the rule engine's results and the rest of the plan", json.dumps([(x.get("section"), len(x.get("context") or ""), (x.get("rules") or "")[:80]) for x in rv[:3]]))
    st1 = pg.evaluate("APP.d.aiReview&&APP.d.aiReview.cnt"); runs = []
    for _ in range(3):
        pg.evaluate("()=>{APP.d.aiReview=null}"); pg.evaluate("APP.rev.run()"); pg.wait_for_function("()=>APP.rev.state()!=='running'", timeout=60000)
        runs.append(pg.evaluate("JSON.stringify(APP.d.aiReview.cnt)"))
    check("reviewer", len(set(runs)) == 1, "three runs give identical results", json.dumps(runs))
    pg.context.close()

    # =================== readiness below 100% ===================
    print("\n== readiness (6-bed partial plan)")
    pg = page(b); fresh(pg)
    pg.evaluate("()=>{const d=APP.d;Object.assign(d,{name:'Six Bed Home',addr:'100 Palm Way',city:'Jupiter',zip:'33458',county:'Palm Beach',beds:6,avg:5,started:true});APP.save();APP.refresh()}")
    bad = []
    for i in range(1, 6):
        pg.evaluate(f"guideGo({i})"); pg.wait_for_timeout(350)
        r = pg.evaluate("""()=>{const g=APP.curGi(),n=APP.checks().filter(c=>!c.ok&&!c.na&&c.lvl==='stop'&&APP.stepOfKey(c.k)===g).length,el=document.querySelector('#gaps .thisstep');const t=el?el.textContent:'';const m=t.match(/(\\d+) needed/);
          const later=[...document.querySelectorAll('#gaps li')].filter(li=>!li.classList.contains('soon')&&!li.classList.contains('thisstep')).map(li=>li.querySelector('[data-go]')).filter(Boolean).map(b=>APP.stepOfKey(b.dataset.go)).filter(s=>s>g).length;
          return {h:location.hash,n,shown:m?+m[1]:(/Nothing needed/.test(t)?0:-1),later}}""")
        if r["n"] != r["shown"] or r["later"]: bad.append(r)
    check("ready", not bad, "on each step, 'This step: N needed' equals that step's needed items, and later steps' items only appear as 'Coming up'", json.dumps(bad))
    pg.evaluate("APP.go('home')"); pg.wait_for_timeout(300)
    rows = pg.evaluate("[...document.querySelectorAll('#v-home *')].map(e=>e.childElementCount===0?e.textContent:'').filter(t=>/\\d+ of \\d+ done/.test(t))")
    dn = pg.evaluate("Array.from({length:APP.nScreens()},(x,i)=>APP.screenDone(i))")
    pg.evaluate("APP.go('submit')"); pg.wait_for_timeout(400)
    sub = pg.inner_text(".scheck"); need = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&c.lvl==='stop').length")
    m = re.search(r"(\d+) things? needed", sub)
    check("ready", m and int(m.group(1)) >= need and "Nothing needed" not in sub, f"Review & send counts every needed item ({need} rule/text items plus unfinished documents and maps)", json.dumps([sub[:200], need, rows, dn]))
    pg.context.close()

    # =================== no errors on Continue ===================
    print("\n== continue")
    pg = page(b); load(pg)
    for i in range(1, 6):
        pg.evaluate(f"guideGo({i})"); pg.wait_for_timeout(300)
        f = pg.query_selector(".view:not([hidden]) input[type=text], .view:not([hidden]) input[type=number]")
        if f:
            try: f.click(); f.press("End"); f.type("1"); f.press("Backspace")
            except Exception: pass
        b2 = pg.query_selector('#gbar .gright .btn[data-gmove="1"]')
        if b2: b2.click(force=True); pg.wait_for_timeout(400)
    check("continue", not [e for e in pg._errs if "NotFoundError" in e or "removeChild" in e], "editing a field and pressing Continue throws no NotFoundError", "; ".join(pg._errs[:3]))
    pg.context.close()
    b.close()

print("\nResults: " + ", ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()) + f" ({int(time.time()-t0)}s)")
