"""FIX PASS 4 regressions (run with tests/e2e/devserver.mjs up):  python3 tests/e2e/pass4.py

Suites:
  onecount   Review & send's list = the model's list = the step panels' sum = the header; documents and files are cited items
  locmap     the location map is ready from the street map; markers are recommended; opening it changes no count
  lessons    renewal: lessons learned needed until an event is edited or "Reviewed for this year (no new events)"
  transport  a contracted card fills the transport agreement: no "Still blank"
  citations  1.7 / 1.9 / 5.6 + county fire procedure / 5.7; staff vehicle agreement labelled reviewer practice
  small      Print & sign full width; no "four maps"; site policy never says "must"; source lines in full
"""
import json, os, re, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(__file__)
G = open(os.path.join(HERE, "guided.py")).read().split("with sync_playwright() as p:")[0]
exec(G.split("RES = {}")[0])
exec(G[G.index("def page("):G.index("def prog(")])
RES = {}


def check(suite, ok, what, detail=""):
    RES.setdefault(suite, [0, 0])[0 if ok else 1] += 1
    print(("  PASS " if ok else "  FAIL ") + f"[{suite}] {what}" + (f"  [{str(detail)[:500]}]" if detail and not ok else ""))


def model(pg):
    return pg.evaluate("(()=>{const SM=APP.sendModel();return {need:SM.need,list:SM.needList.map(x=>({t:x.t,k:x.go||('doc:'+x.open),cls:x.cls,id:x.id})),pct:planProgress().pct}})()")


