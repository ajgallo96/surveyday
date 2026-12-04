"""Polish pass acceptance tests (routes per zone, found answers, address lookup, labels, Review & send, small items).
Run with the devserver up:   node tests/e2e/devserver.mjs &   python3 tests/e2e/polish.py
"""
import json, os, sys, time
from playwright.sync_api import sync_playwright

U = os.environ.get("E2E_URL", "http://localhost:8787")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures") + "/"
OUT = "/tmp/polish"; os.makedirs(OUT, exist_ok=True)
M = json.load(open(FX + "plan-8bed.json"))
WORKER = next((p for p in ["/tmp/srvroot/pdfjs/pdf.worker.mjs", "node_modules/pdfjs-dist/build/pdf.worker.mjs"] if os.path.exists(p)), None)
GEO = {"candidates": [{"location": {"x": -80.0942, "y": 26.9342}, "score": 100, "attributes": {"Match_addr": "1200 Ocean Breeze Dr, Jupiter, Florida, 33458", "StAddr": "1200 Ocean Breeze Dr", "City": "Jupiter", "Subregion": "Palm Beach County", "Region": "Florida", "Postal": "33458", "Score": 100}}]}
RES = {}


def check(suite, ok, what, detail=""):
    RES.setdefault(suite, [0, 0])[0 if ok else 1] += 1
    print(("  PASS " if ok else "  FAIL ") + f"[{suite}] {what}" + (f"  [{str(detail)[:500]}]" if detail and not ok else ""))


def page(b, ai=None, geo="ok", w=1300, h=900):
    ctx = b.new_context(viewport={"width": w, "height": h}, accept_downloads=True)
    pg = ctx.new_page(); pg._errs = []; pg._ai = ai or {}
    pg.on("pageerror", lambda e: pg._errs.append(str(e)))
    def rt(r):
        u = r.request.url
        if "/api/ai" in u:
            task = json.loads(r.request.post_data or "{}").get("task")
            h_ = pg._ai.get(task)
            if h_ is None: return r.abort()
            try: body = h_(r) if callable(h_) else h_
            except RuntimeError: return r.fulfill(status=503, content_type="application/json", body='{"error":"not ready"}')
            return r.fulfill(status=200, content_type="application/json", body=json.dumps(body))
        if "pdf.worker" in u and not u.startswith(U) and WORKER:
            return r.fulfill(status=200, content_type="text/javascript", body=open(WORKER).read())
        if "findAddressCandidates" in u:
            if geo == "hang": return  # never answers
            return r.fulfill(status=200, content_type="application/json", body=json.dumps(GEO))
        return r.continue_() if u.startswith(U) else r.abort()
    pg.route("**/*", rt)
    pg.goto(U + "/cemp/")
    pg.evaluate("(async()=>{try{const m=await import('/pdfjs/pdf.mjs');m.GlobalWorkerOptions.workerSrc='/pdfjs/pdf.worker.mjs';window.pdfjsLib=m}catch(e){}})()")
    pg.wait_for_timeout(500)
    return pg


def fresh(pg):
    pg.evaluate("localStorage.setItem('sd-saveinfo','1')")
    pg.click('[data-start="new"]'); pg.wait_for_timeout(300); pg.click('[data-intro="done"]'); pg.wait_for_timeout(300)
    if pg.is_visible("#ackChk"): pg.check("#ackChk"); pg.click("#ackGo"); pg.wait_for_timeout(300)


def load(pg, mode="manual"):
    pg.evaluate("Object.defineProperty(window.SDACCT,'admin',{get:()=>true})"); pg.evaluate("m=>window.SDTEST.load(m)", mode); pg.wait_for_timeout(900)


