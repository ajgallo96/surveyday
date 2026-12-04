"""Acceptance tests for "one path, one Next button" and "bring your plan, we mark it up".
Run with the devserver up:   node tests/e2e/devserver.mjs &   python3 tests/e2e/overhaul.py
"""
import json, os, re, sys, time, glob, zlib
from playwright.sync_api import sync_playwright

U = os.environ.get("E2E_URL", "http://localhost:8787")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures") + "/"
OUT = "/tmp/overhaul"; os.makedirs(OUT, exist_ok=True)
RES = {}
ORDER = ["start", "facility", "residents", "team", "receiving", "vendors", "floor", "markup", "locmap", "power", "fire", "submit"]
OLD = re.compile(r"^Next: (Team|Residents|Power|Evacuation|Vendors|Training|Floor plan)")


def check(suite, ok, what, detail=""):
    RES.setdefault(suite, [0, 0])[0 if ok else 1] += 1
    print(("  PASS " if ok else "  FAIL ") + f"[{suite}] {what}" + (f"  [{str(detail)[:400]}]" if detail and not ok else ""))


def page(b, w=1300, h=900):
    ctx = b.new_context(viewport={"width": w, "height": h}, accept_downloads=True)
    pg = ctx.new_page(); pg._errs = []
    pg.on("pageerror", lambda e: pg._errs.append(str(e)))
    W = next((p for p in ["/tmp/srvroot/pdfjs/pdf.worker.mjs", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../node_modules/pdfjs-dist/build/pdf.worker.mjs")] if os.path.exists(p)), None)
    # the CDN's pdf.js worker isn't reachable in tests: serve the local one (without it PDFs are read on the page's own thread, slowly)
    pg.route("**/*", lambda r: r.fulfill(status=200, content_type="text/javascript", body=open(W).read()) if W and "pdf.worker" in r.request.url and not r.request.url.startswith(U) else r.continue_() if r.request.url.startswith(U) else r.abort())
    pg.add_init_script("import('/pdfjs/pdf.mjs').then(m=>{m.GlobalWorkerOptions.workerSrc='/pdfjs/pdf.worker.mjs';window.pdfjsLib=m}).catch(()=>{})")
    pg.goto(U + "/cemp/")
    pg.evaluate("(async()=>{try{const m=await import('/pdfjs/pdf.mjs');m.GlobalWorkerOptions.workerSrc='/pdfjs/pdf.worker.mjs';window.pdfjsLib=m}catch(e){}})()")
    pg.wait_for_timeout(500)
    return pg


def load(pg, mode="manual"):
    pg.evaluate("Object.defineProperty(window.SDACCT,'admin',{get:()=>true})")
    pg.evaluate("m=>window.SDTEST.load(m)", mode); pg.wait_for_timeout(900)


def fresh(pg):
    pg.click('[data-start="new"]'); pg.wait_for_timeout(300); pg.click('[data-intro="done"]'); pg.wait_for_timeout(300)
    if pg.is_visible("#ackChk"): pg.check("#ackChk"); pg.click("#ackGo"); pg.wait_for_timeout(300)


def hash_(pg): return pg.evaluate("location.hash.slice(1)")


PRIMARY = """(()=>{const g=getComputedStyle(document.documentElement).getPropertyValue('--g').trim();const probe=document.createElement('span');probe.style.color=g;document.body.appendChild(probe);const G=getComputedStyle(probe).color;probe.remove();
 return [...document.querySelectorAll('button.btn,label.btn,a.btn')].filter(e=>{if(!(e.offsetParent!==null||getComputedStyle(e).position==='fixed'))return false;if(e.closest('[hidden]'))return false;const r=e.getBoundingClientRect();if(!r.width||!r.height)return false;const cs=getComputedStyle(e);return cs.backgroundColor===G&&cs.visibility!=='hidden'}).map(e=>e.textContent.trim().slice(0,40))})()"""
OLDCTL = """[...document.querySelectorAll('[data-vtool],[data-gdir],[data-uptab],[data-vact],.gsteps,[data-gact],[data-upact]')].filter(e=>e.offsetParent!==null).length+[...document.querySelectorAll('main button,main label,main h3')].filter(e=>e.offsetParent!==null&&/^(Outside walls|Draw hallway|Add a room$|Doors and exits|Start drawing|Trace the outside walls)/.test(e.textContent.trim())).length"""


def progress_all(pg):
    """the same Plan progress number everywhere it shows on this screen"""
    return pg.evaluate("""(()=>{const n=t=>(String(t||'').match(/(\\d+)%/)||[])[1]||(/Let's start/.test(t||'')?'start':null);const o={header:n(document.querySelector('#tbReady')&&document.querySelector('#tbReady').innerText),stepper:n((document.querySelector('.gprog')||{}).innerText)};
     const p=document.querySelector('#pct');if(p&&p.offsetParent!==null)o.panel=n(p.innerText);return o})()""")


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None)
    t0 = time.time()

    # =================== NAVIGATION ===================
    print("\n== navigation: one path, one primary button")
    pg = page(b); load(pg)
    pg.evaluate("go('start')"); pg.wait_for_timeout(400)
    seen, bad1, badOld, badPar, badOldCtl = [], [], [], [], []
    for _ in range(20):
        h = hash_(pg); seen.append(h)
        pr = pg.evaluate(PRIMARY)
        if len(pr) != 1: bad1.append((h, pr))
        olds = pg.evaluate("[...document.querySelectorAll('button,a')].filter(e=>e.offsetParent!==null).map(e=>e.textContent.trim())")
        olds = [t for t in olds if OLD.match(t)]
        if olds: badOld.append((h, olds))
        pa = progress_all(pg)
        if len(set(v for v in pa.values() if v)) != 1: badPar.append((h, pa))
        if pg.evaluate(OLDCTL): badOldCtl.append(h)
        nx = pg.query_selector('#gbar .gright .btn[data-gmove="1"]:not([disabled])')
        if not nx: break
        nx.click(); pg.wait_for_timeout(450)
    check("nav", not bad1, "exactly 1 visible primary-styled button on every guided screen", json.dumps(bad1))
    check("nav", not badOld, "no old in-page 'Next: Team/Residents/Power/…' buttons anywhere", json.dumps(badOld))
    check("nav", seen == ORDER, "pressing only the bottom-bar primary button visits the 12 screens in order, no repeats, ending on Review & send", json.dumps(seen))
    back = [hash_(pg)]
    for _ in range(20):
        bk = pg.query_selector('#gbar [data-gmove="-1"]:not([disabled])')
        if not bk: break
        bk.click(); pg.wait_for_timeout(350); back.append(hash_(pg))
    check("nav", back == ORDER[::-1], "Back from Review & send is the exact reverse", json.dumps(back))
    check("nav", not badPar, "header, step bar and side panel show the same progress on every screen", json.dumps(badPar))
    check("floor", not badOldCtl, "old drawing editor controls are not reachable on any screen", json.dumps(badOldCtl))
    # browser back / forward follow the same list
    pg.evaluate("go('team')"); pg.wait_for_timeout(300); pg.click('#gbar .gright .btn[data-gmove="1"]'); pg.wait_for_timeout(300)
    pg.go_back(); pg.wait_for_timeout(500); b1 = hash_(pg); pg.go_forward(); pg.wait_for_timeout(500); f1 = hash_(pg)
    check("nav", b1 == "team" and f1 == "receiving", "browser Back/Forward move one screen along the same list", f"{b1} {f1}")
    # scroll position is remembered per screen
    pg.evaluate("go('residents')"); pg.wait_for_timeout(300); pg.evaluate("scrollTo(0,420)"); pg.wait_for_timeout(100)
    pg.click('#gbar .gright .btn[data-gmove="1"]'); pg.wait_for_timeout(300); pg.click('#gbar [data-gmove="-1"]'); pg.wait_for_timeout(400)
    y = pg.evaluate("scrollY")
    check("nav", abs(y - 420) < 30 or y == pg.evaluate("document.documentElement.scrollHeight-innerHeight"), f"each screen comes back where it was scrolled ({y})")
    # a step opens its first unfinished screen
    pg.evaluate("APP.d.vend=[];APP.d.fuelDist='';APP.refresh()"); pg.evaluate("go('start')"); pg.wait_for_timeout(300)
    pg.click('[data-gostep="1"]'); pg.wait_for_timeout(400)
    # with no vendors, Receiving (3.5.2.1 names the vendors) and Vendors are unfinished; Team is done
    check("nav", hash_(pg) in ("receiving", "vendors"), "clicking a step opens its first unfinished screen, never a finished one", hash_(pg))
    pg.evaluate("go('residents')"); pg.wait_for_timeout(300); pg.click('#gbar .gright .btn[data-gmove="1"]'); pg.wait_for_timeout(300)
    check("nav", hash_(pg) == "team", "Continue into a step lands on the next screen, not the step's first screen", hash_(pg))
    pg.context.close()

    # =================== DEEP LINKS ===================
    print("\n== Go there / Review them, with a way back")
    pg = page(b); load(pg)
    pg.evaluate("APP.d.ph='';APP.d.beds='';APP.refresh()")
    pg.evaluate("go('submit')"); pg.wait_for_timeout(600); pg.evaluate("scrollTo(0,260)"); pg.wait_for_timeout(150)
    y0 = pg.evaluate("scrollY"); k = pg.get_attribute("#submitBody [data-gofield]", "data-gofield")
    pg.click("#submitBody [data-gofield]"); pg.wait_for_timeout(700)
    st = pg.evaluate("""k=>{const el=document.getElementById('f-'+k),bx=el&&(el.closest('.f,.fgroup,.prow')||el),r=bx&&bx.getBoundingClientRect();return {view:location.hash,inView:!!r&&r.top>=0&&r.bottom<=innerHeight,hl:!!bx&&bx.classList.contains('hlf'),back:(document.querySelector('[data-gorigin]')||{}).textContent||''}}""", k)
    check("links", st["inView"] and st["hl"] and "Back to Review & send" in st["back"], f"'Review them' lands on the field ({k}), in view and highlighted, with '← Back to Review & send'", json.dumps(st))
    pg.click("[data-gorigin]"); pg.wait_for_timeout(600)
    check("links", hash_(pg) == "submit" and abs(pg.evaluate("scrollY") - y0) < 30, "'← Back to Review & send' returns at the same scroll position", f"{hash_(pg)} {pg.evaluate('scrollY')} vs {y0}")
    # every Go there in the side panel
    pg.evaluate("go('facility')"); pg.wait_for_timeout(500)
    gos = pg.evaluate("[...document.querySelectorAll('#gaps [data-go]')].map(e=>e.dataset.go)"); okg = []
    for g in gos[:6]:
        pg.evaluate("go('facility')"); pg.wait_for_timeout(300)
        pg.click(f'#gaps [data-go="{g}"]'); pg.wait_for_timeout(500)
        okg.append(pg.evaluate("""k=>{const el=document.getElementById(k==='cooled'&&!document.getElementById('f-cooled')?'pmCool':'f-'+k)||document.getElementById('r-'+k);const bx=el&&(el.closest('.f,.fgroup,.prow,label')||el),r=bx&&bx.getBoundingClientRect();return !!r&&r.top>=0&&r.bottom<=innerHeight&&bx.classList.contains('hlf')}""", g))
    check("links", gos and all(okg), f"every side-panel 'Go there →' lands on its field, in view and highlighted ({len(okg)})", json.dumps(list(zip(gos, okg))))
    # live progress: same number everywhere right after an edit
    pg.evaluate("go('facility')"); pg.wait_for_timeout(300); pg.fill("#f-ph", "561-555-0100"); pg.wait_for_timeout(400)
    pa = progress_all(pg); pg.evaluate("go('home')"); pg.wait_for_timeout(400)
    ov = pg.evaluate("(document.querySelector('#v-home .sechead .muted')||{}).innerText||''")
    check("progress", len(set(pa.values())) == 1 and (pa["header"] in ov), "after an edit, header, step bar, side panel and Overview show the same number", json.dumps([pa, ov]))
    steps = pg.evaluate("[...document.querySelectorAll('#v-home [data-gostep] b')].map(e=>e.textContent)")
    blank = pg.evaluate("[...document.querySelectorAll('#v-home .list .row')].filter(r=>!r.innerText.trim()).length")
    check("progress", steps == ["Your facility", "People & partners", "Building & maps", "Approvals & dates", "Review & send"] and not blank, "Overview lists the same 5 steps, with no blank row", json.dumps(steps))
    # Review & send: title, plain headings, one count
    pg.evaluate("go('submit')"); pg.wait_for_timeout(500)
    h1 = pg.inner_text("#v-submit h1"); hs = pg.evaluate("[...document.querySelectorAll('#submitBody .sbody>h2')].map(e=>e.textContent)")
    cnts = pg.evaluate("[...document.querySelectorAll('#v-submit *')].filter(e=>e.children.length===0&&/needed before you send/i.test(e.textContent)&&/\\d/.test(e.textContent)).map(e=>e.textContent)")
    check("review", h1 == "Review & send" and hs == ["Check your plan", "Print & sign", "Your files", "Send in the county portal", "Reminders"] and not pg.query_selector("#v-submit .snum"), "Review & send: title and plain section headings, no inner numbered steps", json.dumps([h1, hs]))
    check("review", len(cnts) == 1, "Review & send shows ONE 'needed before you send' count", json.dumps(cnts))
    # reviewer freshness: a finding about the generator disappears the moment the generator is entered
    pg.evaluate("""()=>{const S=APP.rev.answers(),i=S.findIndex(([h,its])=>its.some(x=>/generator/i.test(x[2]||''))),its=S[i][1];APP.d.aiReview={at:'2026-12-01',findings:[{n:its[0][0],level:'stop',issue:'Generator make, model and size are unspecified.',fix:'',sec:i,ah:APP.rev.hash(its[0][2])}],secs:Object.fromEntries(S.map(([h,x])=>[h,APP.rev.hash(x)])),fv:APP.rev.fv(),skipped:0};APP.refresh()}""")
    pg.evaluate("go('submit')"); pg.wait_for_timeout(400)
    before = pg.evaluate("APP.rev.open().stop"); shown = "unspecified" in pg.inner_text("#revSec")
    pg.evaluate("go('power')"); pg.wait_for_timeout(300); pg.fill("#f-genMake", "Kohler 30RCL, 30 kW"); pg.wait_for_timeout(300)
    pg.evaluate("go('submit')"); pg.wait_for_timeout(500)
    after = pg.evaluate("APP.rev.open().stop"); txt = pg.inner_text("#revSec")
    check("review", before == 1 and shown and after == 0 and "unspecified" not in txt and ("Checking your latest changes" in txt or "Couldn't finish checking" in txt) and "found nothing else" not in txt, "after editing the generator, the reviewer never reports it missing (re-checks, or says the check couldn't finish)", json.dumps([before, shown, after, txt[:200]]))
    pg.context.close()

    # =================== FLOOR PLAN: uploads ===================
    print("\n== floor plan: uploads")
    pg = page(b); fresh(pg); pg.evaluate("go('floor')"); pg.wait_for_timeout(500)
    G0 = "(()=>{const c=document.querySelector('#gbar .gright [data-gmove=\"1\"]:not(.gskip)');return {dis:c.getAttribute('aria-disabled')==='true',skip:!!document.querySelector('#gbar .gskip'),opt:!!document.querySelector('#gOptional')}})()"
    gate = pg.evaluate(G0)
    check("floor", not gate["dis"] and not gate["skip"] and gate["opt"], "3a, not receiving evacuees: the drawn maps are optional, so Continue is open and says Optional", json.dumps(gate))
    pg.evaluate("()=>{APP.d.receive='Yes';APP.save();APP.refresh()}"); pg.wait_for_timeout(300)
    gate = pg.evaluate(G0)
    check("floor", gate["dis"] and gate["skip"], "3a, receiving evacuees with nothing showing where they'll stay: Continue waits, with a quiet 'Skip for now'", json.dumps(gate))
    want = {"plan-photo.jpg": -6, "hand-sketch.jpg": 4}
    for fn in ["plan-photo.jpg", "hand-sketch.jpg"]:
        pg.set_input_files('#v-floor input[data-pmfile="plan"] >> nth=0', FX + fn); pg.wait_for_function("()=>!document.querySelector('#v-floor .pmbusy')", timeout=90000); pg.wait_for_timeout(400)
    # a 2-page PDF is rendered page by page; on a busy machine (all suites in parallel) that can take a few minutes
    pg.set_input_files('#v-floor input[data-pmfile="plan"] >> nth=0', FX + "plan-licensure.pdf"); pg.wait_for_selector("[data-pmpage]", timeout=240000)
    pg.click('[data-pmpage="2"]'); pg.wait_for_function("()=>ATT.PM.S().floors.length===3&&!document.querySelector('#v-floor .pmbusy')", timeout=240000); pg.wait_for_timeout(400)
    stats = pg.evaluate("""async()=>{const out=[];for(const f of ATT.PM.S().floors){const im=new Image();im.src=f.img;await im.decode();const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);const d=x.getImageData(0,0,c.width,c.height).data;let w=0,k=0,n=0;for(let i=0;i<d.length;i+=40){const v=(d[i]+d[i+1]+d[i+2])/3;n++;if(v>235)w++;else if(v<80)k++}
      out.push({src:f.src,a:f.T.a,iw:f.iw,ih:f.ih,white:w/n,dark:k/n,mid:1-(w+k)/n})}return out}""")
    for s in stats:
        exp = want.get(s["src"], 0)
        check("floor", abs(s["a"] - exp) <= 1 and s["iw"] > s["ih"] and s["white"] > .8 and s["mid"] < .08, f"{s['src']}: cleaned, upright base image (turned {s['a']}°, {s['iw']}×{s['ih']}, {s['white']:.0%} white paper, {s['mid']:.1%} grey)", json.dumps(s))
    for i in range(3):
        pg.evaluate(f"(()=>{{const u=ATT.PM.S().floors[{i}].img;const a=document.createElement('a');a.href=u;a.download='clean{i}.jpg';window.__u{i}=u}})()")
    import base64
    for i, u in enumerate(pg.evaluate("ATT.PM.S().floors.map(f=>f.img)")): open(f"{OUT}/cleaned-{i}.jpg", "wb").write(base64.b64decode(u.split(",")[1]))
    gate2 = pg.evaluate("document.querySelector('#gbar .gright .btn[data-gmove=\"1\"]').getAttribute('aria-disabled')!=='true'")
    check("floor", gate2, "3a: Continue is available once a plan is uploaded")
    pg.context.close()

    print("\n== floor plan: four finished maps")
    pg = page(b); fresh(pg); pg.evaluate("go('floor')"); pg.wait_for_timeout(500)
    pg.set_input_files('#v-floor input[data-pmfile="maps"]', [FX + f for f in ["fire-evacuation-map.png", "protected-cooled-space-map.png", "additional-residents-map.png", "family-sheltering-map.png"]])
    pg.wait_for_function("()=>!document.querySelector('#v-floor .pmbusy')", timeout=60000); pg.wait_for_timeout(500)
    st = pg.evaluate("({done:ATT.PM.mapsDone(),mode:ATT.PM.S().mode,ready:ATT.isMap?true:true,floorDoc:ATT.gaps().floor})")
    pg.click('#gbar .gright .btn[data-gmove="1"]'); pg.wait_for_timeout(500)
    check("floor", st["done"] and st["mode"] == "maps" and hash_(pg) == "locmap", "four tagged maps meet the maps requirement and Continue skips 3b to the location map", json.dumps([st, hash_(pg)]))
    pg.click('#gbar [data-gmove="-1"]'); pg.wait_for_timeout(400)
    check("floor", hash_(pg) == "floor", "Back from the location map steps over 3b too", hash_(pg))
    pg.context.close()

    # =================== FLOOR PLAN: mark up ===================
    print("\n== floor plan: mark up (taps on the plan)")
    pg = page(b); fresh(pg); pg.evaluate("go('floor')"); pg.wait_for_timeout(400)
    T0 = time.time()
    pg.set_input_files('#v-floor input[data-pmfile="plan"] >> nth=0', FX + "plan-licensure.pdf"); pg.wait_for_selector("[data-pmpage]", timeout=90000)
    pg.click('[data-pmpage="2"]'); pg.wait_for_function("()=>ATT.PM.S().floors.length===1&&!document.querySelector('#v-floor .pmbusy')", timeout=90000)
    pg.click('#gbar .gright .btn[data-gmove="1"]'); pg.wait_for_timeout(500)
    check("mark", hash_(pg) == "markup", "Continue goes from 3a to 3b")
    prim = pg.inner_text('#gbar .gright .btn[data-gmove="1"]')
    check("mark", prim.strip() == "Continue: Location map" and not pg.is_visible("#gbar .gskip") and pg.is_visible("#gOptional") and len(pg.evaluate(PRIMARY)) == 1, "3b: primary reads 'Continue: Location map' marked Optional (the drawn maps aren't required), never a second green button", prim)
    # the plan's coordinates: fractions of the cleaned picture
    fw, fh = pg.evaluate("[ATT.PM.S().floors[0].iw,ATT.PM.S().floors[0].ih]")
    def tap(fx, fy):
        pg.evaluate("(()=>{const b=document.querySelector('#pmBox'),r=b.getBoundingClientRect(),bar=document.querySelector('#gbar').getBoundingClientRect();if(r.top<0||r.bottom>bar.top)b.scrollIntoView({block:'start'})})()")
        xy = pg.evaluate("([x,y])=>{const sv=document.querySelector('#pmSvg'),m=sv.getScreenCTM(),p=new DOMPoint(x,y).matrixTransform(m);return [p.x,p.y]}", [fx * fw, fy * fh])
        pg.mouse.click(xy[0], xy[1]); pg.wait_for_timeout(120)
    def drag(a, b2, steps=12):
        pg.evaluate("document.querySelector('#pmBox').scrollIntoView({block:'start'})")
        A_ = pg.evaluate("([x,y])=>{const sv=document.querySelector('#pmSvg'),m=sv.getScreenCTM(),p=new DOMPoint(x,y).matrixTransform(m);return [p.x,p.y]}", [a[0] * fw, a[1] * fh])
        B_ = pg.evaluate("([x,y])=>{const sv=document.querySelector('#pmSvg'),m=sv.getScreenCTM(),p=new DOMPoint(x,y).matrixTransform(m);return [p.x,p.y]}", [b2[0] * fw, b2[1] * fh])
        pg.mouse.move(*A_); pg.mouse.down(); pg.mouse.move(*B_, steps=steps); pg.mouse.up(); pg.wait_for_timeout(150)
    # the cleaned page-2 plan: bedrooms across the top, hallway, living/dining/kitchen/bath/bedroom 7 below
    ex = [(0.03, 0.62), (0.97, 0.28), (0.45, 0.93), (0.55, 0.93)]
    pg.click('[data-pmtool="exits"]')
    for e in ex: tap(*e)
    nE = pg.evaluate("ATT.PM.S().floors[0].exits.length")
    check("mark", nE == 4, f"4 exits added by tapping ({nE})")
    pg.click('[data-pmtool="routes"]'); taps = []
    areas = [("Bedroom 1", (0.08, 0.2)), ("Living", (0.15, 0.6)), ("Kitchen", (0.62, 0.55))]
    hall_y = 0.33
    for name, (sx, sy) in areas:
        # primary: start, hallway, exit
        n = 0; tap(sx, sy); n += 1
        pg.fill("[data-pmtarea]", name)
        tap(sx, hall_y); n += 1
        e1 = ex[0] if sx < 0.4 else ex[1]
        tap(*e1); n += 1; taps.append(n)
        # secondary to a different exit
        n = 0; tap(sx, sy); n += 1
        pg.fill("[data-pmtarea]", name)
        kind = pg.get_attribute('[data-pmkind="secondary"]', "aria-pressed")
        tap(sx, hall_y); n += 1; tap(0.5, hall_y); n += 1; tap(0.5, 0.75); n += 1
        tap(*ex[2]); n += 1; taps.append(n)
    R = pg.evaluate("ATT.PM.S().floors[0].routes.map(r=>({a:r.area,k:r.kind,n:r.pts.length,e:r.exit}))")
    per = {}
    for r in R: per.setdefault(r["a"], []).append(r)
    okr = len(per) == 3 and all(len(v) == 2 and {x["k"] for x in v} == {"primary", "secondary"} and v[0]["e"] != v[1]["e"] for v in per.values())
    check("mark", okr and max(taps) <= 6, f"a primary and a secondary route to a different exit for 3 areas, each in ≤ 6 taps ({taps})", json.dumps(R))
    # copy a route for a room on the same hallway: one tap
    rid = pg.evaluate("ATT.PM.S().floors[0].routes[0].id")
    pg.click(f'[data-pmk="copy:{rid}"]'); tap(0.2, 0.2)
    cp = pg.evaluate("ATT.PM.S().floors[0].routes.slice(6).map(r=>r.kind).sort()")
    check("mark", cp == ["primary", "secondary"], "'Copy this route' gives another room on the hallway both routes with one tap", json.dumps(cp))
    pg.evaluate("(()=>{const f=ATT.PM.S().floors[0];f.routes.splice(6);ATT.PM.after()})()")
    # paint the three areas: brush for one, rectangles for two
    pg.click('[data-pmtool="areas"]')
    pg.click('[data-pmlayer="cool"]'); pg.click('[data-pmshape="rect"]'); drag((0.02, 0.05), (0.98, 0.95))
    pg.click('[data-pmlayer="add"]'); pg.click('[data-pmshape="brush"]'); drag((0.05, 0.55), (0.25, 0.85), 20)
    pg.click('[data-pmlayer="fam"]'); pg.click('[data-pmshape="rect"]'); drag((0.30, 0.45), (0.45, 0.9))
    A_ = pg.evaluate("Object.fromEntries(Object.entries(ATT.PM.S().floors[0].areas).map(([k,v])=>[k,v.length]))")
    check("mark", A_ == {"cool": 1, "add": 1, "fam": 1}, "3 areas painted (rectangle and brush)", json.dumps(A_))
    pg.click('[data-pmlayer="cool"]'); pg.fill("#pmCool", "1,200"); pg.press("#pmCool", "Tab"); pg.wait_for_timeout(200)
    cv = pg.evaluate("APP.d.cooled")
    pg.evaluate("go('power')"); pg.wait_for_timeout(300); onPower = pg.is_visible("#f-cooled"); pg.evaluate("go('markup')"); pg.wait_for_timeout(500)
    check("mark", cv == "1,200" and not onPower, "the cooled area is asked once, on Mark up while painting protected space (not again in step 4; nothing measured from the picture)", json.dumps([cv, onPower]))
    # meeting point + suggested equipment
    pg.click('[data-pmtool="equip"]'); pg.click('[data-pmeq="meet"]'); tap(0.02, 0.98)
    pg.click('[data-pmk="suggest"]'); pg.wait_for_timeout(200); pg.click('[data-pmk="sugok"]'); pg.wait_for_timeout(200)
    T_mark = time.time() - T0
    C = pg.evaluate("ATT.PM.check()")
    check("mark", all(c["ok"] for c in C) and pg.evaluate("ATT.pm.markDone()"), "checklist complete: exits, routes for every area, 3 areas, meeting point", json.dumps([c for c in C if not c["ok"]]))
    over = pg.evaluate("""(()=>{const PM=ATT.PM,f=PM.S().floors[0],u=PM.u(f),R=u*1.8,bad=[];for(const p of f.pins){for(const e of f.exits){const b=PM.exitBox(f,e);if(p.x>b.x-R&&p.x<b.x+b.w+R&&p.y>b.y-R&&p.y<b.y+b.h+R)bad.push([p.t,'EXIT'])}for(const r of f.rooms||[]){if(r.inBase)continue;const b=PM.labelBox(f,r);if(p.x>b.x-R&&p.x<b.x+b.w+R&&p.y>b.y-R&&p.y<b.y+b.h+R)bad.push([p.t,r.name])}for(const q of f.pins)if(q!==p&&Math.hypot(q.x-p.x,q.y-p.y)<R*2)bad.push([p.t,q.t])}return {n:f.pins.length,bad}})()""")
    check("mark", over["n"] >= 6 and not over["bad"], f"no equipment pin overlaps an EXIT tag, room label or another pin ({over['n']} pins)", json.dumps(over))
    # the four previews update
    pv = []
    for k, col in [("fire", "#dc2626"), ("cool", "#0891b2"), ("add", "#2563eb"), ("fam", "#16a34a")]:
        pg.click(f'[data-pmtab="{k}"]'); pg.wait_for_timeout(250)
        pv.append(pg.evaluate("""([k,col])=>{const sv=document.querySelector('.pmprev svg[data-map="'+k+'"]');if(!sv)return false;const t=sv.textContent,C=e=>e.getAttribute('fill')==='none'?e.getAttribute('stroke'):e.getAttribute('fill');const hl=k==='fire'?sv.querySelectorAll('.pmroute[opacity="1"]').length>0:[...sv.querySelectorAll('[data-area^="'+k+':"]')].some(e=>C(e)===col);const muted=k==='fire'?[...sv.querySelectorAll('[data-area]')].every(e=>C(e)==='#8b949e'):[...sv.querySelectorAll('[data-area]:not([data-area^="'+k+':"])')].every(e=>C(e)==='#8b949e');const r={hl,muted,nts:/Not to scale/.test(t),leg:/Legend/.test(t),north:!!sv.querySelector('[data-north]'),app:new RegExp({fire:'Appendix E-1',cool:'Appendix E-2',add:'Appendix E-3',fam:'Appendix E-4'}[k]).test(t)};return Object.values(r).every(Boolean)||JSON.stringify(r)}""", [k, col]))
        pg.screenshot(path=f"{OUT}/preview-{k}.png")
    check("mark", all(x is True for x in pv), "all four map previews show their own layer highlighted, the rest muted, title block, legend, north arrow, 'Not to scale'", json.dumps(pv))
    # export: four PDFs named for the portal + one with everything
    pg.click('[data-pmtab="mark"]'); pg.wait_for_timeout(300)
    dls = []
    pg.on("download", lambda d: dls.append(d))
    pg.click('[data-pmk="pdfeach"]'); pg.wait_for_function("()=>/Saved/.test((document.querySelector('#pmExpS')||{}).textContent||'')", timeout=90000); pg.wait_for_timeout(800)
    pg.click('[data-pmk="pdfall"]'); pg.wait_for_function("()=>/one PDF/.test((document.querySelector('#pmExpS')||{}).textContent||'')", timeout=90000); pg.wait_for_timeout(800)
    files = []
    for d in dls:
        path = f"{OUT}/{d.suggested_filename}"; d.save_as(path); files.append(path)
    names = [os.path.basename(f) for f in files]
    okp = []
    for f, k, ap in zip(files[:4], ["Fire Evacuation Map", "Protected (Cooled) Space Map", "Additional Residents Map", "Family Sheltering Map"], [b"E-1", b"E-2", b"E-3", b"E-4"]):
        raw = open(f, "rb").read()
        okp.append(raw.startswith(b"%PDF") and k.replace("(","\\(").replace(")","\\)").encode() in raw and b"(Not to scale)" in raw and b"(North arrow)" in raw and b"(Legend: " in raw and b"(Appendix " + ap + b")" in raw and b"/Count 1" in raw and (b" - " + ap + b" - ") in os.path.basename(f).encode())
    allp = open(files[4], "rb").read() if len(files) > 4 else b""
    check("mark", len(files) == 5 and all(okp) and b"/Count 4" in allp, "exported PDFs: four named for the portal plus one with all four; each has the title block, legend, north arrow and 'Not to scale'", json.dumps([names, okp]))
    # the right layer is highlighted in the exported pictures: sample the protected-space page
    T_total = time.time() - T0
    pg.screenshot(path=f"{OUT}/markup.png")
    pg.context.close()

    # =================== MIGRATION ===================
    print("\n== migration of a plan drawn in the old editor")
    pg = page(b); load(pg)
    pg.evaluate("""()=>{const d=APP.d,o=window.SDTEST.oldFloor();o.up.pins=[{t:'ext',x:120,y:330},{t:'meet',x:20,y:480},{t:'smoke',x:125,y:170}];d.att.floor=o;delete d.att.pm;APP.save()}""")
    pg.reload(); pg.wait_for_timeout(1500)
    pg.evaluate("(async()=>{try{const m=await import('/pdfjs/pdf.mjs');window.pdfjsLib=m}catch(e){}})()")
    pg.evaluate("go('markup')"); pg.wait_for_timeout(1500)
    mg = pg.evaluate("(()=>{const s=ATT.PM.S(),f=s.floors[0];return f?{img:!!f.img&&f.img.startsWith('data:image'),exits:f.exits.length,cool:f.areas.cool.length,add:f.areas.add.length,fam:f.areas.fam.length,pins:f.pins.map(p=>p.t).sort(),routes:f.routes.length,rooms:f.rooms.length}:null})()")
    note = pg.is_visible(".pmnote") and "trace your routes again" in pg.inner_text(".pmnote")
    check("migrate", mg and mg["img"] and mg["exits"] == 3 and mg["cool"] == 9 and mg["add"] == 1 and mg["fam"] == 1 and mg["pins"] == ["ext", "meet", "smoke"] and mg["routes"] == 0 and note,
          "an old drawn plan opens in 3b with its plan as the base image, exits, areas and equipment kept, routes dropped, one-time note shown", json.dumps([mg, note]))
    pg.screenshot(path=f"{OUT}/migrated.png")
    pg.click('[data-pmk="note"]'); pg.wait_for_timeout(200)
    check("migrate", not pg.is_visible(".pmnote") and pg.evaluate("ATT.PM.S().floors[0].exits.length") == 3, "the note goes away once read; markings stay editable")
    pg.context.close()

    # =================== ALSO FIX ===================
    print("\n== also fix")
    pg = page(b); fresh(pg); pg.evaluate("go('receiving')"); pg.wait_for_timeout(500)
    if not pg.query_selector("[data-r='tveh']"):
        ab = pg.query_selector("[data-add='tveh']")
        ab and ab.click(); pg.wait_for_timeout(300)
    labs = pg.evaluate("[...document.querySelectorAll('#f-tveh label')].map(l=>l.textContent)")
    need = ["Vehicle year", "Make and model", "Tag #", "Residents it carries", "Auto insurer"]
    check("also", all(any(n in l for l in labs) for n in need), "2b asks vehicle year, make/model, tag, seats and insurer with the transport company", json.dumps(labs))
    pg.click("#acctBtn"); pg.wait_for_selector("#acEmail")
    check("also", not pg.is_checked("#acOpt"), "'Email me Surveyday news' starts unchecked")
    # a click that lands on the backdrop because the menu redrew under it doesn't close the menu
    pg.evaluate("document.querySelector('#acBody button,#acBody input').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))")
    pg.evaluate("document.querySelector('#acctOv').dispatchEvent(new MouseEvent('click',{bubbles:true}))"); pg.wait_for_timeout(100)
    stays = pg.is_visible("#acctOv")
    pg.evaluate("document.querySelector('#acctOv').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))")
    pg.evaluate("document.querySelector('#acctOv').dispatchEvent(new MouseEvent('click',{bubbles:true}))"); pg.wait_for_timeout(100)
    check("also", stays and not pg.is_visible("#acctOv"), "the account/projects menu stays open through a redraw, and still closes on a real backdrop click")
    pg.context.close()

    # =================== PHONE ===================
    print("\n== phone 375 px")
    pg = page(b, 375, 780); load(pg)
    over, multi = [], []
    pg.evaluate("go('start')"); pg.wait_for_timeout(300)
    for _ in range(14):
        if pg.evaluate("document.documentElement.scrollWidth>innerWidth+2"): over.append(hash_(pg))
        if len(pg.evaluate(PRIMARY)) != 1: multi.append(hash_(pg))
        pg.screenshot(path=f"{OUT}/phone-{hash_(pg)}.png")
        nx = pg.query_selector('#gbar .gright .btn[data-gmove="1"]:not([disabled])')
        if not nx: break
        nx.click(); pg.wait_for_timeout(400)
    check("phone", not over and not multi, "no sideways scrolling and one primary button on every screen at 375 px", json.dumps([over, multi]))
    pg.evaluate("go('markup')"); pg.wait_for_timeout(600); pg.click('[data-pmtab="fire"]'); pg.wait_for_timeout(300)
    check("phone", pg.is_visible(".pmprev svg") and not pg.evaluate("document.documentElement.scrollWidth>innerWidth+2"), "map previews can be reviewed on a phone")
    pg.screenshot(path=f"{OUT}/phone-preview.png", full_page=False)
    errs = pg._errs; pg.context.close()
    b.close()

print(f"\nScripted floor plan step (upload → four maps), machine time: {T_total:.0f}s ({T_mark:.0f}s to finish marking)")
print("Results:", ", ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()), f"({time.time()-t0:.0f}s)")
sys.exit(1 if any(v[1] for v in RES.values()) else 0)
