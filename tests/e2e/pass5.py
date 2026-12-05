"""REDESIGN FIX PASS 1, builder items (run with tests/e2e/devserver.mjs up):  python3 tests/e2e/pass5.py
  lessons    2.1 lessons learned sits on the Facility step; renewal shows it NEEDED until reviewed
  agree      an agreement with no signed or expiration date is NEEDED, with the one-year note
  steps      contact items 1.6-1.9 count under the Team step; plural document titles read "aren't ready"
  cites      signed-agreement uploads cite Form 5.4 first and the county second; PBC-gas is a site recommendation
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


def needs(pg):
    return pg.evaluate("APP.sendModel().needList.map(x=>({t:x.t,k:x.go||('doc:'+x.open),cite:x.cite,id:x.id}))")


def lessons(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(500)
    f0 = pg.evaluate("APP.qa.steps()[0]")
    ids = [f["id"] for f in f0["f"]]
    check("lessons", f0["t"] == "Facility" and "ll" in ids and "llOk" in ids, "2.1 past history and lessons learned are on the Facility step", ids[-4:])
    pg.evaluate("()=>{APP.d.mode='renew';APP.d.llOk='';APP.d.llOkDate='';APP.d.llEdited='';APP.save();APP.refresh()}"); pg.wait_for_timeout(300)
    n = [x for x in needs(pg) if re.search(r"lessons learned", x["t"], re.I)]
    check("lessons", n and pg.evaluate("k=>APP.stepOfKey(k)", n[0]["k"]) == 0, "renewal: lessons learned is NEEDED and counted on the Facility step", n)
    pg.evaluate("()=>{APP.answer('llOk','Reviewed for this year (no new events)');APP.refresh()}"); pg.wait_for_timeout(300)
    check("lessons", not [x for x in needs(pg) if re.search(r"lessons learned", x["t"], re.I)] and pg.evaluate("APP.d.llOkDate"), "“Reviewed for this year (no new events)” clears it and records the date", pg.evaluate("APP.d.llOkDate"))


def agree(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(500)
    pg.evaluate("()=>{const v=APP.d.vend[0];v.date='';v.exp='';APP.save();APP.refresh()}"); pg.wait_for_timeout(300)
    org = pg.evaluate("APP.d.vend[0].org")
    n = [x for x in needs(pg) if org in x["t"] and "undated" in x["t"]]
    check("agree", n and "Add the signed date (agreements without an expiration date last one year from signing)" in n[0]["t"], "an agreement with no signed or expiration date is NEEDED, with the one-year note", n or org)


def steps(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(500)
    team = pg.evaluate("APP.stepOfKey('team')")
    check("steps", all(pg.evaluate("k=>APP.stepOfKey(k)", f"ans:{n}.4") == team for n in ["1.6", "1.7", "1.9"]) and pg.evaluate("APP.stepOfKey('ans:1.8.3')") == team, "contact items 1.6-1.9 count under the Team step", team)
    t = pg.evaluate("""()=>{const out=[];for(const x of (window.ATT&&ATT.docNeeds?[{title:'Transportation agreements',why:'x'},{title:'Emergency evacuation log',why:'x'}]:[]))out.push(`${x.title} ${/s$/i.test(x.title)&&!/ss$/i.test(x.title)?"aren't":"isn't"} ready`);return out}""")
    src = open(os.path.join(HERE, "../../cemp/index.html")).read()
    check("steps", "aren't\":\"isn't\"" in src and t == ["Transportation agreements aren't ready", "Emergency evacuation log isn't ready"], "plural document titles read “aren't ready”", t)


def cites(b):
    pg = page(b); load(pg, "manual"); pg.wait_for_timeout(500)
    pg.evaluate("()=>{for(const id of Object.keys(APP.d.upSkip||{}))if(id.startsWith('x_sg_'))delete APP.d.upSkip[id];APP.save();APP.refresh()}"); pg.wait_for_timeout(300)
    sg = pg.evaluate("APP.checks().filter(c=>/^up:x_sg_/.test(c.k||'')).map(c=>[c.cite,c.cite2])")
    if not sg:
        sg = pg.evaluate("APP.sendModel().needList.filter(x=>/^up:x_sg_/.test(x.go||'')).map(x=>[x.cite,x.cite2])")
    check("cites", sg and all(a and "5.4" in str(a) for a, _ in sg), "signed-agreement uploads cite Form 3180-5006, 5.4 (Appendix D) first", sg)
    regs = json.load(open(os.path.join(HERE, "../../qa/regulations.json")))
    ids = {i["id"]: i for i in regs["items"]}
    check("cites", "PBC-gas" not in ids and ids.get("SP-gas", {}).get("class") == "SITE POLICY" and ids.get("F-5.4", {}).get("class") == "REGULATION", "PBC-gas is now a site recommendation; Form 5.4 is a regulation")
    check("cites", "within the past year" not in ids["PBC-fire"]["summary"], "PBC-fire says what the county's procedure says (no unsupported one-year rule)", ids["PBC-fire"]["summary"])


SUITES = {"lessons": lessons, "agree": agree, "steps": steps, "cites": cites}
if __name__ == "__main__":
    want = sys.argv[1:] or list(SUITES)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME) if os.path.exists(CHROME) else p.chromium.launch()
        for s in want:
            print(f"== {s}")
            try: SUITES[s](b)
            except Exception as e: check(s, False, "suite crashed", repr(e)[:400])
        b.close()
    print("\nResults: " + " ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()))
    sys.exit(1 if sum(v[1] for v in RES.values()) else 0)
