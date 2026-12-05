"""The fire safety plan and EECP writers inside the builder (run with tests/e2e/devserver.mjs up):
     node tests/e2e/devserver.mjs &  python3 tests/e2e/companion.py
Suites:
  fire      chosen from the Appendix F card; sections in the Life Safety Code's order; CEMP answers reused; drills by
            the State Fire Marshal's rules (legacy unsprinklered: monthly); fire watch every 15 minutes in Palm Beach,
            "as the fire authority directs" elsewhere; every check cites its source; the document has all seven sections
  eecp      cooled area against 20 sq ft x 80% of beds; fuel hours by bed count; square feet per person; policies,
            logs and the resident notice; the county worksheet read back in; long wording kept
  docs      the new documents appear only when the person writes the plan here, so the CEMP's document count is the
            same as before; preview, Word and PDF use the same engine as every CEMP attachment
  privacy   no name, address or person from the founder's own facilities appears anywhere in the code
  phone     the writer fits a 390px phone
  county    each county's published fire plan and EECP items (qa/county_rules.json) show with their sources; the county's
            extra EECP documents and generator details are asked for only there; fire approval currency by county
            (Orange: not within 60 days of expiring; Marion: dated within 12 months); the licensee attestation and the
            consumer-friendly summary are written; county pages and the guides list the same items with source links
"""
import json, os, re, subprocess, sys
from playwright.sync_api import sync_playwright

U = os.environ.get("E2E_URL", "http://localhost:8787")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES = {}
def check(suite, ok, what, detail=""):
    RES.setdefault(suite, [0, 0])[0 if ok else 1] += 1
    print(("  PASS " if ok else "  FAIL ") + f"[{suite}] {what}" + (f"  [{str(detail)[:400]}]" if detail and not ok else ""))

BASE = {"ack": {"v": "2026-12-04"}, "started": True, "mode": "renew", "name": "Sample Palms Assisted Living", "addr": "410 Sample Palm Way", "city": "Lake Worth Beach",
        "zip": "33460", "county": "Palm Beach", "beds": 16, "stories": 1, "constr": "CBS (concrete block)", "built": 1988, "fireAHJ": "Palm Beach County Fire Rescue",
        "gen": "Portable", "genMake": "Sample 7500 W", "fuel": "Propane", "fuelHrs": 48, "cooled": 600}

def open_(b, data, w=1300, h=900):
    ctx = b.new_context(viewport={"width": w, "height": h}); p = ctx.new_page(); p._errs = []
    p.on("pageerror", lambda e: p._errs.append(str(e)))
    p.route("**/*", lambda r: r.continue_() if r.request.url.startswith(U) else r.abort())
    p.goto(U + "/cemp/"); p.evaluate("d=>localStorage.setItem('cemp-builder-v2',JSON.stringify({d,sample:false}))", data)
    p.goto(U + "/cemp/"); p.wait_for_function("()=>window.CPB&&window.CP", timeout=15000); p.wait_for_timeout(600)
    return p

def go(p, v): p.evaluate("v=>CPB.go(v)", v); p.wait_for_timeout(500)
def setv(p, k, v):
    p.evaluate("([k,v])=>{const e=document.querySelector('[data-cp=\"'+k+'\"]');e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}))}", [k, v]); p.wait_for_timeout(150)
checks = lambda p: p.eval_on_selector_all(".cpchk li", "a=>a.map(l=>[l.className,l.firstChild.textContent,l.querySelector('small').textContent])")


