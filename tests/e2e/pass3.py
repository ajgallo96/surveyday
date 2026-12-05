"""FIX PASS 3 regressions (run with tests/e2e/devserver.mjs up):  python3 tests/e2e/pass3.py

Suites:
  boxes    "Review them" and every "Go there" highlight the item they name (the box contains that field)
  outage   the AI provider failing never blocks a plan: 100% with 0 needed, "couldn't run" message, no spinner
"""
import json, os, re, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
exec(open(os.path.join(os.path.dirname(__file__), "guided.py")).read().split("with sync_playwright() as p:")[0].split('RES = {}')[0])
RES = {}


def check(suite, ok, what, detail=""):
    RES.setdefault(suite, [0, 0])[0 if ok else 1] += 1
    print(("  PASS " if ok else "  FAIL ") + f"[{suite}] {what}" + (f"  [{detail}]" if detail and not ok else ""))


G = open(os.path.join(os.path.dirname(__file__), "guided.py")).read().split("with sync_playwright() as p:")[0]
exec(G[G.index("def page("):G.index("def prog(")])

# what a highlight box must contain for a list item to count as "landing on it"
TARGET = """(go)=>{if(!go)return null;if(go.startsWith('ans:')){const n=go.slice(4);return [...document.querySelectorAll('#items .num')].find(x=>x.textContent.trim()===n)||null}
 if(go.startsWith('up:'))return document.querySelector(`.view:not([hidden]) [data-upt="${go.slice(3)}"]`);
 if(go.startsWith('route:'))return document.querySelector(`.view:not([hidden]) [data-open="route${go.slice(6)}"]`);
 if(/^(maps|floor)/.test(go))return document.querySelector('.view:not([hidden]) .pmcheck,.view:not([hidden]) .pmchoose');
 return document.getElementById('f-'+go)||document.getElementById('r-'+go)}"""


def landed(pg, go):
    pg.wait_for_timeout(650)
    return pg.evaluate("""go=>{const T=(%s)(go),H=[...document.querySelectorAll('.hlf')];return {n:H.length,ok:!!T&&H.some(h=>h.contains(T)||T.contains(h)),box:H.map(h=>h.innerText.slice(0,80)).join(' | ')}}""" % TARGET, go)


