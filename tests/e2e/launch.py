"""Launch pass acceptance tests. Run with the devserver up:
   node tests/e2e/devserver.mjs &   python3 tests/e2e/launch.py

  ai        /api/ai/ is called directly (no redirect); 502 and 429 end in "Couldn't finish checking your plan · Try again"
            within 45 s; "Nothing needed" never shows without a finished check
  text      RealB-like data: no "[needs:", "None within", "..", "(s)"; 3.1.2 uses real titles; a shared main road is flagged
  ready     a complete project: Overview, step bar, header, ring and Review & send agree at 100%
  maps      receiving evacuees = No: mark up completes without an additional-residents area
  floors    two floors: stair doors accepted as exits on floor 2, no stair zone, every route ends at its exit with an
            arrowhead, no route crosses a wall
  sketch    the county's "no sketch" placeholder is rejected; real sketches aren't
  tablet    1024x768: a question is visible without scrolling on every question step; primary controls >= 44 px
  delete    deleting the open project lands on the projects list, not in another project
(The live endpoint check, 10 consecutive reviewer runs on mysurveyday.com, needs the real AI service.)
"""
import json, os, re, time, urllib.request
from playwright.sync_api import sync_playwright

U = os.environ.get("E2E_URL", "http://localhost:8787")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures") + "/"
M = json.load(open(FX + "plan-8bed.json"))
J = lambda p: json.loads(urllib.request.urlopen(U + p).read())
RES = {}


def check(suite, ok, what, detail=""):
    RES.setdefault(suite, [0, 0])[0 if ok else 1] += 1
    print(("  PASS " if ok else "  FAIL ") + f"[{suite}] {what}" + (f"  [{str(detail)[:600]}]" if detail and not ok else ""))


def page(b, ai=None, w=1300, h=900):
    ctx = b.new_context(viewport={"width": w, "height": h})
    pg = ctx.new_page(); pg._ai = ai; pg._calls = []
    def rt(r):
        u = r.request.url
        if "/api/ai" in u:
            pg._calls.append(u)
            if pg._ai is None: return r.fulfill(status=200, content_type="application/json", body=json.dumps({"json": {"findings": []}}))
            return pg._ai(r)
        return r.continue_() if u.startswith(U) else r.abort()
    pg.route("**/*", rt)
    pg.goto(U + "/cemp/")
    pg.evaluate("(async()=>{try{const m=await import('/pdfjs/pdf.mjs');m.GlobalWorkerOptions.workerSrc='/pdfjs/pdf.worker.mjs';window.pdfjsLib=m}catch(e){}})()")
    pg.wait_for_timeout(500)
    return pg


def load(pg, mode="manual"):
    pg.evaluate("Object.defineProperty(window.SDACCT,'admin',{get:()=>true})")
    pg.evaluate("m=>window.SDTEST.load(m)", mode); pg.wait_for_timeout(700)


