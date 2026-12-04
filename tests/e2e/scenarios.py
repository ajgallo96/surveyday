"""QA scenarios S01–S12, through the admin QA tools (qa/qa.js), against the devserver.
   node tests/e2e/devserver.mjs &   python3 tests/e2e/scenarios.py [S01,S02,...]

For every scenario:
  1. Load scenario (a fresh TEST project filled through the app's own answer/upload/import functions), within 20 s
  2. runChecks(): every check passes (CI and the QA panel use the same checks; there is no list of tolerated failures),
     with Replay only (any live AI call fails)
  3. Walk every screen with the bottom bar's Continue, then back with Back: no page errors and no AI calls on the way
  4. Reload twice: zero saved-state changes, no AI calls
  5. Load it a second time: the report is identical (Replay mode makes AI answers repeatable)
Writes qa-out/scenarios-<name>.json (used for the CI summary and the admin QA panel).
"""
import json, os, re, sys, time, urllib.request
from playwright.sync_api import sync_playwright

U = os.environ.get("E2E_URL", "http://localhost:8787")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
WORKER = next((p for p in ["/tmp/srvroot/pdfjs/pdf.worker.mjs", os.path.join(ROOT, "node_modules/pdfjs-dist/build/pdf.worker.mjs")] if os.path.exists(p)), None)
J = lambda p: json.loads(urllib.request.urlopen(U + p).read())
IDS = (sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] else [x["id"] for x in json.load(open(os.path.join(ROOT, "qa", "scenarios", "index.json")))])
OUT = os.path.join(ROOT, "qa-out"); os.makedirs(OUT, exist_ok=True)
EMAIL = os.environ.get("QA_EMAIL", "e2e-manual@example.com")
RES = {"passed": 0, "failed": 0, "failures": [], "scenarios": [], "fixed": []}


def check(ok, what, detail=""):
    RES["passed" if ok else "failed"] += 1
    if not ok: RES["failures"].append(what + (f" [{str(detail)[:300]}]" if detail else ""))
    print(("  PASS " if ok else "  FAIL ") + what + (f"  [{str(detail)[:500]}]" if detail and not ok else ""))


def page(b):
    ctx = b.new_context(viewport={"width": 1300, "height": 900}); pg = ctx.new_page(); pg._errs = []
    pg.on("pageerror", lambda e: pg._errs.append(str(e)))
    def rt(r):
        u = r.request.url
        if "pdf.worker" in u and not u.startswith(U) and WORKER: return r.fulfill(status=200, content_type="text/javascript", body=open(WORKER).read())
        return r.continue_() if u.startswith(U) else r.abort()
    pg.route("**/*", rt)
    pg.add_init_script("try{localStorage.setItem('sd-qa-ci','1')}catch(e){}")
    pg.add_init_script("import('/pdfjs/pdf.mjs').then(m=>{m.GlobalWorkerOptions.workerSrc='/pdfjs/pdf.worker.mjs';window.pdfjsLib=m}).catch(()=>{})")
    pg.goto(U + "/cemp/"); pg.wait_for_timeout(400)
    pg.click('[data-start="new"]'); pg.wait_for_timeout(250); pg.click('[data-intro="done"]'); pg.wait_for_timeout(250)
    if pg.is_visible("#ackChk"): pg.check("#ackChk"); pg.click("#ackGo"); pg.wait_for_timeout(250)
    pg.evaluate("localStorage.setItem('sd-saveinfo','1')")
    pg.click("#acctBtn"); pg.wait_for_selector("#acEmail"); pg.fill("#acEmail", EMAIL); pg.click('[data-ac="start"]'); pg.wait_for_selector("#acCode")
    code = [w for w in J("/__mail")["subject"].split() if w.isdigit()][0]
    pg.fill("#acCode", code); pg.click('[data-ac="code"]'); pg.wait_for_timeout(1500)
    if pg.query_selector('[data-ac="savehere"]'): pg.click('[data-ac="savehere"]'); pg.wait_for_timeout(1000)
    pg.evaluate("document.querySelector('#acctOv')&&document.querySelector('#acctOv').remove()")
    pg.wait_for_function("()=>window.__qa", timeout=20000)
    return pg


def load(pg, sid):
    pg.evaluate("()=>{window.__qaDone=null}")
    pg.evaluate(f"__qa.loadScenario('{sid}')")
    pg.wait_for_timeout(2500)
    pg.wait_for_function(f"()=>window.__qa&&__qa.last()&&__qa.last().scenario==='{sid}'", timeout=240000)
    return pg.evaluate("__qa.last()")