def boxes(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(800)
    # make some plan items needed and some worth fixing, then add a reviewer finding
    pg.evaluate("""()=>{APP.d.relocMin='';APP.d.fuelHrs='';APP.d.water='';APP.d.aiReview={at:Date.now(),secs:{},cnt:{stop:0,fix:1},findings:[{n:'3.6.2',level:'fix',issue:'Say who calls families.',sec:-1}]};APP.save();APP.go('submit')}""")
    pg.wait_for_timeout(900)
    SM = pg.evaluate("({need:window.__sendModel.need,worth:window.__sendModel.worth,nl:window.__sendModel.needList,wl:window.__sendModel.worthList})")
    check("boxes", SM["need"] == len(SM["nl"]), f"the needed list has exactly the {SM['need']} items the count adds up", json.dumps(SM["nl"])[:300])
    check("boxes", SM["worth"] == len(SM["wl"]), f"the worth-fixing list has exactly the {SM['worth']} items the count adds up", json.dumps(SM["wl"])[:300])
    shown = pg.evaluate("document.querySelectorAll('#needList li').length")
    check("boxes", shown == SM["need"], "Check your plan lists every needed item on the page", str(shown))
    first = SM["nl"][0]["go"]
    pg.click("#reviewFirst")
    r = landed(pg, first)
    check("boxes", r["ok"], f"'Review them' highlights the first needed item ({first}), not something else", json.dumps(r))
    # every item in both lists lands on its own field
    for L, name in ((SM["nl"], "needed"), (SM["wl"], "worth fixing")):
        for x in L:
            if x.get("open"):
                continue
            pg.evaluate("()=>{document.querySelectorAll('.hlf').forEach(e=>e.classList.remove('hlf'));APP.go('submit')}"); pg.wait_for_timeout(300)
            pg.evaluate("g=>goField(g)", x["go"])
            r = landed(pg, x["go"])
            check("boxes", r["ok"], f"Go there for a {name} item lands on {x['go']}", json.dumps(r))
    # route findings highlight the route line, not the street address
    pg.evaluate("()=>{document.querySelectorAll('.hlf').forEach(e=>e.classList.remove('hlf'));goField('route:1')}")
    r = landed(pg, "route:1")
    check("boxes", r["ok"] and "Street address" not in r["box"], "a route finding highlights that host's route line", json.dumps(r))
    pg.close()


def outage(b):
    fails = {"n": 0}

    def route(r):
        u = r.request.url
        if "/api/ai" in u:
            fails["n"] += 1
            return r.fulfill(status=502, content_type="application/json", body=json.dumps({"error": "AI service error; try again.", "kind": "billing", "upstream": "400 invalid_request_error: Your credit balance is too low to access the Anthropic API."}))
        return r.continue_() if u.startswith(U) else r.abort()
    pg = page(b, route=route)
    pg.evaluate("Object.defineProperty(window.SDACCT,'admin',{get:()=>true})")
    pg.evaluate("window.SDTEST.load('manual')"); pg.wait_for_timeout(800)
    pg.evaluate("APP.d.aiReview=null;APP.save()")
    pg.evaluate("APP.rev.run()"); pg.wait_for_function("()=>APP.rev.state()!=='running'", timeout=30000)
    pg.evaluate("APP.go('submit')"); pg.wait_for_timeout(900)
    txt = pg.evaluate("document.querySelector('#submitBody').innerText")
    check("outage", fails["n"] > 0, "the reviewer really tried and the provider failed", str(fails["n"]))
    check("outage", pg.evaluate("planProgress().pct") == 100, "a plan with nothing needed reaches 100% while the AI is down", str(pg.evaluate("planProgress().pct")))
    check("outage", "Nothing needed before you send" in txt, "Check your plan says nothing is needed", txt[:300])
    check("outage", "couldn't run right now. Your plan is still complete" in txt, "the 'couldn't run' message is shown", txt[:500])
    check("outage", "isn't available in this copy" not in txt, "never 'AI isn't available in this copy' on the live site")
    alert = pg.evaluate("JSON.stringify(window.__aiAlert||null)")
    check("outage", "credit balance" in alert, "a billing/credit error is recognised and kept for the admin alert", alert)
    pg.evaluate("import('/qa/qa.js')")
    pg.wait_for_function("()=>!!document.querySelector('#qaBtn')", timeout=15000)
    pg.wait_for_timeout(300)
    check("outage", "AI DOWN" in pg.evaluate("document.querySelector('#qaBtn').textContent"), "the QA button turns into an AI-down alert for the admin")
    pg.click("#qaBtn"); pg.wait_for_timeout(500)
    ban = pg.evaluate("(document.querySelector('#qaP .qaalert')||{}).innerText||''")
    check("outage", "credit balance" in ban and "Anthropic Console" in ban, "the QA panel shows the billing banner with the provider's text", ban[:300])
    # document reading falls back to typing with a clear message, no spinner left
    pg.click("#qaBtn")
    pg.evaluate("""async()=>{const S=window.SDTEST,FS=window.ATT.FILES;const f=new File([S.pdf('Emergency Environmental Control Plan',[APP.d.name,'Make: Generac  Model: RG022'])],'Outage EECP.pdf',{type:'application/pdf'});await FS.put('x_eecp',f);try{await S.read(f,'eecp')}catch(e){}APP.refresh()}""")
    pg.wait_for_timeout(1500)
    st = pg.evaluate("JSON.stringify(Object.values(APP.d._plan||{}).map(x=>({busy:x.busy,err:x.aiErr})))")
    spins = pg.evaluate("document.querySelectorAll('.view:not([hidden]) .spin').length")
    check("outage", "AI couldn't read it right now" in st and '"busy":true' not in st and spins == 0, "document reading falls back to the labeled details with a clear message, no spinner", st[:300] + f" spins={spins}")
    r = pg.evaluate("""async()=>{const PM=window.ATT.PM,img=new Image();img.src='/qa/fixtures/plan-L.png';await img.decode();try{await PM.readPlan({id:'outage',img},{auto:true})}catch(e){return 'threw '+e}return JSON.stringify({msg:PM.E.msg,reading:PM.E.reading,busy:PM.E.busy})}""")
    check("outage", "couldn't be read automatically" in r and '"reading":""' in r and '"busy":""' in r, "room reading falls back to naming rooms by hand with a clear message, no spinner", r)
    pg.close()


def county(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(600)
    C = lambda: pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na).map(c=>({lvl:c.lvl,cite:c.cite,cls:c.cls,t:c.t,k:c.k}))")
    def find(re_):
        import re as R
        return [c for c in C() if R.search(re_, c["t"], R.I)]
    # an agreement with no expiration lasts a year from signing; within 60 days of the planned submission it's NEEDED (county)
    pg.evaluate("()=>{const v=APP.d.vend.find(x=>x.role==='Pharmacy');v.date=new Date(Date.now()-320*864e5).toISOString().slice(0,10);v.exp='';APP.save();APP.refresh()}")
    f = find(r"Burns Road Pharmacy's agreement runs out on")
    check("county", f and all(c["lvl"] == "stop" and c["cite"] == "PBC-60" for c in f) and "assumed: one year from signing" in f[0]["t"], "an undated agreement signed 320 days ago is needed under the county's 60-day rule, citing the user guide", json.dumps(f))
    rule = pg.evaluate("(APP.radarItems?APP.radarItems():[]).filter(x=>/Burns Road Pharmacy/.test(x.label)).map(x=>x.rule).join('|')") if pg.evaluate("!!APP.radarItems") else pg.evaluate("radarItems().filter(x=>/Burns Road Pharmacy/.test(x.label)).map(x=>x.rule).join('|')")
    check("county", "assumed to expire" in rule, "Dates shows when an agreement with no expiration is assumed to expire", rule)
    # receiving facilities of different license types
    pg.evaluate("()=>{APP.d.host2Type='Nursing home';APP.save();APP.refresh()}")
    f = find(r"same license type as you")
    check("county", f and f[0]["lvl"] == "stop" and f[0]["cite"] == "PBC-mutual", "two receiving facilities of different license types are needed (county, same license type)", json.dumps(f))
    pg.evaluate("()=>{APP.d.host2Type='';APP.save();APP.refresh()}")
    # lessons learned on renewal
    pg.evaluate("()=>{APP.d.llOk='';APP.save();APP.refresh()}")
    f = find(r"lessons learned")
    check("county", any(c["lvl"] == "stop" and c["cite"] == "PBC-lessons" for c in f), "on renewal, past history and lessons learned are needed until reviewed (county)", json.dumps(f))
    pg.evaluate("()=>{APP.d.llOk='Yes';APP.save();APP.refresh()}")
    # vertical succession: one person can't be both incident commander and alternate
    pg.evaluate(r"()=>{const t=APP.d.team,ic=t.find(p=>/administrator\)/.test(p.role)),al=t.find(p=>/^Alternate/.test(p.role));window.__alt=al.name;al.name=ic.name;APP.save();APP.refresh()}")
    f = find(r"vertical succession")
    check("county", f and f[0]["lvl"] == "stop" and f[0]["cite"] == "PBC-chain", "the same person as incident commander and alternate breaks the vertical succession (county)", json.dumps(f))
    pg.evaluate("()=>{const al=APP.d.team.find(p=>/^Alternate/.test(p.role));al.name=window.__alt;APP.save();APP.refresh()}")
    # works on site, names this facility: site policy, never needed
    pg.evaluate("()=>{APP.d.team[0].onsite='No';APP.d.host1Ok='No';APP.save();APP.refresh()}")
    f = find(r"work at the facility|names this facility|this facility's name and address")
    check("county", f and all(c["lvl"] == "fix" and c["cls"] == "S" and c["t"].startswith("Recommended:") for c in f), "'works at the facility' and 'names this facility' are Recommended (site policy), not needed", json.dumps(f))
    pg.evaluate("()=>{APP.d.team[0].onsite='Yes';APP.d.host1Ok='Yes';APP.d.days=2;APP.save();APP.refresh()}")
    f = find(r"3 days of food")
    check("county", f and f[0]["lvl"] == "stop" and f[0]["cite"] == "F-3.3.2", "fewer than 3 days of food and water is needed under Form 3.3.2 (regulation)", json.dumps(f))
    pg.evaluate("()=>{APP.d.days=7;APP.save();APP.refresh()}")
    # every needed item cites a regulation or the county; no site policy is ever needed; every county item cites the user guide or the county page
    allc = pg.evaluate("APP.checks().map(c=>({lvl:c.lvl,cls:c.cls,cite:c.cite}))")
    regs = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "qa", "regulations.json")))
    src = {x["id"]: x for x in regs["items"]}
    bad = [c for c in allc if c["lvl"] == "stop" and c["cls"] not in ("R", "C")]
    check("county", not bad, "no site-policy item is ever needed", json.dumps(bad[:3]))
    cty = [x for x in regs["items"] if x["class"] == "COUNTY"]
    GOV = ("pbc.gov", "pbcgov.org", "miamidade.gov", "leegov.com", "santarosa.fl.gov", "myokaloosa.gov", "pinellas.gov", "ocfl.net")
    srcbad = [x["id"] for x in cty if not any(g in x["source"].lower() for g in GOV) or not x["source"].startswith("https://")]
    pfx = [x["id"] for x in cty if x["id"].startswith("PBC-") and not any(g in x["source"].lower() for g in ("pbc.gov", "pbcgov.org"))]
    check("county", not srcbad and not pfx and any("User Guide" in x["citation"] for x in cty), "every county item in regulations.json cites that county's own government page (Palm Beach items a Palm Beach source)", json.dumps(srcbad + pfx))
    # signed agreements need their file here or "I'll attach it in the county portal" (county)
    pg.evaluate("()=>{const d=APP.d;for(const id of Object.keys(d.upSkip||{}))if(id.startsWith('x_sg_'))delete d.upSkip[id];APP.save();APP.refresh();APP.go('submit')}"); pg.wait_for_timeout(700)
    nl = pg.evaluate("window.__sendModel.needList")
    ups = [x for x in nl if x.get("go", "").startswith("up:x_sg_")]
    check("county", ups and all("PBC" in x.get("cite", "") or "Healthcare CEMP" in x.get("cite", "") for x in ups) and "attach it in the county portal" in ups[0]["t"], "each signed agreement needs its file or “I'll attach it in the county portal” (county)", json.dumps(nl[:3]))
    sk = pg.evaluate("document.querySelectorAll('.view:not([hidden]) [data-upskip]').length")
    pg.evaluate("()=>{document.querySelector('.view:not([hidden]) [data-upskip^=\"x_sg_\"]').click()}"); pg.wait_for_timeout(500)
    nl2 = pg.evaluate("window.__sendModel.needList.length")
    check("county", sk > 0 and nl2 == len(nl) - 1, "choosing “I'll attach it in the county portal” answers that item (uploading here stays optional)", f"{sk} buttons, {len(nl)} → {nl2}")
    pg.close()