def onecount(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(600)
    # a plan with gaps of every kind: an answer, a document, a file
    pg.evaluate("""()=>{const d=APP.d;d.relocMin='';const v=d.vend.find(x=>x.role==='Pharmacy');v.addr='';for(const id of Object.keys(d.upSkip||{}))if(id.startsWith('x_sg_'))delete d.upSkip[id];APP.save();APP.refresh();APP.go('submit')}""")
    pg.wait_for_timeout(900)
    M = model(pg)
    page_l = pg.evaluate("[...document.querySelectorAll('#needList li')].map(li=>li.querySelector('span').childNodes[0].textContent.trim())")
    check("onecount", page_l == [x["t"].strip() for x in M["list"]] and len(page_l) == M["need"], f"Review & send lists exactly the model's {M['need']} needed items, in order", json.dumps([page_l, M["list"]])[:500])
    n = pg.evaluate("+((document.querySelector('.scheck b')||{}).textContent||'').replace(/\\D.*$/,'')||0")
    check("onecount", n == M["need"], f"the Review & send count ({n}) is the model's ({M['need']})")
    kinds = {x["k"].split(":")[0] for x in M["list"] if ":" in x["k"]}
    check("onecount", {"doc", "up"} <= kinds, "documents that aren't ready and files still needed are on the same list", json.dumps(sorted(kinds)))
    steps = pg.evaluate("(()=>{const SM=APP.sendModel(),c={};for(const x of SM.needList){const g=APP.stepOfKey(x.go||('doc:'+x.open));c[g]=(c[g]||0)+1}return c})()")
    check("onecount", sum(steps.values()) == M["need"] and all(0 <= int(g) <= 4 for g in steps), "the step panels add up to the needed count", json.dumps(steps))
    # each step's "This step" count is its share of the list
    bad = []
    for g in range(5):
        pg.evaluate("g=>guideGo(SCREENS?0:0)", g) if False else None
    sc = pg.evaluate("APP.qa.screens()")
    for g in range(5):
        i = next((x["i"] for x in sc if x["gi"] == g), None)
        if i is None: continue
        pg.evaluate("i=>{guideGo(i);APP.refresh()}", i); pg.wait_for_timeout(500); pg.evaluate("APP.refresh()"); pg.wait_for_timeout(300)
        t = pg.evaluate("(document.querySelector('#gaps .thisstep')||{}).textContent||''")
        m = re.search(r"(\d+) needed", t); shown = int(m.group(1)) if m else 0
        if shown != steps.get(str(g), 0): bad.append(f"step {g + 1}: shows {shown}, model {steps.get(str(g), 0)}")
    check("onecount", not bad, "each step panel shows its share of the one list", "; ".join(bad))
    unc = [x for x in M["list"] if x["cls"] not in ("R", "C", "AI")]
    check("onecount", not unc, "every needed item cites a regulation or the county", json.dumps(unc[:3]))
    # header, step bar and 100% agree; a finished plan ticks every step
    pg.evaluate("()=>{const d=APP.d;d.relocMin='8';const v=d.vend.find(x=>x.role==='Pharmacy');v.addr='12 Main St, Lake Park, FL 33403';d.upSkip=d.upSkip||{};for(const [id] of APP.myUploads())d.upSkip[id]=1;APP.save();APP.refresh()}"); pg.wait_for_timeout(500)
    r = pg.evaluate("(()=>{const n=APP.nScreens(),t=[...Array(n).keys()].map(i=>APP.screenDone(i));return {pct:planProgress().pct,need:APP.sendModel().need,ticks:t.filter(Boolean).length,n}})()")
    check("onecount", r["need"] == 0 and r["pct"] == 100 and r["ticks"] == r["n"], "nothing needed ⇔ 100% ⇔ every step ticked", json.dumps(r))
    # the evacuation log is never "not ready" for a destination it's written in during an event
    pg.evaluate("()=>{APP.d.host1='';APP.save();APP.refresh()}")
    lg = pg.evaluate("window.ATT.items().find(x=>x.id==='log')")
    check("onecount", not lg or lg["ready"], "the evacuation log isn't held back by a blank destination", json.dumps(lg))
    pg.close()


def locmap(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(600)
    pg.evaluate("()=>{APP.d.att.locmap={pins:[]};APP.save();APP.refresh()}")
    before = model(pg)
    rd = pg.evaluate("window.ATT.items().find(x=>x.id==='locmap').ready")
    check("locmap", rd and not any("Location map" in x["t"] for x in before["list"]), "the location map is ready from the street map with no markers placed", json.dumps(before["list"])[:300])
    w = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&/entrance, access road and parking/.test(c.t)).map(c=>[c.lvl,c.cls])")
    check("locmap", w and w[0] == ["fix", "S"], "entrance, access road and parking are Recommended (site policy)", json.dumps(w))
    pg.evaluate("window.ATT.WS.open('locmap')"); pg.wait_for_timeout(1500)
    after = model(pg)
    check("locmap", after["need"] == before["need"], f"opening the location map doesn't change the needed count ({before['need']} → {after['need']})")
    head = pg.evaluate("(document.querySelector('#wsMount')||document.body).innerText")
    pins = pg.evaluate("(APP.d.att.locmap.pins||[]).filter(p=>p.auto).map(p=>p.k)")
    claims = re.findall(r"Placed for you from public records: ([^.]*)\.", pg.evaluate("document.body.innerText"))
    ok = all(all(w in ("the building", "the main entrance", "the access road", "parking") for w in c.split(", ")) for c in claims)
    check("locmap", ok and ("entrance" not in " ".join(claims) or "entrance" in pins), "the map only says a marker was placed for you when it was", json.dumps([claims, pins]))
    pg.close()


def lessons(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(600)
    pg.evaluate("()=>{APP.d.mode='renew';APP.d.llOk='';APP.d.llEdited='';APP.save();APP.refresh()}")
    f = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&/lessons learned/.test(c.t)).map(c=>[c.lvl,c.cite])")
    check("lessons", f and f[0] == ["stop", "PBC-lessons"], "on renewal, lessons learned are needed until reviewed (county)", json.dumps(f))
    # editing an event clears it
    pg.evaluate("go('ll')") if False else None
    i = pg.evaluate("APP.qa.screens().find(s=>/history|lesson/i.test(s.t)||s.k==='d:Exercises and history')")
    pg.evaluate("()=>{const s=APP.qa.screens(),i=s.findIndex(x=>x.k.startsWith('d:')&&APP.qa.steps().find(st=>'d:'+st.t===x.k&&st.f.some(f=>f.id==='ll')));guideGo(i)}"); pg.wait_for_timeout(500)
    el = pg.query_selector("[data-r='ll'][data-c='action']")
    if el:
        el.fill("Added a tornado drill and a weather radio."); pg.wait_for_timeout(400)
    f2 = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&/lessons learned/.test(c.t)&&c.lvl==='stop').length")
    check("lessons", el is not None and f2 == 0 and pg.evaluate("!!APP.d.llEdited"), "editing an event this year satisfies it", json.dumps([el is not None, f2]))
    # or the dated confirmation
    pg.evaluate("()=>{APP.d.llEdited='';APP.save();APP.refresh()}")
    pg.evaluate("()=>APP.answer('llOk','Reviewed for this year (no new events)')"); pg.wait_for_timeout(300)
    f3 = pg.evaluate("({n:APP.checks().filter(c=>!c.ok&&!c.na&&/lessons learned/.test(c.t)&&c.lvl==='stop').length,dt:APP.d.llOkDate})")
    check("lessons", f3["n"] == 0 and re.match(r"^\d{4}-\d\d-\d\d$", f3["dt"] or ""), "“Reviewed for this year (no new events)” satisfies it and keeps its date", json.dumps(f3))
    pg.close()


