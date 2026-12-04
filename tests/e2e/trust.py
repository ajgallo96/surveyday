"""Trust pass acceptance tests. Run with the devserver up:
   node tests/e2e/devserver.mjs &   python3 tests/e2e/trust.py

  reminders   no enrollment until Yes; a removal sticks after new dates; deleting a project removes its enrollment
  text        receive evacuees = No → 3.6.4–3.6.6 say so, with no capacity wording; no "[", NA, None, TBD, undefined
  ready       "Nothing needed" never shows while a document isn't ready; header, step bar, panel and Review agree
  walls       county-style sketches keep all four outer walls in the picture the plan uses
  plan        rooms read and zones suggested after upload with no button; inside-wall exit rejected; a half-traced
              route survives a reload; the printed Fire map shows the primary route; no plan + Skip → Location map
  read        no text under 14 px, no text contrast under 4.5:1, on every guided screen at 1280×720
  news        the news checkbox starts unchecked
(The live AI reviewer returning 0/0 on the sample needs the real AI service: see tests/ai-review-stable.test.mjs for
 the stable-result part, and set E2E_LIVE_AI=1 against a deployment to run the live check.)
"""
import json, os, time, urllib.request
from playwright.sync_api import sync_playwright

U = os.environ.get("E2E_URL", "http://localhost:8787")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures") + "/"
OUT = "/tmp/trust"; os.makedirs(OUT, exist_ok=True)
M = json.load(open(FX + "plan-8bed.json"))
WORKER = next((p for p in ["/tmp/srvroot/pdfjs/pdf.worker.mjs", "node_modules/pdfjs-dist/build/pdf.worker.mjs"] if os.path.exists(p)), None)
J = lambda p: json.loads(urllib.request.urlopen(U + p).read())
RES = {}
EM = f"e2e-trust-{int(time.time())}@example.com"


def check(suite, ok, what, detail=""):
    RES.setdefault(suite, [0, 0])[0 if ok else 1] += 1
    print(("  PASS " if ok else "  FAIL ") + f"[{suite}] {what}" + (f"  [{str(detail)[:600]}]" if detail and not ok else ""))


def page(b, ai=None, w=1300, h=900):
    ctx = b.new_context(viewport={"width": w, "height": h}, accept_downloads=True)
    pg = ctx.new_page(); pg._errs = []; pg._ai = ai or {}
    pg.on("pageerror", lambda e: pg._errs.append(str(e)))
    def rt(r):
        u = r.request.url
        if "/api/ai" in u:
            task = json.loads(r.request.post_data or "{}").get("task")
            h_ = pg._ai.get(task)
            if h_ is None: return r.abort()
            body = h_(r) if callable(h_) else h_
            return r.fulfill(status=200, content_type="application/json", body=json.dumps(body))
        if "pdf.worker" in u and not u.startswith(U) and WORKER:
            return r.fulfill(status=200, content_type="text/javascript", body=open(WORKER).read())
        return r.continue_() if u.startswith(U) else r.abort()
    pg.route("**/*", rt)
    pg.goto(U + "/cemp/")
    pg.evaluate("(async()=>{try{const m=await import('/pdfjs/pdf.mjs');m.GlobalWorkerOptions.workerSrc='/pdfjs/pdf.worker.mjs';window.pdfjsLib=m}catch(e){}})()")
    pg.wait_for_timeout(500)
    return pg


def fresh(pg):
    pg.click('[data-start="new"]'); pg.wait_for_timeout(300); pg.click('[data-intro="done"]'); pg.wait_for_timeout(300)
    if pg.is_visible("#ackChk"): pg.check("#ackChk"); pg.click("#ackGo"); pg.wait_for_timeout(300)


def load(pg, mode="manual"):
    pg.evaluate("Object.defineProperty(window.SDACCT,'admin',{get:()=>true})")
    pg.evaluate("m=>window.SDTEST.load(m)", mode); pg.wait_for_timeout(700)