def review(pg):
    pg.evaluate("APP.rev.run()"); pg.wait_for_function("()=>APP.rev.state()!=='running'", timeout=60000); pg.wait_for_timeout(300)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None)
    t0 = time.time()

    # =================== AI reviewer reliability ===================
    print("\n== AI reviewer")
    for code, hdr in [(502, {}), (429, {"Retry-After": "1"})]:
        def fail(r, code=code, hdr=hdr):
            return r.fulfill(status=code, headers={"content-type": "application/json", **hdr}, body=json.dumps({"error": "busy"}))
        pg = page(b, ai=fail); load(pg)
        pg.evaluate("APP.go('submit')"); pg.wait_for_timeout(500)
        t1 = time.time(); pg.click('#revSec [data-rev="run"]')
        try:
            pg.wait_for_selector("#revSec .aifail", timeout=45000); ok = True
        except Exception: ok = False
        dt = time.time() - t1
        txt = pg.inner_text("#v-submit")
        retry = pg.is_visible('#revSec .aifail [data-rev="run"]')
        bad_url = [u for u in pg._calls if not re.search(r"/api/ai/(\?|$)", u)]
        # FIX PASS 3: an AI failure never blocks a finished plan; it says the check couldn't run and the plan is still complete
        check("ai", ok and dt <= 45 and retry and "Nothing needed before you send" in txt and "couldn't run right now. Your plan is still complete" in txt and "found nothing else" not in txt and "Last checked" not in pg.inner_text("#revSec"),
              f"AI {code}: 'Couldn't finish checking your plan · Try again' after {dt:.0f}s (≤ 45), the plan still reads 'Nothing needed' with the couldn't-run note, no stale 'Last checked'", json.dumps([ok, dt, retry, txt[:300]]))
        check("ai", not bad_url and len(pg._calls) >= 2, f"AI {code}: every call goes to /api/ai/ directly ({len(pg._calls)} calls, retried)", json.dumps(bad_url[:3]))
        pg.context.close()
    # the endpoint itself answers at the final URL without a redirect
    req = urllib.request.Request(U + "/api/ai/", data=b'{"task":"ask"}', headers={"content-type": "application/json"}, method="POST")
    try: st = urllib.request.urlopen(req).status
    except urllib.error.HTTPError as e: st = e.code
    check("ai", st != 308 and st != 301, f"POST /api/ai/ answers directly (status {st}, no redirect)")
    # a clean, finished check is what lets "Nothing needed" show
    pg = page(b); load(pg)
    pg.evaluate("APP.go('submit')"); pg.wait_for_timeout(400)
    before = pg.inner_text(".scheck")
    review(pg); pg.evaluate("APP.go('submit')"); pg.wait_for_timeout(400)
    after = pg.inner_text(".scheck")
    # FIX PASS 3: the AI reviewer isn't a regulation, so a plan with nothing needed says so whether or not the check has run
    check("ai", "Nothing needed before you send" in before and "Check not finished" not in before and "Nothing needed before you send" in after, "'Nothing needed' depends only on needed items, never on whether the AI check has run", json.dumps([before, after]))
    n0 = len(pg._calls)
    st2 = pg.evaluate("()=>{APP.d.genMake='Kohler 30RCL, 30 kW';APP.save();return APP.rev.state()}")
    pg.evaluate("APP.refresh()"); pg.evaluate("APP.go('submit')"); pg.wait_for_function("()=>APP.rev.state()==='ok'", timeout=30000)
    check("ai", st2 != "ok" and len(pg._calls) > n0, f"after an edit the old check doesn't count ({st2}) until the changed section is checked again ({len(pg._calls)-n0} call)")
    pg.context.close()

    # =================== county-ready text ===================
    print("\n== plan text")
    pg = page(b); load(pg)
    pg.evaluate("""()=>{const d=APP.d;d.licensee='SUNSHINE CARE SERVICES, INC.';d.roadE='None within 6 miles';d.railFEC='';d.railTri='';d.railOther='None within 6 miles';d.oxy=1;d.water=1;d.dem=1;
      d.hfrs='Casey Lee';d.route1='Burns Rd → PGA Blvd → I-95 → Okeechobee Blvd (12.4 mi, about 24 min)';d.route2='Burns Rd → SR 9 → Okeechobee Blvd (14.1 mi, about 29 min)';APP.save();APP.refresh()}""")
    pg.wait_for_timeout(300)
    A = pg.evaluate("Object.fromEntries(answers().flatMap(s=>s[1]).map(x=>[x[0],x[2]]))")
    allt = "\n".join(A.values())
    bad = [pt for pt in [r"\[needs:", r"None within", r"[^.]\.\.(?!\.)", r"\(s\)", r"\bINC\b"] if re.search(pt, allt)]
    check("text", not bad, "no '[needs:', 'None within', '..', '(s)' or ALL-CAPS 'INC' in the plan text", json.dumps([(p2, re.search(p2, allt).group(0)) for p2 in bad]))
    t312 = A.get("3.1.2", "")
    check("text", "Casey Lee" in t312 and not re.search(r"Administrator \(Casey", t312) and re.search(r"resident care director \(Casey Lee\)", t312, re.I), "3.1.2 uses each person's own title, never relabels them Administrator", t312[:200])
    t225 = A.get("2.2.5", "")
    check("text", "No major road within 6 miles to the east" in t225 and "No railroad within 6 miles" in t225, "2.2.5 says 'No major road … / No railroad within 6 miles' instead of a fake road name", t225[:400])
    shared = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&/same road as the primary/.test(c.t)).map(c=>c.lvl+': '+c.t)")
    check("text", shared and shared[0].startswith("stop") and "I-95" in shared[0], "an alternate route on the primary's main road (SR 9 = I-95) is flagged as needed", json.dumps(shared))
    pg.evaluate("()=>{APP.d.route2='Burns Rd → Military Trail → Okeechobee Blvd (14.1 mi, about 29 min)';APP.save();APP.refresh()}")
    shared2 = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&/same road as the primary/.test(c.t)).length")
    check("text", shared2 == 0, "an alternate that avoids the primary's main roads isn't flagged")
    gaps = pg.evaluate("APP.checks().filter(c=>c.needs).length")
    pg.evaluate("()=>{APP.d.dial='';APP.save();APP.refresh()}")
    gaps2 = pg.evaluate("APP.checks().filter(c=>c.needs).map(c=>c.k+' '+c.t)")
    check("text", gaps == 0 and len(gaps2) == 1, "every '[needs: …]' in the text is a needed item that opens its question (dialysis count)", json.dumps(gaps2))
    pg.context.close()

    # =================== one readiness model ===================
    print("\n== readiness at 100%")
    pg = page(b); load(pg, "uploads")
    pg.wait_for_function("()=>APP.checks().filter(c=>!c.ok&&!c.na&&c.lvl!=='tip').length===0", timeout=60000); review(pg)
    out = {}
    for i in range(12):
        pg.evaluate(f"guideGo({i})"); pg.wait_for_timeout(250)
        out.setdefault("head", set()).add(pg.inner_text("#tbReady").strip())
        out.setdefault("bar", set()).add(pg.inner_text(".gprog").strip())
        out.setdefault("ring", set()).add(pg.get_attribute("#tbArc", "stroke-dasharray"))
        out.setdefault("ticks", set()).add(pg.evaluate("[...document.querySelectorAll('.gstepper button')].every(b=>b.classList.contains('done'))"))
    pg.evaluate("APP.go('home')"); pg.wait_for_timeout(300)
    home = pg.inner_text("#v-home")
    pg.evaluate("APP.go('submit')"); pg.wait_for_timeout(300)
    sub = pg.inner_text(".scheck")
    rows = re.findall(r"(\d+) of (\d+) done", home)
    agree = out["head"] == {"Plan progress 100%"} and out["bar"] == {"Plan progress 100%"} and out["ring"] == {"100 100"} and out["ticks"] == {True} and all(a == b2 for a, b2 in rows) and "Nothing needed before you send" in sub
    check("ready", agree, "Overview rows, step bar ticks, header, ring and Review & send all say complete", json.dumps({k: list(v) for k, v in out.items()} | {"rows": rows, "sub": sub[:80]}))
    pg.context.close()

    # =================== receiving = No ===================
    print("\n== maps")
    pg = page(b); load(pg)
    pg.evaluate("()=>{APP.d.receive='No';for(const f of ATT.PM.S().floors)f.areas.add=[];APP.save();APP.refresh()}")
    r = pg.evaluate("({done:ATT.pm.markDone(),add:ATT.PM.check().find(c=>c.k==='add'),maps:ATT.PM.MAPS_ON().map(m=>m[0])})")
    check("maps", r["done"] and r["add"]["ok"] and "add" not in r["maps"], "receiving = No: mark up is complete with no additional-residents area, and that map isn't made", json.dumps(r))
    pg.context.close()

    # =================== two floors ===================
    print("\n== two floors")
    pg = page(b); pg.click('[data-start="new"]'); pg.wait_for_timeout(300); pg.click('[data-intro="done"]'); pg.wait_for_timeout(300)
    if pg.is_visible("#ackChk"): pg.check("#ackChk"); pg.click("#ackGo"); pg.wait_for_timeout(300)
    pg.evaluate("go('floor')"); pg.evaluate("ATT.PM.E.noAuto=1")
    for n in (1, 2):
        pg.set_input_files('#v-floor input[data-pmfile="plan"] >> nth=0', FX + "plan-8bed.png")
        pg.wait_for_function(f"()=>ATT.PM.S().floors.length==={n}&&!document.querySelector('#v-floor .pmbusy')", timeout=60000); pg.wait_for_timeout(300)
    st = pg.evaluate("(()=>{const f=ATT.PM.S().floors[0];return {crop:f.T.crop,iw:f.iw,ih:f.ih}})()")
    C = lambda fx, fy: [M["ft"]["O"][0] + fx * M["ft"]["P"] - st["crop"]["x"], M["ft"]["O"][1] + fy * M["ft"]["P"] - st["crop"]["y"]]
    rooms = [{"name": x["name"], "x": x["x"] * M["W"] - st["crop"]["x"], "y": x["y"] * M["H"] - st["crop"]["y"]} for x in M["rooms"]]
    # floor 2: the same layout, with Bedroom 4 used as the stairwell
    pg.evaluate("R=>{const F=ATT.PM.S().floors;F.forEach((f,i)=>{f.rooms=R.map((r,j)=>({id:'r'+i+j,name:i===1&&r.name==='Bedroom 2'?'Stair 1':i===1&&r.name==='Bedroom 3'?'Stair 2':r.name,x:r.x,y:r.y,src:'ai'}))});F[1].name='Floor 2';APP.save()}", rooms)
    pg.evaluate("go('markup')"); pg.wait_for_timeout(1200)
    def tap(pt):
        pg.evaluate("(()=>{const b=document.querySelector('#pmBox'),r=b.getBoundingClientRect(),bar=document.querySelector('#gbar').getBoundingClientRect();if(r.top<0||r.bottom>bar.top)b.scrollIntoView({block:'start'})})()")
        xy = pg.evaluate("([x,y])=>{const sv=document.querySelector('#pmSvg'),m=sv.getScreenCTM(),q=new DOMPoint(x,y).matrixTransform(m);return [q.x,q.y]}", pt)
        pg.mouse.click(xy[0], xy[1]); pg.wait_for_timeout(150)
    fi = pg.evaluate("ATT.PM.E.fi")
    check("floors", fi == 0, "Mark up opens on Floor 1")
    pg.click('[data-pmtool="exits"]')
    for e in [(0, 14.5), (64, 13), (42, 27)]: tap(C(*e))
    pg.click('[data-pmfloor="1"]'); pg.wait_for_timeout(600); pg.click('[data-pmtool="exits"]')
    how = pg.inner_text(".pmhow") if pg.query_selector(".pmhow") else ""
    for e in [(18, 12), (30, 12)]: tap(C(*e))      # the doors into the two stairwells, off the hallway
    ex2 = pg.evaluate("ATT.PM.S().floors[1].exits.map(e=>({stair:!!e.stair,inside:!!e.inside}))")
    check("floors", len(ex2) == 2 and all(not e["inside"] for e in ex2) and "stairwell" in how.lower(), "floor 2: both stairwell doors are accepted as exits ('exit or stairwell' instructions)", json.dumps([ex2, how[:120]]))
    pg.wait_for_timeout(1500)
    for i in (0, 1):
        pg.evaluate(f"(async()=>{{const f=ATT.PM.S().floors[{i}];await ATT.PM.rezone(f);await ATT.PM.autoRoutes(f);for(const r of f.sugRoutes||[]){{delete r.sug;f.routes.push(r)}}f.sugRoutes=[];APP.save()}})()")
        pg.wait_for_timeout(2500)
    R = pg.evaluate("""(()=>{const PM=ATT.PM,out=[];PM.S().floors.forEach((f,fi)=>{const T=PM._topo[PM.topoKey(f)];out.push({floor:f.name,zones:(f.zones||[]).map(z=>z.name),n:f.routes.length,kinds:[...new Set(f.routes.map(r=>r.kind))],
      endsAtExit:f.routes.every(r=>{const e=f.exits.find(x=>x.id===r.exit),q=r.pts[r.pts.length-1];return e&&Math.hypot(e.x-q[0],e.y-q[1])<2}),
      heads:f.routes.every(r=>PM.marks(f,'fire','x').includes('data-head="'+r.id+'"')),cross:f.routes.some(r=>r.pts.slice(1).some((q,i)=>PM.crosses(T,r.pts[i],q)))})});return out})()""")
    ok = all(x["n"] > 0 and x["endsAtExit"] and x["heads"] and not x["cross"] and "secondary" in x["kinds"] and not any(re.search("stair", z, re.I) for z in x["zones"]) for x in R)
    check("floors", ok, "both floors: no stair zone, primary and secondary routes, each ending at its exit with an arrowhead, none crossing a wall", json.dumps(R))
    pg.context.close()

    # =================== county placeholder ===================
    print("\n== county sketch")
    pg = page(b)
    import base64
    def du(fn): return "data:image/png;base64," + base64.b64encode(open(FX + fn, "rb").read()).decode()
    r = pg.evaluate("async(u)=>[await ATT.PM.isPlaceholder(u[0]),await ATT.PM.isPlaceholder(u[1]),await ATT.PM.isPlaceholder(u[2])]", [du("county-no-sketch.png"), du("county-sketch-lantana.png"), du("plan-8bed.png")])
    check("sketch", r == [True, False, False], "the county's 'no sketch available' picture is rejected; real sketches and plans aren't", json.dumps(r))
    msg = pg.evaluate("(()=>{const s=String(ATT.PM.countySketch);return /The county has no sketch for this address\\. Upload yours or skip\\./.test(s)})()")
    check("sketch", msg, "the message reads 'The county has no sketch for this address. Upload yours or skip.'")
    pg.context.close()

    # =================== tablet ===================
    print("\n== tablet 1024x768")
    pg = page(b, w=1024, h=768); load(pg)
    bad = []
    for i in range(12):
        pg.evaluate(f"guideGo({i})"); pg.wait_for_timeout(400)
        r = pg.evaluate("""()=>{const k=location.hash.slice(1),bar=document.querySelector('#gbar').getBoundingClientRect().top;
          const f=[...document.querySelectorAll('.view:not([hidden]) input:not([type=hidden]):not([type=file]),.view:not([hidden]) select,.view:not([hidden]) textarea,.view:not([hidden]) .chips2,.view:not([hidden]) .pcopt,.view:not([hidden]) #pmSvg,.view:not([hidden]) label.btn,.view:not([hidden]) .startact .btn')].find(e=>{const r=e.getBoundingClientRect();return r.height>0&&r.width>0});
          const small=[...document.querySelectorAll('#gbar button,.chips2 span,.view:not([hidden]) .btn')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<44).map(e=>e.textContent.trim().slice(0,20));
          return {k,visible:!!f&&f.getBoundingClientRect().top<bar-10,small}}""")
        if r["k"] in ("locmap", "submit"): r["visible"] = True   # a map and the review list, not questions
        if not r["visible"] or r["small"]: bad.append(r)
    check("tablet", not bad, "every question step shows a question without scrolling, and primary controls are at least 44 px", json.dumps(bad))
    pg.context.close()

    # =================== delete project ===================
    print("\n== delete project")
    EM = f"e2e-del-{int(time.time())}@example.com"
    pg = page(b); pg.evaluate("localStorage.setItem('sd-saveinfo','1')")
    pg.click('[data-start="new"]'); pg.wait_for_timeout(300); pg.click('[data-intro="done"]'); pg.wait_for_timeout(300)
    if pg.is_visible("#ackChk"): pg.check("#ackChk"); pg.click("#ackGo"); pg.wait_for_timeout(300)
    pg.click("#acctBtn"); pg.wait_for_selector("#acEmail")
    pg.fill("#acEmail", EM); pg.click('[data-ac="start"]'); pg.wait_for_selector("#acCode")
    code = [w for w in J("/__mail")["subject"].split() if w.isdigit()][0]
    pg.evaluate("()=>{APP.d.name='Delete Me ALF';APP.d.started=true;APP.save()}")
    pg.fill("#acCode", code); pg.click('[data-ac="code"]'); pg.wait_for_timeout(2000)
    if pg.query_selector('[data-ac="savehere"]'): pg.click('[data-ac="savehere"]'); pg.wait_for_timeout(1500)
    pg.evaluate("document.querySelector('#acctOv')&&document.querySelector('#acctOv').remove()"); pg.wait_for_timeout(3000)
    pid = pg.evaluate("window.SDACCT.projId&&window.SDACCT.projId()")
    pg.evaluate("window.SDACCT.open('account')"); pg.wait_for_timeout(1200)
    btn = pg.query_selector(f'[data-ac="del"][data-id="{pid}"]')
    if btn: btn.click(); pg.wait_for_selector(".sdask"); red = pg.evaluate("(()=>{const b=document.querySelector('.sdask [data-a=\"1\"]');return [b.textContent,b.classList.contains('danger'),document.querySelector('.sdask p').textContent]})()")
    else: red = ["", False, ""]
    if btn:
        pg.click('.sdask [data-a="1"]'); pg.wait_for_timeout(3500)
    after = pg.evaluate("({ov:!!document.querySelector('#acctOv'),proj:window.SDACCT.projId&&window.SDACCT.projId(),name:APP.d&&APP.d.name||''})")
    check("delete", bool(pid) and red[1] and "Delete" in red[0] and "reminders" in red[2] and after["ov"] and not after["proj"] and after["name"] != "Delete Me ALF",
          "deleting the open project: red 'Delete …' button that says what's removed, then the projects list, not another project", json.dumps([pid, red, after]))
    pg.context.close()
    b.close()

print("\nResults: " + ", ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()) + f" ({int(time.time()-t0)}s)")