def fire(b):
    p = open_(b, BASE)
    p.evaluate("CPB.go('plan')"); p.wait_for_timeout(300)
    p.evaluate("()=>{const s=window.APP.qa.steps().findIndex(x=>x.t==='Training and drills');CPB.go('plan');}")
    # the Appendix F card offers writing it here, which opens the writer
    p.evaluate("()=>{const b=document.createElement('button');b.dataset.ppath='fire|write';document.body.appendChild(b);b.click()}"); p.wait_for_timeout(700)
    check("fire", p.evaluate("CPB.VIEW") == "fireplan" and p.evaluate("CPB.planPath('fire')") == "write", "choosing 'Write my fire safety plan with Surveyday' opens the writer", p.evaluate("CPB.VIEW"))
    heads = p.eval_on_selector_all(".cpsec h2", "a=>a.map(x=>x.textContent)")
    want = ["Facility and fire authority", "1. Reporting emergencies", "2. Occupant and staff response", "3. Evacuation, relocation and shelter-in-place", "4. Elevators", "5. Fire drills and training", "6. Fire protection systems", "7. Other items your fire authority requires", "Approval"]
    check("fire", heads == want, "the sections follow the Life Safety Code's emergency plan contents (4.8.2.1)", heads)
    check("fire", p.input_value("[data-cp=beds]") == "16" and p.input_value("[data-cp=fireAHJ]") == "Palm Beach County Fire Rescue" and "shared with your CEMP" in p.inner_text("#v-fireplan"), "answers the CEMP already has are reused, and marked as shared")
    C = checks(p)
    check("fire", C and all(("Source:" in s) or ("Surveyday recommendation" in s) for _, _, s in C), "every check names its source or says it's a Surveyday recommendation", C)
    check("fire", any("Fire plan approved by your fire department before the CEMP is submitted" in t for _, t, _ in C), "Palm Beach County's own fire plan requirement is listed")
    setv(p, "fp_spr", "Not sprinklered"); setv(p, "fp_legacy", "Yes")
    t = p.input_value("[data-cp=fp_drills]")
    check("fire", "every month (twelve a year, four on each shift)" in t and any("12 a year" in x[1] and "69A-40.036" in x[2] for x in checks(p)), "an unsprinklered legacy facility drills every month (Rule 69A-40.036)", t[:120])
    setv(p, "fp_spr", "NFPA 13D residential sprinklers"); setv(p, "fp_legacy", "No")
    t = p.input_value("[data-cp=fp_drills]")
    check("fire", "at least six times a year" in t and "two at night" in t, "other facilities: six a year, two at night (NFPA 101, Rule 69A-40.038)", t[:120])
    w = p.input_value("[data-cp=fp_watch]")
    check("fire", "every 15 minutes, 24 hours a day" in w and any("Fire Watch Requirements" in x[2] for x in checks(p)), "Palm Beach fire watch: patrols every 15 minutes, citing Fire Rescue's requirements", w[:160])
    for k, v in [("fp_exit1", "Front door"), ("fp_exit2", "Rear sliding door"), ("fp_meet", "Across the street"), ("fp_sipRooms", "Interior hallway"), ("fp_elev", "No elevators"), ("fp_shifts", "7a-3p, 3p-11p, 11p-7a")]:
        setv(p, k, v)
    sip = p.input_value("[data-cp=fp_sip]")
    check("fire", "Interior hallway" in sip and "away from windows and exterior doors" in sip and "account for everyone" in sip, "the shelter-in-place procedure uses the facility's own safe rooms", sip[:160])
    p.click("[data-cpdoc=fireplan]"); p.wait_for_timeout(900)
    doc = p.inner_text("#paper")
    order = [doc.find(x) for x in ["Section 1 · Reporting emergencies", "Section 2 · Occupant and staff response", "Section 3 · Evacuation, relocation and shelter-in-place", "Section 4 · Elevators", "Section 5 · Fire drills and training", "Section 6 · Fire protection systems", "Section 7 · Other items required by the fire authority"]]
    check("fire", all(i >= 0 for i in order) and order == sorted(order) and "Fire Safety Plan (Emergency Action Plan)" in doc and "no elevators" in doc.lower() and "Front door" in doc, "the written plan has all seven sections in order, with the facility's own answers", order)
    check("fire", p.is_visible("#wsWord") and p.is_visible("#wsPrint"), "it prints, saves as PDF and downloads as Word like every CEMP document")
    p.click("#wsClose"); p.wait_for_timeout(200)
    p2 = open_(b, {**BASE, "county": "Broward", "fireAHJ": "Sample Fire Rescue"}); go(p2, "fireplan")
    w2 = p2.input_value("[data-cp=fp_watch]")
    check("fire", "as often as the fire authority directs" in w2 and "15 minutes" not in w2, "outside Palm Beach the fire watch interval is the fire authority's", w2[:120])
    check("fire", not p._errs and not p2._errs, "no script errors", p._errs + p2._errs)