def hash_(pg): return pg.evaluate("location.hash.slice(1)")


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None)
    t0 = time.time()

    # =================== 1. ROUTES PER ZONE ===================
    print("\n== routes per zone: 8-bed single-story home, 11 named rooms, 3 exits")
    st = {}
    def planread(r):
        if "crop" not in st: raise RuntimeError("not ready")
        c = st["crop"]
        return {"json": {"rooms": [{"name": x["name"].upper() if x["name"].startswith("Bed") else x["name"], "x": (x["x"] * M["W"] - c["x"]) / st["iw"], "y": (x["y"] * M["H"] - c["y"]) / st["ih"]} for x in M["rooms"]], "exits": []}}
    pg = page(b, ai={"planread": planread}); fresh(pg); pg.evaluate("go('floor')"); pg.wait_for_timeout(400)
    pg.set_input_files('#v-floor input[data-pmfile="plan"] >> nth=0', FX + "plan-8bed.png")
    pg.wait_for_function("()=>ATT.PM.S().floors.length===1&&!document.querySelector('#v-floor .pmbusy')", timeout=60000)
    st.update(pg.evaluate("(()=>{const f=ATT.PM.S().floors[0];return {crop:f.T.crop,iw:f.iw,ih:f.ih}})()"))
    C = lambda fx, fy: [M["ft"]["O"][0] + fx * M["ft"]["P"] - st["crop"]["x"], M["ft"]["O"][1] + fy * M["ft"]["P"] - st["crop"]["y"]]
    pg.evaluate("document.querySelector('.pmrooms').open=true"); pg.click('[data-pm="read:0"]'); pg.wait_for_function("()=>ATT.PM.S().floors[0].rooms.length===11", timeout=20000)
    names = pg.evaluate("ATT.PM.S().floors[0].rooms.map(r=>r.name)")
    check("routes", "Bedroom 1" in names and "BEDROOM 1" not in names, "room names read from the plan are shown in normal capitalization", json.dumps(names))
    pg.click('#gbar .gright .btn[data-gmove="1"]'); pg.wait_for_timeout(600)

    def tap(pt):
        pg.evaluate("(()=>{const b=document.querySelector('#pmBox'),r=b.getBoundingClientRect(),bar=document.querySelector('#gbar').getBoundingClientRect();if(r.top<0||r.bottom>bar.top)b.scrollIntoView({block:'start'})})()")
        xy = pg.evaluate("([x,y])=>{const sv=document.querySelector('#pmSvg'),m=sv.getScreenCTM(),p=new DOMPoint(x,y).matrixTransform(m);return [p.x,p.y]}", pt)
        pg.mouse.click(xy[0], xy[1]); pg.wait_for_timeout(110)
    # exits (the three doors to the outside)
    pg.click('[data-pmtool="exits"]')
    for e in [(0, 14.5), (64, 13), (42, 27)]: tap(C(*e))
    pg.wait_for_function("()=>{const f=ATT.PM.S().floors[0];return f.zones&&f.zones.length>0}", timeout=20000); pg.wait_for_timeout(300)
    Z = pg.evaluate("ATT.PM.S().floors[0].zones.map(z=>({n:z.name,rooms:z.rooms.length,ex:z.exits.length}))")
    ck = pg.evaluate("ATT.PM.check().find(c=>c.k==='routes').t")
    check("routes", 1 <= len(Z) <= 4, f"the 8-bed plan needs {len(Z)} zone routes (≤ 4): " + ", ".join(z["n"] for z in Z), json.dumps(Z))
    check("routes", ck == f"Routes: 0 of {len(Z)} zones done", f"checklist reads '{ck}', not a list of every room")
    # the faded Continue says what's missing (FIX PASS 3: only a plan that receives evacuees waits on Mark up)
    pg.evaluate("()=>{APP.d.receive='Yes';APP.save();APP.refresh()}"); pg.wait_for_timeout(400)
    pg.hover('#gbar .gright .btn[data-gmove="1"]'); title = pg.get_attribute('#gbar .gright .btn[data-gmove="1"]', "title")
    pg.click('#gbar .gright .btn[data-gmove="1"]', force=True); pg.wait_for_timeout(700)
    msg = pg.inner_text("#gmsg") if pg.is_visible("#gmsg") else ""
    inview = pg.evaluate("(()=>{const r=document.querySelector('.pmcheck').getBoundingClientRect();return r.top<innerHeight&&r.bottom>0})()")
    want = "You receive evacuees: paint the area where they'll stay (Additional residents), or use Skip for now."
    check("routes", msg == want and title == want and inview and hash_(pg) == "markup", f"the faded Continue explains itself on hover and click ('{msg}') and shows the checklist", json.dumps([msg, title, inview]))
    # trace: every zone, primary and secondary, counting every tap
    taps = 1; pg.click('[data-pmtool="routes"]')
    plan = [[(20, 14.5), (0, 14.5)], [(20, 14.5), (48, 14.5), (64, 13)],          # Hallway: primary, secondary
            [(56, 8), (64, 13)], [(56, 20), (48, 22), (42, 27)],                  # Living room
            [(38, 25), (42, 27)], [(38, 25), (48, 22), (64, 13)]]                 # Dining room
    for route in plan:
        for pt in route: tap(C(*pt)); taps += 1
    pg.wait_for_timeout(300)
    R = pg.evaluate("(()=>{const PM=ATT.PM,f=PM.S().floors[0];return {routes:f.routes.map(r=>({z:PM.rkey(f,r),k:r.kind,e:r.exit,pts:r.pts})),states:f.zones.map(z=>PM.zoneStateK(f,z).done),ck:PM.check().find(c=>c.k==='routes')}})()")
    check("routes", all(R["states"]) and R["ck"]["ok"] and taps <= 25, f"all {len(Z)} zones have a primary and a secondary route to a different exit in {taps} taps (≤ 25)", json.dumps([R["states"], R["ck"], taps]))
    ROUTE_TAPS = taps
    # no route segment crosses a wall line in the cleaned plan (full resolution)
    cross = pg.evaluate("""async(routes)=>{const f=ATT.PM.S().floors[0],im=new Image();im.src=f.img;await im.decode();const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);const D=x.getImageData(0,0,c.width,c.height).data;const W=c.width,H=c.height,N=W*H,dk=new Uint8Array(N);for(let i=0;i<N;i++)dk[i]=(D[i*4]+D[i*4+1]+D[i*4+2])/3<110?1:0;const lab=new Int32Array(N),wall=new Uint8Array(N),st=[];let n=0;
      for(let i=0;i<N;i++){if(!dk[i]||lab[i])continue;n++;lab[i]=n;st.push(i);const pix=[];let x0=W,x1=0,y0=H,y1=0;while(st.length){const j=st.pop();pix.push(j);const jx=j%W,jy=(j/W)|0;x0=Math.min(x0,jx);x1=Math.max(x1,jx);y0=Math.min(y0,jy);y1=Math.max(y1,jy);for(const k of [j-1,j+1,j-W,j+W]){if(k<0||k>=N||lab[k]||!dk[k])continue;if(Math.abs(k%W-jx)>1)continue;lab[k]=n;st.push(k)}}if(Math.max(x1-x0,y1-y0)>=Math.max(W,H)*.06)for(const j of pix)wall[j]=1}
      const dark=(px,py)=>wall[Math.round(py)*W+Math.round(px)]===1;const bad=[];
      routes.forEach((r,ri)=>{for(let i=1;i<r.pts.length;i++){const a=r.pts[i-1],b=r.pts[i],L=Math.hypot(b[0]-a[0],b[1]-a[1]),n=Math.ceil(L);let run=0,mx=0;for(let k=0;k<=n;k++){const t=k/n,px=a[0]+(b[0]-a[0])*t,py=a[1]+(b[1]-a[1])*t;if(dark(px,py)){run++;mx=Math.max(mx,run)}else run=0}if(mx>=3)bad.push([ri,i,mx])}});return bad}""", R["routes"])
    check("routes", not cross, "no route segment crosses a wall line in the cleaned plan (wall pixels of the full-size cleaned image; printed room names don't count)", json.dumps(cross))
    # the routes step and its printed Fire Evacuation map
    pg.evaluate("document.querySelector('#pmBox').scrollIntoView({block:'start'})"); pg.wait_for_timeout(200); pg.screenshot(path=f"{OUT}/routes-step.png")
    # copy: Bedroom 1's route copied to Bedroom 2 starts at Bedroom 2's doorway
    for pt in [(6, 9.5), (6, 12), (6, 14.5), (0, 14.5)]: tap(C(*pt))
    rid = pg.evaluate("ATT.PM.S().floors[0].routes.slice(-1)[0].id")
    pg.click(f'[data-pmk="copy:{rid}"]'); tap(C(18, 9.5)); pg.wait_for_timeout(300)
    cp = pg.evaluate("ATT.PM.S().floors[0].routes.slice(-1)[0]")
    door2 = C(18, 12); d0 = ((cp["pts"][0][0] - door2[0]) ** 2 + (cp["pts"][0][1] - door2[1]) ** 2) ** .5
    cx = pg.evaluate("""async(pts)=>{const f=ATT.PM.S().floors[0],im=new Image();im.src=f.img;await im.decode();const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);const D=x.getImageData(0,0,c.width,c.height).data;const W=c.width,H=c.height,N=W*H,dk=new Uint8Array(N);for(let i=0;i<N;i++)dk[i]=(D[i*4]+D[i*4+1]+D[i*4+2])/3<110?1:0;const lab=new Int32Array(N),wall=new Uint8Array(N),st=[];let n=0;
      for(let i=0;i<N;i++){if(!dk[i]||lab[i])continue;n++;lab[i]=n;st.push(i);const pix=[];let x0=W,x1=0,y0=H,y1=0;while(st.length){const j=st.pop();pix.push(j);const jx=j%W,jy=(j/W)|0;x0=Math.min(x0,jx);x1=Math.max(x1,jx);y0=Math.min(y0,jy);y1=Math.max(y1,jy);for(const k of [j-1,j+1,j-W,j+W]){if(k<0||k>=N||lab[k]||!dk[k])continue;if(Math.abs(k%W-jx)>1)continue;lab[k]=n;st.push(k)}}if(Math.max(x1-x0,y1-y0)>=Math.max(W,H)*.06)for(const j of pix)wall[j]=1}
      const dark=(px,py)=>wall[Math.round(py)*W+Math.round(px)]===1;let worst=0;
      for(let i=1;i<pts.length;i++){const a=pts[i-1],b=pts[i],n=Math.ceil(Math.hypot(b[0]-a[0],b[1]-a[1]));let run=0;for(let k=0;k<=n;k++){const t=k/n;if(dark(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)){run++;worst=Math.max(worst,run)}else run=0}}return worst}""", cp["pts"])
    check("routes", d0 < 18 and cx < 3, f"'Copy' from Bedroom 1 to Bedroom 2 starts at Bedroom 2's doorway ({d0:.0f}px away) and never cuts through a wall", json.dumps([cp["pts"], door2, cx]))
    pg.evaluate("(()=>{const f=ATT.PM.S().floors[0];f.routes.splice(-2);ATT.PM.after()})()"); pg.wait_for_timeout(200)
    # 4. no room-name overlay on a plan with printed names; the toggle shows them
    on_screen = pg.evaluate("document.querySelectorAll('#pmSvg [data-room]').length")
    pg.click('[data-pmtab="fire"]'); pg.wait_for_timeout(300)
    on_map = pg.evaluate("document.querySelectorAll('.pmprev svg [data-room]').length")
    legend = pg.evaluate("document.querySelector('.pmprev svg').textContent")
    pg.screenshot(path=f"{OUT}/fire-map-preview.png")
    check("labels", on_screen == 0 and on_map == 0 and "Zones:" in legend, "no room-name overlay on a plan with printed names (screen and printed map); zones named in the legend", json.dumps([on_screen, on_map]))
    # the printed Fire Evacuation map as a picture
    png = pg.evaluate("async()=>{const f=ATT.PM.S().floors[0],c=await ATT.PM.png(ATT.PM.sheet(f,'fire'),2200);return c.toDataURL('image/png')}")
    import base64; open(f"{OUT}/fire-evacuation-map.png", "wb").write(base64.b64decode(png.split(",")[1]))
    pg.evaluate("go('floor')"); pg.wait_for_timeout(400); pg.click(".pmrooms summary") if not pg.is_visible('[data-pmshow="0"]') else None
    pg.check('[data-pmshow="0"]'); pg.wait_for_timeout(300); pg.evaluate("go('markup')"); pg.wait_for_timeout(500); pg.click('[data-pmtab="mark"]'); pg.wait_for_timeout(300)
    nl = pg.evaluate("[document.querySelectorAll('#pmSvg [data-room]').length,ATT.PM.S().floors[0].showNames,ATT.PM.S().floors[0].rooms.length]")
    check("labels", nl[0] == nl[2] == 11, "'Show room names on the map' draws them for plans without printed names", json.dumps(nl))
    pg.context.close()

    # =================== 2 + 3. FOUND ANSWERS, DOCUMENT ADDRESS ===================
    print("\n== Start with what you have: never lose found answers")
    LIC = {"json": {"fields": {"name": "SEAVIEW ASSISTED LIVING FACILITY LLC", "addr": "1200 OCEAN BREEZE DRIVE", "city": "JUPITER", "zip": "33458", "lic": "AL12345", "beds": "16", "licExp": "2028-01-06"}}}
    def upload_license(pg):
        pg.evaluate("go('start')"); pg.wait_for_timeout(300)
        pg.evaluate("""()=>{const b=window.SDTEST.pdf('STATE OF FLORIDA AGENCY FOR HEALTH CARE ADMINISTRATION',['ASSISTED LIVING FACILITY LICENSE','SEAVIEW ASSISTED LIVING FACILITY LLC','1200 OCEAN BREEZE DRIVE, JUPITER, FL 33458','License Number: AL12345','Licensed Capacity: 16 beds','Expiration Date: 01/06/2028']);const f=new File([b],'Seaview AHCA License.pdf',{type:'application/pdf'});const dt=new DataTransfer();dt.items.add(f);const i=document.querySelector('#impFile2');i.files=dt.files;i.dispatchEvent(new Event('change',{bubbles:true}))}""")
        try: pg.wait_for_selector('#v-start [data-imp="apply"]', timeout=60000)
        except Exception:
            print("    upload screen:", hash_(pg), pg.inner_text("main")[:600].replace("\n"," | ")); raise
    pg = page(b, ai={"import": LIC}); fresh(pg); upload_license(pg)
    box = pg.inner_text("#impBox")
    check("found", "AHCA license: Seaview AHCA License.pdf" in box and "The plan" not in box, "the file is labeled with its detected type ('AHCA license'), not 'The plan'", box[:200])
    check("found", "Seaview Assisted Living Facility LLC" in box and "Jupiter" in box and "SEAVIEW" not in box, "ALL-CAPS names from the document show in normal capitalization (LLC kept)", box[:400])
    # Continue without Add: applied, with a confirmation and Undo
    t1 = time.time(); pg.click('#gbar .gright .btn[data-gmove="1"]')
    pg.wait_for_selector("#impToast", timeout=15000); toast = pg.inner_text("#impToast")
    d1 = pg.evaluate("({name:APP.d.name,lic:APP.d.lic,beds:APP.d.beds,addr:APP.d.addr})")
    check("found", d1["name"] == "Seaview Assisted Living Facility LLC" and d1["lic"] == "AL12345" and "Added" in toast and "Undo" in toast and hash_(pg) == "facility",
          f"Continue without Add applies the answers and confirms: '{toast.strip()}'", json.dumps([d1, toast, hash_(pg)]))
    # 3. the document's address goes through the same lookup and fills the address box, in < 15 s
    pg.wait_for_function("()=>!APP.looking&&!!APP.d.lat", timeout=20000); dt = time.time() - t1
    pg.evaluate("go('home')"); pg.wait_for_timeout(400); box_v = pg.input_value("#homeAddr")
    check("lookup", dt < 15 and "1200 Ocean Breeze" in box_v, f"the document's address goes through the same lookup, fills the address box and finishes in {dt:.1f}s (< 15 s)", json.dumps([dt, box_v]))
    # the lasting confirmation, then Undo
    pg.evaluate("go('start')"); pg.wait_for_timeout(400)
    keep = pg.inner_text("#v-start .impdone") if pg.is_visible("#v-start .impdone") else ""
    check("found", "answers added from Seaview AHCA License" in keep and "Review them" in keep, f"a lasting confirmation stays on the screen: '{keep.strip()}'")
    pg.context.close()
    pg = page(b, ai={"import": LIC}); fresh(pg); upload_license(pg)
    pg.click('#gbar .gright .btn[data-gmove="1"]'); pg.wait_for_selector("#impToast [data-impundo]", timeout=15000); pg.click("#impToast [data-impundo]"); pg.wait_for_timeout(400)
    check("found", not pg.evaluate("APP.d.name") and not pg.evaluate("APP.d.lic"), "Undo takes the added answers back out")
    pg.context.close()
    # the Add button: lasting confirmation instead of clearing without a trace
    pg = page(b, ai={"import": LIC}); fresh(pg); upload_license(pg)
    pg.click('#v-start [data-imp="apply"]'); pg.wait_for_timeout(1200)
    keep = pg.inner_text("#v-start .impdone") if pg.is_visible("#v-start .impdone") else ""
    check("found", "answers added from Seaview AHCA License" in keep, f"after 'Add N to my plan' the confirmation stays: '{keep.strip()}'")
    pg.context.close()
    print("\n== document address lookup never hangs")
    pg = page(b, ai={"import": LIC}, geo="hang"); fresh(pg); upload_license(pg)
    t1 = time.time(); pg.click('#gbar .gright .btn[data-gmove="1"]'); pg.wait_for_selector("#impToast", timeout=15000)
    pg.wait_for_function("()=>!APP.looking", timeout=25000); dt = time.time() - t1
    pg.evaluate("go('home')"); pg.wait_for_timeout(400); txt = pg.inner_text("#v-home")
    check("lookup", dt <= 21 and "Couldn't finish" in txt and pg.is_visible("[data-lookretry]"), f"a lookup that doesn't answer stops at {dt:.0f}s with 'Couldn't finish the lookup · Try again'", json.dumps([dt, txt[:300]]))
    pg.context.close()

    # =================== 5. REVIEW & SEND: ONE SOURCE OF TRUTH ===================
    print("\n== Review & send never shows contradictory counts")
    pg = page(b); load(pg)
    pg.evaluate("""()=>{const S=APP.rev.answers(),i=S.findIndex(([h,its])=>its.some(x=>/generator/i.test(x[2]||''))),its=S[i][1];APP.d.aiReview={at:'2026-12-01',findings:[{n:its[0][0],level:'stop',issue:'Generator make, model and size are unspecified.',fix:'',sec:i,ah:APP.rev.hash(its[0][2])}],secs:Object.fromEntries(S.map(([h,x])=>[h,APP.rev.hash(x)])),fv:APP.rev.fv(),skipped:0,cnt:{stop:1,fix:0}};APP.refresh()}""")
    def counts(pg):
        return pg.evaluate("""(()=>{const t=document.querySelector('#v-submit').innerText,need=[...t.matchAll(/(\\d+) things? needed before you send|Nothing needed before you send|Check not finished/g)].map(m=>m[0]),rev=(document.querySelector('#revSec')||{}).innerText||'';return {need,checking:/Checking your latest changes|Couldn't finish checking/.test(rev),clean:/found nothing else|No open items/.test(rev),finding:/unspecified/.test(rev)}})()""")
    pg.evaluate("go('power')"); pg.wait_for_timeout(300); pg.fill("#f-genMake", "Kohler 30RCL, 30 kW"); pg.wait_for_timeout(200)
    pg.evaluate("go('submit')"); pg.wait_for_timeout(700)
    c1 = counts(pg)
    # FIX PASS 3: a finding on an answer that has since changed no longer counts; the count shows only current items
    check("review", len(c1["need"]) == 1 and c1["need"][0] == "Nothing needed before you send" and c1["checking"] and not c1["clean"] and not c1["finding"],
          "while updating (or when the AI can't answer): no stale finding counted or shown, one count, never 'found nothing else'", json.dumps(c1))
    pg._ai["review"] = {"json": {"findings": []}}
    pg.click('[data-rev="run"]'); pg.wait_for_function("()=>!/Checking your latest changes/.test((document.querySelector('#revSec')||{}).innerText||'')", timeout=20000); pg.wait_for_timeout(400)
    c2 = counts(pg)
    check("review", c2["need"] == ["Nothing needed before you send"] and c2["clean"] and not c2["checking"], "after the update: one consistent count, and the reviewer agrees", json.dumps(c2))
    pg.context.close()

    # =================== 6. SMALLER ITEMS ===================
    print("\n== smaller items")
    pg = page(b); load(pg)
    pg.evaluate("APP.d.fuel='Piped natural gas';APP.refresh()"); pg.evaluate("go('power')"); pg.wait_for_timeout(300)
    gas_hidden = not pg.is_visible("#f-fuelHrs"); pg.evaluate("APP.d.fuel='Propane';APP.refresh()"); pg.evaluate("go('fire')"); pg.evaluate("go('power')"); pg.wait_for_timeout(300)
    check("small", gas_hidden and pg.is_visible("#f-fuelHrs"), "'Hours of fuel stored on site' is hidden for piped natural gas and shown otherwise")
    pg.evaluate("go('fire')"); pg.wait_for_timeout(300)
    check("small", not pg.is_visible("#f-maps") and pg.evaluate("APP.checks().find(c=>c.k==='maps').ok"), "'Four maps titled by purpose?' is gone and met automatically once the maps exist")
    pg.evaluate("go('locmap')"); pg.wait_for_timeout(400)
    st_ = pg.inner_text("#pmLocSt")
    check("small", "Everything the county asks for is marked" in st_, f"the location map shows the right count on arrival ('{st_}')")
    intro = pg.evaluate("document.documentElement.innerHTML.includes('we draw the escape routes')")
    check("small", not intro, "intro no longer says 'we draw the escape routes'")
    pg.context.close()
    # migration: an old exit on an inside wall is flagged
    pg = page(b); load(pg)
    pg.evaluate("""()=>{const d=APP.d,o=window.SDTEST.oldFloor();o.vec.doors.find(x=>x.id==='d5').ext=true;d.att.floor=o;delete d.att.pm;APP.save()}""")
    pg.reload(); pg.wait_for_timeout(1500); pg.evaluate("go('markup')"); pg.wait_for_timeout(1200)
    ins = pg.evaluate("ATT.PM.S().floors[0].exits.filter(e=>e.inside).length")
    ck = pg.evaluate("ATT.PM.check().find(c=>c.k==='exits')")
    pg.click('[data-pmtool="exits"]'); pg.wait_for_timeout(200); warn = pg.inner_text(".pmside")
    check("small", ins == 1 and not ck["ok"] and "This exit is on an inside wall. Move or remove it." in warn, "migration flags an old exit on an inside wall instead of carrying it over silently", json.dumps([ins, ck]))
    pg.context.close()
    # news checkbox: unchecked for a new account and a new project
    pg = page(b); fresh(pg)
    pg.click("#acctBtn"); pg.wait_for_selector("#acEmail")
    c_new = pg.is_checked("#acOpt")
    em = f"news-{int(time.time())}@example.com"; pg.fill("#acEmail", em); pg.click('[data-ac="start"]'); pg.wait_for_selector("#acCode")
    import urllib.request
    code = [w for w in json.loads(urllib.request.urlopen(U + "/__mail").read())["subject"].split() if w.isdigit()][0]
    pg.fill("#acCode", code); pg.click('[data-ac="code"]'); pg.wait_for_timeout(1500)
    if pg.query_selector('[data-ac="savehere"]'): pg.click('[data-ac="savehere"]'); pg.wait_for_timeout(1000)
    pg.evaluate("document.querySelector('#acctOv')&&document.querySelector('#acctOv').remove()")
    pg.evaluate("window.SDACCT.open('account')"); pg.wait_for_selector("#acOpt2"); c_acct = pg.is_checked("#acOpt2")
    pg.evaluate("document.querySelector('#acctOv').remove()"); pg.reload(); pg.wait_for_timeout(1500)
    pg.evaluate("window.SDACCT.open('account')"); pg.wait_for_selector("#acOpt2"); c_proj = pg.is_checked("#acOpt2")
    acc = json.loads(urllib.request.urlopen(U + "/__get?k=user:" + em).read() or "null") or {}
    check("small", not c_new and not c_acct and not c_proj and not acc.get("optIn"), "'Email me Surveyday news' is unchecked for a new account and stays unchecked after reloading the project", json.dumps([c_new, c_acct, c_proj, acc.get("optIn")]))
    pg.context.close()
    b.close()

print(f"\nRoute taps for the 8-bed plan: {ROUTE_TAPS}")
print("Results:", ", ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()), f"({time.time()-t0:.0f}s)")
sys.exit(1 if any(v[1] for v in RES.values()) else 0)