def norm(text):
    """a report without the parts that change every run: times, ids, durations, request counts"""
    t = re.sub(r"Surveyday QA report · .*", "", text)
    t = re.sub(r"\n(Performance|Network)\n(  .*\n?)*", "\n", t)
    t = re.sub(r"\b[a-f0-9]{24}\b", "<id>", t)
    t = re.sub(r"scenario loaded in [\d.]+ s", "scenario loaded", t)
    t = re.sub(r"AI replay: .*", "AI replay", t)                                     # a second load reuses files already read
    t = re.sub(r"longest main-thread block \d+ ms", "longest main-thread block", t)
    t = re.sub(r"\b[a-z0-9]{7}\b vs [a-z0-9,]+", "<ids>", t)
    return t.strip()


def fails(L): return sorted(l["group"] + ": " + l["text"] for l in L["lines"] if not l["ok"] and l["kind"] == "fail")


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None)
    t0 = time.time(); pg = page(b)
    for sid in IDS:
        print(f"\n== {sid}")
        try:
            L = load(pg, sid)
        except Exception as e:
            check(False, f"{sid}: loads and produces a report", e); RES["scenarios"].append({"id": sid, "ok": False, "error": str(e)[:200]}); pg.context.close(); pg = page(b); continue
        ms = L["perf"].get("scenarioLoadMs")
        check(ms is not None and ms <= 20000, f"{sid}: loads in 20 s or less ({(ms or 0) / 1000:.1f} s)")
        F = fails(L); new = F; gone = []
        check(not F, f"{sid}: every check passes ({len(L['lines'])} checks)", " | ".join(F))
        if new:
            try: pg.screenshot(path=os.path.join(OUT, f"shot-{sid}.png"), full_page=False)
            except Exception: pass
        if gone: RES["fixed"] += [f"{sid}: {k}" for k in gone]; print("  NOTE now passing, take off qa/known-failures.json: " + " | ".join(gone))
        # walk forward with Continue, then back
        pg.evaluate("APP.go('start')"); pg.wait_for_timeout(300); e0 = len(pg._errs); seen = []; ai0 = pg.evaluate("__qa.log.ai.length")
        def press(sel):
            for _ in range(3):
                loc = pg.locator(sel).first
                if not loc.count(): return False
                try: loc.click(timeout=3000); pg.wait_for_timeout(250); return True
                except Exception: pg.wait_for_timeout(300)
            return False
        for _ in range(22):
            seen.append(pg.evaluate("location.hash.slice(1)"))
            if seen[-1] == "submit": break
            if not (press('#gbar .gright .btn[data-gmove="1"]:not([disabled]):not([aria-disabled="true"])') or press('#gbar [data-skip="1"]')): break
        for _ in range(22):
            if pg.evaluate("location.hash.slice(1)") == "start" or not press('#gbar [data-gmove="-1"]'): break
        ai1 = pg.evaluate("__qa.log.ai.length")
        check(len(pg._errs) == e0 and "submit" in seen and ai1 == ai0, f"{sid}: Continue reaches Review & send and Back returns, with no page errors and no AI calls", json.dumps([seen, pg._errs[e0:][:3], ai1 - ai0]))
        # reload twice: nothing saved changes
        a = pg.evaluate("__qa.snapshot()"); D = []
        for _ in range(2):
            pg.reload(); pg.wait_for_function("()=>window.__qa&&window.APP", timeout=20000); pg.wait_for_timeout(3500)
            for i in range(0, 12): pg.evaluate(f"try{{guideGo({i})}}catch(e){{}}"); pg.wait_for_timeout(120)
            pg.evaluate("APP.go('submit')"); pg.wait_for_timeout(800)
            D += pg.evaluate("([a])=>__qa.diff(a,__qa.snapshot()).map(x=>x.path)", [a]); D += ["AI call after reload"] * pg.evaluate("__qa.log.ai.length")
        check(not D, f"{sid}: two reloads (and visiting every step and Review & send) change nothing saved and call no AI", ", ".join(D[:10]))
        # load again: identical report
        L2 = load(pg, sid)
        same = norm(L["text"]) == norm(L2["text"])
        if not same:
            import difflib
            dd = [x for x in difflib.unified_diff(norm(L["text"]).splitlines(), norm(L2["text"]).splitlines(), lineterm="", n=0) if x[:1] in "+-" and x[:3] not in ("+++", "---")]
        check(same, f"{sid}: a second load gives an identical report (Replay)", "" if same else " | ".join(dd[:6]))
        RES["scenarios"].append({"id": sid, "ok": not new, "fails": F, "new": new, "known": len(F) - len(new), "pct": L["readiness"]["pct"], "perf": L["perf"], "report": L["text"]})
        open(os.path.join(OUT, f"report-{sid}.txt"), "w").write(L["text"])
    b.close()

RES["seconds"] = round(time.time() - t0)
name = os.environ.get("QA_SHARD", "local")
json.dump(RES, open(os.path.join(OUT, f"scenarios-{name}.json"), "w"), indent=1)
print(f"\nResults: scenarios {RES['passed']} passed/{RES['failed']} failed ({RES['seconds']}s)" + (f"\nNow passing (take off the known list): {len(RES['fixed'])}" if RES["fixed"] else ""))
sys.exit(1 if RES["failed"] else 0)