def eecp(b):
    p = open_(b, {**BASE, "cooled": 200}); go(p, "eecpplan")
    C = checks(p)
    cool = [c for c in C if "Cooled area at least" in c[1]]
    check("eecp", cool and cool[0][0] == "stop" and "260 sq ft" in cool[0][1] and "59A-36.025(1)(a)" in cool[0][2], "16 beds need at least 260 sq ft (20 sq ft x 13 residents, 80% of beds); 200 is flagged", cool)
    p.evaluate("()=>{CPB.d.cooled=600;CPB.d.beds=17;CPB.save();CP.render('eecpplan')}"); p.wait_for_timeout(200)
    C = checks(p); fuel = [c for c in C if "hours of fuel" in c[1]]
    check("eecp", fuel and fuel[0][0] == "stop" and "72 hours" in fuel[0][1] and "59A-36.025(1)(b)" in fuel[0][2], "17 beds need 72 hours of fuel; 48 is flagged", fuel)
    setv(p, "ee_people", "40")
    pp = [c for c in checks(p) if "sq ft per person" in c[1]]
    check("eecp", pp and pp[0][0] == "stop", "40 people in 600 sq ft is flagged (15 sq ft each, 20 needed)", pp)
    p.check("[data-cpm=ee_powers][value='Air conditioning or spot coolers']"); p.wait_for_timeout(150)
    check("eecp", p.evaluate("CPB.d.ee_powers").startswith("Air conditioning"), "the generator's loads are saved from the checkboxes")
    setv(p, "ee_first", "Yes")
    check("eecp", any("5 business days" in c[1] and "59A-36.025(8)" in c[2] for c in checks(p)), "a first submission reminds them to notify residents in writing within 5 business days")
    p.click("[data-cpdoc=eecpatt]"); p.wait_for_timeout(900)
    doc = p.inner_text("#paper")
    check("eecp", all(x in doc for x in ["Emergency Power: Policies and Procedures", "Cooled Area Temperature Log", "Generator Maintenance and Testing Log", "Dear Resident and Representative"]) and "Rule 59A-36.025" in doc, "the generator policy, temperature log, maintenance log and resident notice are written for them")
    p.click("#wsClose"); p.click("[data-cpdoc=eecpplan]"); p.wait_for_timeout(900)
    doc = p.inner_text("#paper")
    order = [doc.find(f"{i}. ") for i in range(1, 9)]
    check("eecp", all(i >= 0 for i in order) and order == sorted(order) and "Required minimum" in doc, "the EECP follows the county worksheet's eight sections", order)
    sample = """Is the facility:
Stand-alone single story building
What kind of equipment will be used to cool the facility?
Spot Cooler(s)
How many people (residents and staff) do you plan to locate in this cooled space/area? (Please keep in mind the required square footage requirements per person for your facility type.)
6
Will there be beds available in the cooled area?
Yes
Describe how you will ensure the facility does not exceed the required temperature and how the facility and residents will be monitored:
Thermometers are checked every 2 hours during an outage and the readings are logged by the person in charge on every shift.
6.Policies and Procedures
Where is the carbon monoxide alarm(s) located within the facility?
In each bedroom hall and the living room."""
    F = p.evaluate("t=>CPB.eecpFields(t)", sample)
    check("eecp", F.get("ee_cool") == "Spot Cooler(s)" and F.get("ee_people") == "6" and F.get("ee_beds") == "Yes" and "every 2 hours" in F.get("ee_monitor", "") and F.get("ee_coLoc", "").startswith("In each bedroom"), "last year's county worksheet is read back in, question by question", F)
    N = p.evaluate("t=>[CPN.ee_cool('Spot Cooler(s)'),CPN.ee_bldg('Stand-alone single story building'),CPN.fp_spr('NFPA 13D centrally located'),CPN.fp_elev('do not contain elevators'),CPN.ee_people('6 people')]")
    check("eecp", N == ["Portable spot coolers", "Stand-alone single-story building", "NFPA 13D residential sprinklers", "No elevators", "6"], "what a document says becomes the form's own choices, never a guess", N)
    check("eecp", not p._errs, "no script errors", p._errs)


def docs(b):
    p = open_(b, BASE)
    ids = p.evaluate("window.ATT.items().map(x=>x.id)")
    check("docs", not any(i in ids for i in ["fireplan", "firelogs", "eecpplan", "eecpatt"]), "without choosing to write them, the CEMP's documents are unchanged", ids)
    p.evaluate("()=>{CPB.d.planPath={fire:'write',eecp:'write'};CPB.save()}")
    ids = p.evaluate("window.ATT.items().map(x=>x.id)")
    check("docs", all(i in ids for i in ["fireplan", "firelogs", "eecpplan", "eecpatt"]), "writing them here adds the plans and their logs to Documents", ids)
    p.evaluate("()=>{CPB.d.fp_shifts='Day, Evening, Night';CPB.save()}"); go(p, "dates"); p.wait_for_timeout(600)
    t = p.inner_text("#v-dates")
    check("docs", t.count("Fire drill") >= 6 and "at night" in t and "Generator test under load" in t, "the drill months and the monthly generator test go on Dates, for reminders", t[:300])
    fn = p.evaluate("window.ATT.items().filter(x=>/plan|logs|eecpatt/.test(x.id)).map(x=>x.file)")
    check("docs", any("F - Fire Safety Plan" in f for f in fn) and any("G - EECP" in f for f in fn), "file names follow the CEMP's appendix naming", fn)