def transport(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(600)
    pg.evaluate("""()=>{const d=APP.d;d.trans='Contracted transport company';d.transName='Sunshine Medical Transport';d.transAddr='100 Main St, Lake Park, FL 33403';d.transPh='561-555-0900';d.tveh=[{src:'Contracted company',vy:'2021',vm:'Ford Transit wheelchair van',plate:'QA0001',seats:'8',wc:'Yes',ins:'Progressive, expires June 21, 2027'},{src:'Contracted company',vy:'2021',vm:'Chevrolet Express van',plate:'QA0002',seats:'10',wc:'No',ins:'Progressive, expires June 21, 2027'}];APP.save();APP.refresh()}""")
    g = pg.evaluate("(()=>{const x=window.ATT.items().find(x=>x.id==='transport');return {ready:x&&x.ready}})()")
    pg.evaluate("window.ATT.WS.open('transport')"); pg.wait_for_timeout(1000)
    t = pg.evaluate("(document.querySelector('.wsum')||{}).innerText||''")
    check("transport", g["ready"] and "Still" not in t, "the transport agreement fills company, address, dispatch phone, seats and vehicles from the cards: no “Still blank”", t[:300])
    html = pg.evaluate("window.ATT.docHTML?window.ATT.docHTML('transport'):''")
    check("transport", all(w in html for w in ["Sunshine Medical Transport", "100 Main St", "561-555-0900", "Ford Transit", "Chevrolet Express"]) and "[add" not in html, "the agreement shows the company, its address and dispatch line, and each vehicle", "")
    pg.close()


def citations(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(600)
    pg.evaluate("()=>{const t=APP.d.team;const al=t.find(p=>/^Alternate/.test(p.role));al.email='';APP.d.dev='';APP.d.upSkip={};APP.save();APP.refresh()}")
    C = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na).map(c=>({t:c.t,cite:c.cite,cite2:c.cite2||'',cls:c.cls}))")
    a17 = [c for c in C if c["t"].startswith("1.7.")]
    a19 = [c for c in C if c["t"].startswith("1.9.")]
    check("cite", a17 and all(c["cite"] == "F-1.7" for c in a17), "alternate administrator fields cite Form 3180-5006, 1.7", json.dumps(a17[:2]))
    check("cite", a19 and all(c["cite"] == "F-1.9" for c in a19), "plan developer fields 1.9.1–1.9.4 cite Form 1.9", json.dumps(a19[:2]))
    fire = [c for c in C if "Fire safety plan" in c["t"] and c["t"].startswith("Add")]
    eecp = [c for c in C if "EECP" in c["t"] and c["t"].startswith("Add")]
    check("cite", fire and fire[0]["cite"] == "F-5.6" and fire[0]["cite2"] == "PBC-fire" and fire[0]["cls"] == "R", "the fire plan file cites Form 5.6 (regulation) with PBC Fire Rescue's procedure as the county citation", json.dumps(fire))
    check("cite", eecp and eecp[0]["cite"] == "F-5.7" and eecp[0]["cls"] == "R", "the EECP file cites Form 5.7 (regulation)", json.dumps(eecp))
    regs0 = {x["id"]: x for x in json.load(open(os.path.join(HERE, "..", "..", "qa", "regulations.json")))["items"]}
    sv = regs0["PBC-staffveh"]; lab = sv["citation"] + "|" + {"COUNTY": "C"}.get(sv["class"], sv["class"])
    pg.evaluate("()=>{APP.d.tveh=[{src:'Staff-owned (personal vehicle)',vm:'Odyssey',seats:'6',owner:'Morgan Diaz'}];APP.save();APP.refresh()}")
    sva = pg.evaluate("APP.checks().filter(c=>!c.ok&&!c.na&&/staff vehicle agreement/.test(c.t)).map(c=>[c.lvl,c.cite])")
    check("cite", "reviewer practice (no published document)" in lab and lab.endswith("|C") and sva and sva[0] == ["stop", "PBC-staffveh"], "the staff vehicle agreement is county reviewer practice (no published document), and stays needed", json.dumps([lab, sva]))
    regs = json.load(open(os.path.join(HERE, "..", "..", "qa", "regulations.json")))
    ids = {x["id"] for x in regs["items"]}
    check("cite", {"F-1.7", "F-1.9"} <= ids, "regulations.json has Form 1.7 and 1.9")
    pg.close()


def small(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(600)
    pg.evaluate("APP.go('submit')"); pg.wait_for_timeout(700)
    w = pg.evaluate("[...document.querySelectorAll('.sflow>.sstep>.sbody')].map(e=>Math.round(e.getBoundingClientRect().width))")
    par = pg.evaluate("[...document.querySelectorAll('#submitBody .sstep')].every(e=>e.parentElement.classList.contains('sflow'))")
    check("small", w and min(w) > 600 and par, "every Review & send section (Print & sign included) uses the full width", json.dumps(w))
    bad = []
    for v in ["floor", "markup", "home", "start"]:
        pg.evaluate(f"go('{v}')"); pg.wait_for_timeout(500)
        t = pg.evaluate("document.querySelector('.view:not([hidden])').innerText")
        if re.search(r"\bfour (CEMP )?maps\b|all four maps", t, re.I): bad.append(v)
    check("small", not bad, "no “four maps” copy: map counts follow the plan", json.dumps(bad))
    S = pg.evaluate("APP.checks().filter(c=>c.cls==='S').map(c=>c.t)")
    pg.evaluate("()=>{APP.d.team[0].onsite='No';APP.d.host1Ok='No';APP.d.vend[0].ok='No';APP.save();APP.refresh()}")
    S += pg.evaluate("APP.checks().filter(c=>c.cls==='S'&&!c.ok).map(c=>c.t)")
    m = [t for t in S if re.search(r"\bmust\b", t)]
    check("small", not m, "site policy never says “must”", json.dumps(m[:3]))
    pg.evaluate("()=>{APP.d.vend[0].dsrc='Gulfstream Generator Co   Signed: 01/15/2026   Expires: 01/15/2027   Contact: Dispatch 561-555-0410';APP.d.team[0].onsite='Yes';APP.save();go('vendors')}"); pg.wait_for_timeout(600)
    ds = pg.evaluate("(document.querySelector('.dsrc')||{}).textContent||''")
    check("small", "Contact: Dispatch 561-555-0410" in ds and "…" not in ds, "an imported date shows its whole source line", ds)
    pg.close()


SUITES = {"onecount": onecount, "locmap": locmap, "lessons": lessons, "transport": transport, "citations": citations, "small": small}
if __name__ == "__main__":
    want = sys.argv[1:] or list(SUITES)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME)
        for s in want:
            print(f"== {s}")
            try:
                SUITES[s](b)
            except Exception as e:
                check(s, False, "suite crashed", repr(e)[:400])
        b.close()
    print("\nResults: " + " ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()))
    sys.exit(1 if sum(v[1] for v in RES.values()) else 0)