def text225(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(600)
    for hwy in ["I-95, 1.6 mi east", "I-95 1.60 mi east", "I-95, 1.6"]:
        pg.evaluate("h=>{APP.d.hwy=h;APP.save();APP.refresh()}", hwy)
        t = pg.evaluate("(answers().flatMap(s=>s[1]).find(x=>x[0]==='2.2.5')||[])[2]||''")
        lines = [l for l in t.split("\n") if re.match(r"^\d+\. ", l)]
        import re as R
        ok = all(R.match(r"^\d+\. .+, \d+\.\d miles (north|south|east|west|\[needs: direction\])$", l) for l in lines)
        check("text225", ok and "I-95, 1.6" not in [l.split(". ", 1)[1] for l in lines], f"every 2.2.5 entry reads '[name], n.n miles [direction]' (hwy typed as “{hwy}”)", "\n".join(lines))
    check("text225", "[needs: direction]" in t, "a typed entry with no direction asks for it instead of printing “I-95, 1.6”", t[:400])
    pg.close()


def mapsprint(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(600)
    # not receiving: the drawn maps are optional, so Mark up never holds Continue back
    pg.evaluate("()=>{APP.d.receive='No';APP.save();APP.refresh()}")
    pg.evaluate("()=>{const P=window.ATT.PM;P.S().floors.forEach(f=>{f.zones=[];f.routes=[]});go('markup')}"); pg.wait_for_timeout(900)
    r = pg.evaluate("({blocked:!!document.querySelector('#gbar [data-gmove=\"1\"][data-blocked]'),opt:(document.querySelector('#gOptional')||{}).textContent||'',done:window.ATT.PM.markDone()})")
    check("maps", not r["blocked"] and (r["done"] or r["opt"] == "Optional"), "Mark up's Continue is never blocked when the drawn maps are optional, and says Optional", json.dumps(r))
    n = pg.evaluate("window.ATT.PM.pageCount()"); fl = pg.evaluate("window.ATT.PM.S().floors.filter(f=>f.img).length"); m = pg.evaluate("window.ATT.PM.MAPS_ON().length")
    lab = pg.evaluate("(document.querySelector('[data-pmk=\"pdfall\"]')||{}).textContent||''")
    check("maps", n == fl * m and (str(n) in lab or ["no","one","two","three","four","five","six","seven","eight","nine","ten","eleven","twelve"][n] in lab), f"'Download all' counts every page ({m} maps × {fl} floors = {n})", lab)
    # the location map is needed for the building on the street map; entrance, road and parking are recommended
    pg.evaluate("()=>{const L=APP.d.att.locmap;window.__pins=L.pins;L.pins=L.pins.filter(p=>p.k==='building');APP.save();APP.refresh()}")
    rd = pg.evaluate("window.ATT.items().find(x=>x.id==='locmap').ready")
    f = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&/entrance, access road and parking/.test(c.t)).map(c=>[c.lvl,c.cls,c.t])")
    check("maps", rd and f and f[0][0] == "fix" and f[0][1] == "S", "the location map is ready with the building on the street map; entrance, road and parking markers are Recommended", json.dumps([rd, f]))
    pg.evaluate("()=>{APP.d.att.locmap.pins=window.__pins;APP.save();APP.refresh()}")
    # print & sign names who actually signs
    for kind, want, wantNot in [("staff", "staff vehicle agreement", "transportation contract"), ("fac", "facility-owned vehicles need no agreement", "transportation contract"), ("co", "transportation contract", "staff vehicle agreement")]:
        pg.evaluate("""k=>{const src={co:'Contracted company',staff:'Staff-owned (personal vehicle)',fac:'Facility-owned'}[k];APP.d.tveh=[{src,vy:'2021',vm:'Van',seats:'16',owner:k==='staff'?'Morgan Diaz':k==='co'?'Sunshine Medical Transport':''}];APP.d.transName=k==='co'?'Sunshine Medical Transport':'';APP.save();APP.refresh();APP.go('submit')}""", kind)
        pg.wait_for_timeout(500)
        t = pg.evaluate("(document.querySelector('.psign')||{}).innerText||''")
        check("print", want.lower() in t.lower() and wantNot.lower() not in t.lower(), f"Print & sign lists the signers for {kind} vehicles", t[:400])
    pg.close()


def routes(b):
    """Form 3.5.2.2–3.5.2.3: each host's routes are built to that host's own geocoded address, and checked."""
    PTS = {"1200 seagrape way": (-80.1046, 26.7461), "2240 w woolbright rd": (-80.0921, 26.5262)}
    WRONG = {"on": False}
    def rt(r):
        u = r.request.url
        if "findAddressCandidates" in u:
            import urllib.parse as P
            q = P.unquote_plus(re.search(r"SingleLine=([^&]*)", u).group(1)); k = q.split(",")[0].strip().lower(); x, y = PTS.get(k, (-80.0896, 26.8337))
            return r.fulfill(status=200, content_type="application/json", body=json.dumps({"candidates": [{"address": q, "score": 100, "location": {"x": x, "y": y}, "attributes": {"Postal": (re.search(r"\b(\d{5})\b", q) or [None, ""])[1] if re.search(r"\b(\d{5})\b", q) else "", "City": (q.split(",")[1].strip() if "," in q else ""), "Addr_type": "PointAddress"}}]}))
        if "router.project-osrm.org" in u:
            pts = [list(map(float, p.split(","))) for p in re.search(r"driving/([^?]+)", u).group(1).split(";")]
            a, bb = pts[0], pts[-1]
            if WRONG["on"]: bb = [bb[0] + 0.03, bb[1] + 0.03]   # a routing answer that stops 2+ miles short
            line = ((bb[0] - a[0]) * 61.8) ** 2 + ((bb[1] - a[1]) * 69) ** 2
            mi = line ** 0.5
            dest = "Woolbright Rd" if pts[-1][1] < 26.6 else "Seagrape Way"
            def mk(k, via, off):
                steps = [{"name": n, "ref": "", "distance": mi * k * 1609 / len(via), "duration": 60, "maneuver": {"type": "turn" if i else "depart", "modifier": "left"}} for i, n in enumerate(via)] + [{"name": "", "ref": "", "distance": 0, "duration": 0, "maneuver": {"type": "arrive"}}]
                return {"distance": mi * k * 1609.34, "duration": mi * k * 90, "geometry": {"coordinates": [a, [(a[0] + bb[0]) / 2 + off, (a[1] + bb[1]) / 2], bb]}, "legs": [{"steps": steps}]}
            main = "I-95 S" if mi > 8 else "Military Trail"
            return r.fulfill(status=200, content_type="application/json", body=json.dumps({"code": "Ok", "routes": [mk(1.25, ["Burns Rd", main, dest], 0.004), mk(1.5, ["Burns Rd", "Jog Rd" if mi > 8 else "Haverhill Rd", dest], -0.03)]}))
        if "/api/ai" in u:
            return r.fulfill(status=200, content_type="application/json", body=json.dumps({"json": {"findings": []}}))
        return r.continue_() if u.startswith(U) else r.abort()
    pg = page(b, route=rt); load(pg, "manual"); pg.wait_for_timeout(600)
    pg.evaluate("()=>{const d=APP.d;for(const k of ['route1','route2','route3','route4'])d[k]='';d._rt={};d.att.route1={};d.att.route2={};APP.save()}")
    out = pg.evaluate("window.ATT.buildRoutes()"); pg.wait_for_timeout(800); print("    build:", json.dumps(out)[:300])
    R = pg.evaluate("({r1:APP.d.route1,r3:APP.d.route3,a1:APP.d.att.route1,a2:APP.d.att.route2})")
    check("routes", R["r1"] != R["r3"] and "Seagrape Way" in R["r1"] and "Woolbright Rd" in R["r3"], "two hosts get two different routes, each ending on its own host's street", json.dumps([R["r1"], R["r3"]]))
    check("routes", R["a1"].get("end1", 9) <= 0.2 and R["a2"].get("end1", 9) <= 0.2 and R["a2"]["b"]["lat"] < 26.6, "each route ends within 0.2 mi of its host's own geocode", json.dumps([R["a1"].get("end1"), R["a2"].get("end1"), R["a2"].get("b")]))
    f = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&/route/i.test(c.t)&&c.lvl==='stop').map(c=>c.t)")
    check("routes", not f, "correct routes raise nothing", json.dumps(f))
    t = pg.evaluate("(answers().flatMap(s=>s[1]).find(x=>x[0]==='3.5.2.3')||[])[2]||''")
    check("routes", "avoids the primary route's main roads" in t, "3.5.2.3 says the alternates avoid the primary's roads only when that check passes", t[:300])
    WRONG["on"] = True
    pg.evaluate("window.ATT.buildRoutes()"); pg.wait_for_timeout(800)
    f = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&/mi from its address/.test(c.t)).map(c=>[c.lvl,c.cite,c.t])")
    check("routes", f and f[0][0] == "stop", "a route that doesn't end at its host is needed (rebuild it)", json.dumps(f))
    # an alternate that shares the primary's road: the "avoid" sentence goes away and the finding is needed
    WRONG["on"] = False
    pg.evaluate("()=>{APP.d.route2='Burns Rd → Military Trail → Seagrape Way (9.0 mi, about 20 min)';APP.d.route1='Burns Rd → Military Trail → Seagrape Way (8.1 mi, about 18 min)';APP.save();APP.refresh()}")
    t = pg.evaluate("(answers().flatMap(s=>s[1]).find(x=>x[0]==='3.5.2.3')||[])[2]||''")
    f = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&/same road as the primary/.test(c.t)).map(c=>[c.lvl,c.cite])")
    check("routes", "avoids the primary route's main roads" not in t and f and f[0][0] == "stop", "when the alternate shares the primary's road, the plan doesn't claim it avoids it, and it's needed", json.dumps([t[-200:], f]))
    pg.evaluate("()=>{APP.d.route4='West on Burns Rd, south on Florida\\'s Turnpike, east on Boynton Beach Blvd, south on Congress Ave to Woolbright Rd';APP.save();APP.refresh()}")
    f = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&/barrier island/.test(c.t)).length")
    check("routes", f == 0, "Boynton Beach Blvd is a mainland road, not a barrier-island crossing")
    pg.close()


SUITES = {"boxes": boxes, "outage": outage, "county": county, "text225": text225, "maps": mapsprint, "routes": routes}
if __name__ == "__main__":
    want = sys.argv[1:] or list(SUITES)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME)
        for s in want:
            print(f"== {s}")
            try:
                SUITES[s](b)
            except Exception as e:
                check(s, False, "suite crashed", repr(e)[:300])
        b.close()
    tot = sum(v[0] for v in RES.values()), sum(v[1] for v in RES.values())
    print("\nResults: " + " ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()))
    sys.exit(1 if tot[1] else 0)