def privacy():
    sys.path.insert(0, os.path.dirname(__file__)); from privacy_terms import scan
    hits = scan(ROOT)
    check("privacy", not hits, "no facility name, address, phone or person from the founder's own plans appears in the code or the site", hits[:10])


def phone(b):
    p = open_(b, BASE, 390, 800); go(p, "fireplan")
    w = p.evaluate("document.documentElement.scrollWidth")
    check("phone", w <= 391, "the fire plan writer fits a phone", w)
    go(p, "eecpplan"); w = p.evaluate("document.documentElement.scrollWidth")
    check("phone", w <= 391, "the EECP writer fits a phone", w)


def county(b):
    import datetime
    CR = json.load(open(os.path.join(ROOT, "qa/county_rules.json")))
    names = {c["n"] for c in json.loads(subprocess.run(["node", "-e", "global.window={};require('./snapshot/counties.js');console.log(JSON.stringify(window.SD_COUNTIES))"], cwd=ROOT, capture_output=True, text=True).stdout)}
    bad = [k for k in CR["counties"] if k not in names]
    rows = [r for c in CR["counties"].values() for key in ("fire", "eecp", "other") for r in c[key]]
    check("county", not bad and rows and all(len(r) == 3 and r[2].startswith("https://") and r[1] for r in rows), "every county item names its source document and links it", bad)
    today = datetime.date.today(); iso = lambda d: d.isoformat()
    # Lake: the county's EECP items and documents
    p = open_(b, {**BASE, "county": "Lake", "city": "Sample", "ee_docs": "Floor plan with the cooled area outlined"}); go(p, "eecpplan")
    panel = p.inner_text(".cpjur")
    check("county", "Lake County" in panel and "property map" in panel and p.eval_on_selector_all(".cpjur a[href*='lakecountyfl.gov']", "a=>a.length") >= 1, "Lake: the county's EECP requirements are listed with links to its documents", panel[:300])
    opts = p.eval_on_selector_all("[data-cpm=ee_docs]", "a=>a.map(x=>x.value)")
    check("county", any("Site or property map" in o for o in opts) and any("Carbon monoxide alarm locations" in o for o in opts), "Lake: its extra documents are offered to tick", opts)
    C = checks(p); site = [x for x in C if "Site or property map" in x[1]]
    check("county", all(("Source:" in x[2]) or ("Surveyday recommendation" in x[2]) for x in C) and not any("Palm Beach" in x[2] for x in C), "outside Palm Beach every EECP check still names a source, and none cites Palm Beach's worksheet", [x for x in C if "Palm Beach" in x[2] or "Source" not in x[2]])
    check("county", site and site[0][0] == "warn" and "Lake County, Emergency Power Plan Criteria" in site[0][2], "Lake: a missing property map is flagged, citing Lake's criteria", site)
    p.evaluate("()=>{const e=[...document.querySelectorAll('[data-cpm=ee_docs]')].find(x=>x.value.startsWith('Site or property map'));e.checked=true;e.dispatchEvent(new Event('change',{bubbles:true}))}"); p.wait_for_timeout(300)
    site = [x for x in checks(p) if "Site or property map" in x[1]]
    check("county", site and site[0][0] == "ok", "ticking it clears the flag", site)
    check("county", not p.query_selector("[data-cp=ee_serial]") and not p.query_selector("[data-cp=ee_meter]"), "Lake isn't asked Pinellas's or Collier's generator details")
    check("county", p.query_selector("[data-cp=ee_zone]") is not None and p.query_selector("[data-cp=ee_licensee]") is not None, "AHCA's sample format: evacuation zone and the licensee who signs the attestation")
    setv(p, "ee_zone", "No"); setv(p, "ee_licensee", "Sample Owner"); setv(p, "ee_licTitle", "Managing member")
    p.click("[data-cpdoc=eecpplan]"); p.wait_for_timeout(900); doc = p.inner_text("#paper")
    check("county", "Licensee attestation" in doc and "Sample Owner" in doc and "In a mandatory evacuation zone" in doc, "the plan ends with the licensee's attestation and states the evacuation zone", doc[-400:])
    p.click("#wsClose"); p.wait_for_timeout(200)
    p.click("[data-cpdoc=eecpatt]"); p.wait_for_timeout(900); doc = p.inner_text("#paper")
    check("county", "Summary for Residents and Families" in doc and "59A-36.025(3)(c)" in doc, "a consumer-friendly summary for AHCA is written (Rule 59A-36.025(3)(c))")
    p.click("#wsClose")
    # Pinellas and Collier: their generator details
    p2 = open_(b, {**BASE, "county": "Pinellas"}); go(p2, "eecpplan")
    shown = [k for k in ["ee_serial", "ee_kw", "ee_volts", "ee_nfpa110", "ee_genLoc"] if p2.query_selector(f"[data-cp={k}]")]
    check("county", len(shown) == 5 and "ee_serial" in p2.evaluate("CP.missing('eecp')"), "Pinellas asks each generator's serial, output, voltage, NFPA 110 level and location", shown)
    p3 = open_(b, {**BASE, "county": "Collier"}); go(p3, "eecpplan")
    C3 = checks(p3)
    check("county", all(p3.query_selector(f"[data-cp={k}]") for k in ["ee_meter", "ee_burn", "ee_3p"]) and any("Third-party compliance letter" in x[1] for x in C3), "Collier asks the meter number, burn rate and third-party contact, and flags the yearly third-party letter", [x[1] for x in C3])
    # Fire approval currency by county
    p4 = open_(b, {**BASE, "county": "Orange", "fireAHJ": "Sample Fire", "fireStatus": "Approved", "fireDate": iso(today - datetime.timedelta(days=330)), "submit": iso(today)}); go(p4, "fireplan")
    o = [x for x in checks(p4) if "60 days" in x[1]]
    check("county", o and o[0][0] == "stop" and "Orange County" in o[0][2], "Orange: an approval expiring within 60 days of submitting stops it, citing Orange's page", o)
    p5 = open_(b, {**BASE, "county": "Marion", "fireAHJ": "Sample Fire", "fireStatus": "Approved", "fireDate": iso(today - datetime.timedelta(days=400)), "submit": iso(today)}); go(p5, "fireplan")
    m = [x for x in checks(p5) if "last 12 months" in x[1]]
    check("county", m and m[0][0] == "stop" and "Marion County" in m[0][2], "Marion: an approval letter older than 12 months is flagged, citing Marion's check-off list", m)
    p6 = open_(b, {**BASE, "county": "Hillsborough", "fireAHJ": "Sample Fire"}); go(p6, "fireplan")
    check("county", any("inspection report isn't accepted" in x[1] for x in checks(p6)) and "Plant City" in p6.inner_text(".cpjur"), "Hillsborough: the inspection report isn't accepted for the approval, and the city fire marshals are named")
    p7 = open_(b, {**BASE, "county": "Baker", "fireAHJ": ""}); go(p7, "fireplan"); j = p7.inner_text(".cpjur")
    go(p7, "eecpplan"); j2 = p7.inner_text(".cpjur")
    check("county", "haven't found anything" in j and "Email" in j and "haven't found anything" in j2, "a county with nothing published says so, and offers an email to the fire marshal", j[:200])
    errs = sum((x._errs for x in [p, p2, p3, p4, p5, p6, p7]), [])
    check("county", not errs, "no script errors", errs)
    # the public pages say the same thing
    import urllib.request
    get = lambda path: urllib.request.urlopen(U + path).read().decode()
    lake, baker, eg, fg = get("/counties/lake-county/"), get("/counties/baker-county/"), get("/eecp/"), get("/fire-plan/")
    check("county", "Fire safety plan and EECP in Lake County" in lake and "lakecountyfl.gov/DocumentCenter/View/339" in lake, "Lake's county page lists its fire plan and EECP items with source links")
    check("county", "Fire safety plan and EECP in Baker County" in baker and "doesn't publish fire plan items" in baker, "a county page with nothing published says so")
    check("county", "Collier County" in eg and "third party" in eg.lower() and "Okaloosa County" in fg and "myokaloosa.gov" in fg, "the EECP and fire plan guides list what each county adds, with sources")

if __name__ == "__main__":
    want = sys.argv[1:] or ["fire", "eecp", "docs", "privacy", "phone", "county"]
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=CHROME)
        for n in want:
            print("==", n)
            try: globals()[n]() if n == "privacy" else globals()[n](b)
            except Exception as e: check(n, False, "suite crashed", repr(e)[:400])
        b.close()
    print("\nResults: " + " ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()))