def signin(pg, email):
    pg.evaluate("localStorage.setItem('sd-saveinfo','1')")
    if not pg.is_visible("#acEmail"):
        if pg.is_visible("#acctOv"):
            x = pg.query_selector('[data-ac="signin"]'); x and x.click()
        else:
            pg.click("#acctBtn")
        pg.wait_for_selector("#acEmail")
    pg.fill("#acEmail", email); pg.click('[data-ac="start"]'); pg.wait_for_selector("#acCode")
    code = [w for w in J("/__mail")["subject"].split() if w.isdigit()][0]
    pg.fill("#acCode", code); pg.click('[data-ac="code"]'); pg.wait_for_timeout(2000)
    if pg.query_selector('[data-ac="savehere"]'): pg.click('[data-ac="savehere"]'); pg.wait_for_timeout(1200)
    pg.keyboard.press("Escape"); pg.evaluate("document.querySelector('#acctOv')&&document.querySelector('#acctOv').remove()")


def rec(email): return J("/__get?k=r2:u:" + email) or {}


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None)
    t0 = time.time()

    # =================== reminders: true opt-in ===================
    print("\n== reminders")
    pg = page(b); pg.evaluate("localStorage.setItem('sd-saveinfo','1')"); fresh(pg); signin(pg, EM)
    pg.evaluate("()=>{const d=APP.d;d.name='Opt In Test ALF';d.addr='1 Main St';d.city='Jupiter';d.started=true;APP.save();APP.refresh()}"); pg.wait_for_timeout(800)
    pg.evaluate("()=>{APP.d.licExp=new Date(Date.now()+300*864e5).toLocaleDateString('en-CA');APP.save();APP.refresh()}"); pg.wait_for_timeout(2500)
    asked = pg.is_visible("#remAsk")
    r0 = rec(EM)
    check("reminders", asked and not (r0.get("facilities") or {}), "entering the first date asks “Email me reminders for this facility?” and enrolls nothing until Yes", json.dumps([asked, r0.get("facilities")]))
    if asked: pg.click('[data-remask="no"]'); pg.wait_for_timeout(800)
    pg.evaluate("()=>{APP.d.appr=new Date(Date.now()-100*864e5).toLocaleDateString('en-CA');APP.save();APP.refresh()}"); pg.wait_for_timeout(2500)
    r1 = rec(EM)
    check("reminders", not (r1.get("facilities") or {}) and not pg.is_visible("#remAsk"), "after No, a new date doesn't ask again or enroll", json.dumps(r1.get("facilities")))
    pg.evaluate("APP.go('dates')"); pg.wait_for_timeout(1200)
    add = pg.query_selector("#rdAdd") or pg.query_selector("#rdAll") or pg.query_selector("#rdOn")
    if add:
        if add.get_attribute("type") == "checkbox": add.check()
        else: add.click()
        pg.wait_for_timeout(2500)
    r2 = rec(EM); keys = list((r2.get("facilities") or {}).keys())
    check("reminders", len(keys) == 1, "choosing “Email me reminders for this facility” enrolls exactly this facility", json.dumps(keys))
    pg.evaluate("APP.go('dates')"); pg.wait_for_timeout(800)
    stop = pg.query_selector("[data-rforget]") or pg.query_selector("#rdStopThis")
    if stop: stop.click(); pg.wait_for_timeout(2000)
    pg.evaluate("()=>{APP.d.fireDate=new Date(Date.now()-30*864e5).toLocaleDateString('en-CA');APP.d.licExp=new Date(Date.now()+400*864e5).toLocaleDateString('en-CA');APP.save();APP.refresh()}"); pg.wait_for_timeout(3000)
    r3 = rec(EM)
    check("reminders", bool(stop) and not (r3.get("facilities") or {}) and keys and keys[0] in (r3.get("removed") or {}), "a removed facility stays removed after new dates are entered", json.dumps([bool(stop), list((r3.get("facilities") or {}).keys()), list((r3.get("removed") or {}).keys())]))
    # deleting a project deletes its enrollment
    out = pg.evaluate("""async()=>{const P=async b=>{const r=await fetch('/api/projects/',{method:'POST',headers:{'Content-Type':'application/json','x-surveyday':'1'},body:JSON.stringify(b)});return r.json()};
      const id=window.SDACCT.projId&&window.SDACCT.projId();const meta=await (await fetch('/api/remind/',{cache:'no-store'})).json();
      const R=async b=>{const r=await fetch('/api/remind/',{method:'POST',headers:{'Content-Type':'application/json','x-surveyday':'1'},body:JSON.stringify(b)});return r.json()};
      const on=await R({action:'add',types:['license','summary'],consentVer:(meta.meta||meta).consentVer,tz:'America/New_York',facility:{key:'p'+id,name:'Opt In Test ALF',items:[{id:'license',type:'license',label:'License renewal',due:new Date(Date.now()+200*864e5).toLocaleDateString('en-CA')}]}});
      const before=((on.rem||{}).facilities||[]).map(f=>f.key);const del=await P({action:'delete',id});return {id,before,del:!!(del.ok||del.deleted||del.meta||!del.error),on:JSON.stringify(on).slice(0,200),dj:JSON.stringify(del).slice(0,200)}}""")
    r4 = rec(EM)
    pid = "p" + str(out.get("id"))
    check("reminders", pid in out["before"] and pid not in (r4.get("facilities") or {}), "deleting a project removes its reminder enrollment", json.dumps([out, list((r4.get("facilities") or {}).keys())]))
    pg.context.close()

    # =================== plan text matches the answers ===================
    print("\n== plan text")
    pg = page(b); fresh(pg); load(pg, "manual")
    pg.evaluate("()=>{APP.d.receive='No';APP.save();APP.refresh()}"); pg.wait_for_timeout(300)
    A = pg.evaluate("Object.fromEntries(answers().flatMap(s=>s[1]).map(x=>[x[0],x[2]]))")
    t364 = " ".join(A.get(k, "") for k in ["3.6.4", "3.6.5", "3.6.6"])
    check("text", all("does not receive evacuees" in A.get(k, "") for k in ["3.6.4", "3.6.5", "3.6.6"]) and not __import__("re").search(r"capacity|\bbeds? available|accepts? up to|\d+ (additional )?residents", t364, __import__("re").I), "receive evacuees = No: 3.6.4–3.6.6 say the facility doesn't receive evacuees, with no capacity wording", t364)
    pg.evaluate("()=>{APP.d.receive='Yes';APP.save();APP.refresh()}")
    bad = pg.evaluate(r"""()=>{const re=/\[|\bNA\b|\bN\/A\b|\bNone\b(?! within)|\bTBD\b|undefined/;const out=[];for(const [n,,a] of answers().flatMap(s=>s[1]))if(re.test(String(a)))out.push(n+': '+String(a).match(re)[0]+' … '+String(a).slice(0,80));
      for(const id of ATT.docIds())if(/trans|agree|host|mutual|vendor/i.test(id)){const t=ATT.docText(id);if(re.test(t))out.push(id+': '+t.match(re)[0])}return out}""")
    check("text", not bad, "the sample plan and its agreements have no “[”, NA, None, TBD or undefined", json.dumps(bad))
    pg.context.close()

    # =================== "Nothing needed" means ready ===================
    print("\n== readiness")
    pg = page(b); fresh(pg); load(pg, "manual")
    pg.evaluate("()=>{const d=APP.d;d.alert='No';if(d.myFiles)delete d.myFiles.x_alert;if(d.upSkip)delete d.upSkip.x_alert;APP.save();APP.refresh()}")
    pg.evaluate("APP.go('submit')"); pg.wait_for_timeout(900)
    dc = pg.evaluate("docCount()"); txt = pg.inner_text(".scheck") if pg.query_selector(".scheck") else ""
    lst = (pg.inner_text("#needList") if pg.query_selector("#needList") else "") + (pg.evaluate("(document.querySelector('#worthList')||{}).textContent||''"))
    check("ready", dc["ready"] < dc["total"] and "registration" in lst, f"with documents at {dc['ready']} of {dc['total']}, Review & send lists what isn't ready instead of “Nothing needed”", txt)
    nums = pg.evaluate("""()=>{const n=s=>{const e=document.querySelector(s);return e?(e.textContent.match(/(\\d+)%/)||[])[1]:null};return {head:n('#tbReady'),bar:n('.gprog'),panel:n('#pct'),model:String(planProgress().pct)}}""")
    check("ready", len({v for v in nums.values() if v is not None}) == 1, "header, step bar, side panel and the readiness model show the same %", json.dumps(nums))
    pg.screenshot(path=f"{OUT}/review-send.png", full_page=False)
    pg.context.close()

    # =================== county sketches keep their walls ===================
    print("\n== walls")
    pg = page(b); fresh(pg); pg.evaluate("go('floor')"); pg.wait_for_timeout(400)
    pg.evaluate("ATT.PM.E.noAuto=1")
    for fn, label in [("county-sketch-lantana.png", "1201 W Lantana Rd (stand-in)"), ("county-sketch-lwb.png", "1 S Dixie Hwy, Lake Worth Beach (stand-in)"), ("county-sketch-boca.png", "2500 N Federal Hwy, Boca Raton (stand-in)")]:
        n0 = pg.evaluate("ATT.PM.S().floors.length")
        pg.set_input_files('#v-floor input[data-pmfile="plan"] >> nth=0', FX + fn)
        pg.wait_for_function(f"()=>ATT.PM.S().floors.length>{n0}&&!document.querySelector('#v-floor .pmbusy')", timeout=60000); pg.wait_for_timeout(300)
        sides = pg.evaluate("""async()=>{const F=ATT.PM.S().floors,f=F[F.length-1],im=new Image();im.src=f.img;await im.decode();const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);const D=x.getImageData(0,0,c.width,c.height).data,W=c.width,H=c.height,dk=(X,Y)=>{const i=(Y*W+X)*4;return D[i]*.3+D[i+1]*.59+D[i+2]*.11<200};
          const run=(horiz,from,to,step)=>{for(let k=from;k!==to;k+=step){let best=0,cur=0;const L=horiz?W:H;for(let t=0;t<L;t++){const on=horiz?dk(t,k):dk(k,t);cur=on?cur+1:0;if(cur>best)best=cur}if(best>(horiz?W:H)*.35)return true}return false};
          const q=.3;return {top:run(true,0,Math.round(H*q),1),bottom:run(true,H-1,Math.round(H*(1-q)),-1),left:run(false,0,Math.round(W*q),1),right:run(false,W-1,Math.round(W*(1-q)),-1),useClean:f.useClean}}""")
        check("walls", all(sides[k] for k in ["top", "bottom", "left", "right"]), f"{label}: all four outer walls are in the picture the plan uses (clean-up {'kept' if sides['useClean'] else 'skipped: it would have lost walls'})", json.dumps(sides))
    pg.context.close()

    # =================== floor plan: auto read, exits, trace, print ===================
    print("\n== floor plan")
    # learn how the clean-up crops this plan (deterministic), so the mocked reader can answer in the cropped picture's terms
    pg = page(b); fresh(pg); pg.evaluate("go('floor')"); pg.evaluate("ATT.PM.E.noAuto=1")
    pg.set_input_files('#v-floor input[data-pmfile="plan"] >> nth=0', FX + "plan-8bed.png")
    pg.wait_for_function("()=>ATT.PM.S().floors.length===1&&!document.querySelector('#v-floor .pmbusy')", timeout=60000)
    st = pg.evaluate("(()=>{const f=ATT.PM.S().floors[0];return {crop:f.T.crop,iw:f.iw,ih:f.ih}})()"); pg.context.close()
    planread = {"json": {"rooms": [{"name": x["name"], "x": (x["x"] * M["W"] - st["crop"]["x"]) / st["iw"], "y": (x["y"] * M["H"] - st["crop"]["y"]) / st["ih"]} for x in M["rooms"]], "exits": []}}
    C = lambda fx, fy: [M["ft"]["O"][0] + fx * M["ft"]["P"] - st["crop"]["x"], M["ft"]["O"][1] + fy * M["ft"]["P"] - st["crop"]["y"]]
    pg = page(b, ai={"planread": planread}); fresh(pg); pg.evaluate("go('floor')"); pg.wait_for_timeout(300)
    pg.set_input_files('#v-floor input[data-pmfile="plan"] >> nth=0', FX + "plan-8bed.png")
    pg.wait_for_function("()=>ATT.PM.S().floors.length===1&&!document.querySelector('#v-floor .pmbusy')", timeout=60000)
    try:
        pg.wait_for_function("()=>{const f=ATT.PM.S().floors[0];return f.rooms.length>=10&&f.zones&&f.zones.length>0}", timeout=30000); auto = True
    except Exception: auto = False
    Z = pg.evaluate("(ATT.PM.S().floors[0].zones||[]).map(z=>z.name)")
    check("plan", auto, f"room names are read and zones suggested right after upload, with no button ({len(Z)} zones: {', '.join(Z)})", json.dumps(pg.evaluate("ATT.PM.S().floors[0].rooms.length")))
    pg.click('#gbar .gright .btn[data-gmove="1"]'); pg.wait_for_timeout(600)

    def tap(pt):
        pg.evaluate("(()=>{const b=document.querySelector('#pmBox'),r=b.getBoundingClientRect(),bar=document.querySelector('#gbar').getBoundingClientRect();if(r.top<0||r.bottom>bar.top)b.scrollIntoView({block:'start'})})()")
        xy = pg.evaluate("([x,y])=>{const sv=document.querySelector('#pmSvg'),m=sv.getScreenCTM(),p=new DOMPoint(x,y).matrixTransform(m);return [p.x,p.y]}", pt)
        pg.mouse.click(xy[0], xy[1]); pg.wait_for_timeout(120)
    pg.click('[data-pmtool="exits"]')
    for e in [(0, 14.5), (64, 13), (42, 27)]: tap(C(*e))
    pg.wait_for_timeout(400)
    n_ex = pg.evaluate("ATT.PM.S().floors[0].exits.length")
    tap(C(10, 12)); pg.wait_for_timeout(300)   # the wall between Bedroom 1 and the hallway
    n_ex2 = pg.evaluate("ATT.PM.S().floors[0].exits.length"); msg = pg.evaluate("ATT.PM.E.msg||''")
    check("plan", n_ex == 3 and n_ex2 == 3 and "inside wall" in msg, "an exit tapped on an inside wall is rejected, with a reason", json.dumps([n_ex, n_ex2, msg]))
    # a half-traced route survives a reload
    pg.click('[data-pmtool="routes"]'); tap(C(20, 14.5)); tap(C(10, 14.5)); pg.wait_for_timeout(600)
    banner = pg.inner_text(".pmbanner") if pg.query_selector(".pmbanner") else ""
    pg.reload(); pg.wait_for_timeout(1200); pg.evaluate("go('markup')"); pg.wait_for_timeout(900)
    tr = pg.evaluate("(ATT.PM.E.trace&&ATT.PM.E.trace.pts.length)||0")
    check("plan", tr == 2 and "Undo removes the last tap" in banner, "the trace banner reads clearly, and a half-traced route (2 taps) is still there after a reload", json.dumps([tr, banner]))
    pg.evaluate("ATT.PM.E.trace=null"); pg.evaluate("ATT.PM.S().floors[0].trace=undefined")
    # "Draw both routes for me", then keep them
    pg.evaluate("ATT.PM.E.tool='routes';ATT.PM.paint()"); pg.wait_for_timeout(300)
    pg.click('[data-pmk="autor"]'); pg.wait_for_timeout(2500)
    sug = pg.evaluate("(ATT.PM.S().floors[0].sugRoutes||[]).length")
    if sug: pg.click('[data-pmk="autook"]'); pg.wait_for_timeout(800)
    R = pg.evaluate("(()=>{const PM=ATT.PM,f=PM.S().floors[0],T=PM._topo[PM.topoKey(f)];return {n:f.routes.length,kinds:f.routes.map(r=>r.kind),cross:f.routes.some(r=>r.pts.slice(1).some((q,i)=>PM.crosses(T,r.pts[i],q)))}})()")
    check("plan", sug > 0 and R["n"] == sug and not R["cross"], f"“Draw both routes for me” suggests {sug} routes from the exits, none through a wall, and keeps them when confirmed", json.dumps(R))
    # the printed Fire Evacuation map shows the primary route (red) and the secondary in its own colour
    px = pg.evaluate("""async()=>{const PM=ATT.PM,f=PM.S().floors[0],svg=PM.sheet(f,'fire',{w:1100,h:850}),c=await PM.png(svg,1100),x=c.getContext('2d'),D=x.getImageData(0,0,c.width,c.height).data;let red=0,sec=0;for(let i=0;i<D.length;i+=4){const r=D[i],g=D[i+1],b=D[i+2];if(r>200&&g<60&&b<60)red++;if(Math.abs(r-154)<18&&Math.abs(g-52)<18&&Math.abs(b-18)<18)sec++}const a=document.createElement('a');a.href=c.toDataURL('image/png');return {red,sec,url:c.toDataURL('image/png')}}""")
    import base64
    open(f"{OUT}/fire-map.png", "wb").write(base64.b64decode(px["url"].split(",")[1]))
    check("plan", px["red"] > 400 and px["sec"] > 200, f"the printed Fire Evacuation map shows the primary route ({px['red']} red pixels) and the secondary in its own colour ({px['sec']} px)", json.dumps({k: v for k, v in px.items() if k != "url"}))
    pg.context.close()
    # no plan + Skip → the location map
    pg = page(b); fresh(pg); pg.evaluate("go('floor')"); pg.wait_for_timeout(400)
    # FIX PASS 3: not receiving evacuees, the drawn maps are optional: Continue (marked Optional) skips past Mark up
    opt = pg.inner_text("#gOptional") if pg.query_selector("#gOptional") else ""
    pg.click('#gbar .gright .btn[data-gmove="1"]'); pg.wait_for_timeout(700)
    h = pg.evaluate("location.hash.slice(1)"); gm = pg.inner_text("#gmsg") if pg.is_visible("#gmsg") else ""
    check("plan", h == "locmap" and opt == "Optional" and "Mark the exits" not in gm, "no plan + Continue (Optional) goes straight to the Location map, with no “Mark the exits first”", json.dumps([h, opt, gm]))
    pg.context.close()

    # =================== readability ===================
    print("\n== readability")
    pg = page(b, w=1280, h=720); fresh(pg); load(pg, "manual")
    AUD = r"""()=>{const P=c=>{let m=c.match(/color\(srgb ([\d.]+) ([\d.]+) ([\d.]+)(?: \/ ([\d.]+))?\)/);if(m)return [m[1]*255,m[2]*255,m[3]*255,m[4]===undefined?1:+m[4]];m=c.match(/[\d.]+/g);if(!m)return null;return [+m[0],+m[1],+m[2],m[3]===undefined?1:+m[3]]};
     const L=a=>[a[0],a[1],a[2]].map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)}).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
     const bg=el=>{for(let e=el;e;e=e.parentElement){const c=P(getComputedStyle(e).backgroundColor);if(c&&c[3]>.5)return L(c)}return 1};const out=[];
     for(const el of document.querySelectorAll('body *')){if(el.closest('svg,.sr-only,.vh,[aria-hidden="true"],#paper,.pg,[hidden]'))continue;const own=[...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim().length>1);if(!own)continue;const r=el.getBoundingClientRect();if(!r.width||!r.height)continue;const cs=getComputedStyle(el);if(cs.visibility==='hidden'||+cs.opacity<.5)continue;
      const fs=parseFloat(cs.fontSize),fg=P(cs.color);const lf=L(fg),lb=bg(el),cr=(Math.max(lf,lb)+.05)/(Math.min(lf,lb)+.05);if(fs<14||cr<4.5)out.push(`${el.tagName}.${String(el.className).slice(0,24)} ${fs}px ${cr.toFixed(2)}:1 “${el.textContent.trim().slice(0,30)}”`)}return out}"""
    bad = []
    for i in range(12):
        pg.evaluate(f"guideGo({i})"); pg.wait_for_timeout(450)
        bad += [f"screen {i}: " + x for x in pg.evaluate(AUD)]
    check("read", not bad, "no visible text is under 14 px or under 4.5:1 contrast on any guided screen", json.dumps(sorted(set(bad))[:20]))
    pg.evaluate("guideGo(4)"); pg.wait_for_timeout(400)
    area = pg.evaluate("(()=>{const top=Math.max(...[...document.querySelectorAll('.topbar,#side')].map(e=>e.getBoundingClientRect().bottom)),bot=document.querySelector('#gbar').getBoundingClientRect().top;return Math.round(bot-top)})()")
    fab = pg.evaluate("(()=>{const f=document.querySelector('#askFab');return f?getComputedStyle(f).position+':'+!!f.closest('.topbar'):''})()")
    check("read", area >= 450 and fab.endswith("true"), f"at 1280×720 the questions get {area}px between the bars, and Ask sits in the top bar ({fab})")
    small = pg.evaluate("[...document.querySelectorAll('button.link,[data-pmk],[data-srcok],[data-srcedit]')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<44).map(e=>e.textContent.trim()).slice(0,8)")
    check("read", not small, "action buttons are at least 44 px tall", json.dumps(small))
    pg.context.close()

    # =================== news checkbox ===================
    print("\n== news")
    pg = page(b); fresh(pg); pg.evaluate("localStorage.setItem('sd-saveinfo','1')")
    pg.click("#acctBtn"); pg.wait_for_selector("#acEmail")
    on = pg.is_checked("#acOpt")
    check("news", not on, "the “Email me Surveyday news” checkbox starts unchecked")
    pg.context.close()
    b.close()

print("\nResults: " + ", ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()) + f" ({int(time.time()-t0)}s)")
