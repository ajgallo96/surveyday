"""Writes qa/scenarios/S01–S13.json. Run from the repo root:  python3 qa/tools/make_scenarios.py
Every scenario is complete on its own: it starts from an EMPTY test project and sets every field it needs (no base
file, nothing inherited from the built-in sample's name, beds, evacuees or vendors). The answers that are the same for
every facility (team, hazards, supplies, training) come from COMMON below; dates are written "{d-80}" (80 days before
the day the scenario loads) so agreements stay current. The QA loader fills a fresh test project through the app's own
answer, upload and import functions, then runs the checks.

Scenario fields
  title, mode           "new" or "renew"
  answers               {field: value}
  rows                  {team|vend|tveh|ex|ll: [...]}
  fillBlanksOnly        renewals: these answers fill only what last year's plan left blank
  fillExclude           [regex] answers never filled (renewals: agreements must come from last year's plan alone)
  renewal               a fixture brought in through "Bring last year's plan"
  uploads               [{slot, fixture}] each through that slot's normal upload; attachLater: [slot ids] "I'll attach it myself"
  floors                [{fixture, exits: "truth", routes: "auto"}], or "skip" (Skip for now on the floor plan)
  routes, locmap        true: build the routes (map services are replayed in test projects) and place the location map pins
  builtin               "uploads": the existing "Load test facility · with uploads" instead of the steps above
  probes                [{set: {...}, mustFlag, mustNotFlag, needed}] tried after loading, then put back ("tveh[0].sdate" sets a card field)
  expected              pct / pctMax / needed (from the answers) / neededAll (everything Review & send counts) / worth,
                        mustFlag / mustNotFlag (regex over open items), zones, text {must, mustNot}, accuracy, reviewer, vehicles
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "scenarios"); os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    if f.startswith("_base"): os.remove(os.path.join(OUT, f))

IDENT = {"name": "Seagrape Gardens ALF", "short": "Seagrape Gardens", "addr": "1200 Seagrape Way", "city": "West Palm Beach", "zip": "33409", "county": "Palm Beach",
         "ph": "561-555-0100", "ph24": "561-555-0199", "lic": "AL13579", "licExp": "{d+500}", "licensee": "Seagrape Gardens LLC", "licCell": "561-555-0101", "licEmail": "owner@example.com", "spec": "None"}
COMMON = {
 "mode": "new", "started": True, "ack": True,
 "zone": "None", "flood": "X", "epz": "Within the 50-mile emergency planning zone", "built": 1999, "constr": "Concrete block (CBS)", "reno": "No", "dial": 0, "noElec": "No",
 "roadN": "45th St, 0.6", "roadS": "Palm Beach Lakes Blvd, 1.7", "roadE": "Australian Ave, 1.6", "roadW": "Military Trail, 1.5", "hwy": "I-95, 0.9 mi east", "railFEC": "2.2", "railFECDir": "east", "railTri": "0.9", "railTriDir": "east",
 "police": "West Palm Beach Police Department", "policePh": "561-822-1600", "hospital": "St. Mary's Medical Center", "fireStn": "West Palm Beach Fire Rescue Station 3",
 "wc": 1, "dem": 1, "oxy": 0, "mh": 0, "selfSuf": 1, "interp": "No",
 "minStaff": 2, "days": 7, "water": 2, "storage": "Locked supply room; administrator and alternate have keys",
 "gen": "Permanent standby", "genMake": "Generac RG022, 22 kW", "genCover": "Entire facility", "cooled": "Entire facility",
 "fuel": "Propane", "fuelHrs": "96", "eecp": "{d-60}", "eecpStatus": "Approved", "eecpTemp": "81", "fireAHJ": "West Palm Beach Fire Rescue", "fireDate": "{d-120}", "fireStatus": "Approved", "fireExits": "2", "fireInsp": "{d-120}",
 "host1": "Palm Haven Assisted Living", "host1Street": "4500 Okeechobee Blvd", "host1City": "West Palm Beach", "host1Zip": "33417", "host1Addr": "4500 Okeechobee Blvd, West Palm Beach, FL 33417",
 "host1Ph": "561-555-0300", "host1Adm": "Chris Lane", "host1Lic": "AL24680", "host1Date": "{d-90}", "host1Ok": "Yes",
 "host2": "Coral Palms ALF", "host2Street": "2240 W Woolbright Rd", "host2City": "Boynton Beach", "host2Zip": "33426", "host2Addr": "2240 W Woolbright Rd, Boynton Beach, FL 33426",
 "host2Ph": "561-555-0310", "host2Adm": "Sam Ortiz", "host2Lic": "AL24681", "host2Date": "{d-90}", "host2Ok": "Yes",
 "evacHrs": 3, "relocMin": 8, "transWc": "Yes", "receive": "No",
 "famShelter": "Activity room", "liaison": "Casey Lee", "dev": "Jordan Rivera", "hfrs": "Casey Lee", "hfrsProof": "Yes", "alert": "Yes", "alertDate": "{d-200}",
 "trainBy": "Jordan Rivera, administrator", "trainMonth": "May", "maps": "Yes", "appr": "{d-300}", "planExp": "{d+65}",
}
TEAM = [{"name": "Jordan Rivera", "title": "Administrator", "role": "Incident commander (administrator)", "phone": "561-555-0101", "email": "jordan@example.com", "home": "12 Oak St, Jupiter, FL 33458", "onsite": "Yes"},
        {"name": "Casey Lee", "title": "Resident Care Director", "role": "Alternate incident commander", "phone": "561-555-0102", "email": "casey@example.com", "home": "40 Pine Ave, Lake Park, FL 33403", "onsite": "Yes"},
        {"name": "Morgan Diaz", "title": "Med Tech", "role": "Records and medication coordinator", "phone": "561-555-0103", "email": "morgan@example.com", "home": "9 Palm Ct, Riviera Beach, FL 33404", "onsite": "Yes"}]
def V(role, org, n, date="{d-70}", qty=""):
    return {"role": role, "org": org, "contact": "Dispatch", "phone": f"561-555-04{n:02d}", "date": date, "ok": "Yes", "addr": f"{100 + n} Industrial Way, Riviera Beach, FL 33404", "qty": qty}
VEND = [V("Generator service", "Gulfstream Generator Co", 10, qty="2 services a year"), V("Fuel supplier", "Atlantic Fuel Supply", 20, qty="500 gallons within 24 hours"),
        V("Food and water", "Lakeside Food Service", 30, qty="7 days"), V("Pharmacy", "Okeechobee Pharmacy", 40, qty="7 days of early refills")]
EX = [{"month": "January", "type": "Tabletop exercise"}, {"month": "June", "type": "Functional exercise"}, {"month": "September", "type": "Fire drill"}]
LL = [{"date": "October 2024", "event": "Hurricane Milton", "lesson": "Tornado warnings came fast.", "action": "Added a tornado shelter-in-place drill."}]
TRANSCO = {"trans": "Contracted transport company", "transName": "Sunshine Medical Transport", "transAddr": "100 Main St, Lake Park, FL 33403", "transPh": "561-555-0900", "transDate": "{d-80}"}
NOTRANS = {"transName": "", "transAddr": "", "transPh": "", "transDate": "", "transExp": ""}

def card(kind, vm, seats, wc="No", plate="QA0000", **kw):
    src = {"co": "Contracted company", "staff": "Staff-owned (personal vehicle)", "fac": "Facility-owned"}[kind]
    return {"src": src, "vy": "2021", "vm": vm, "plate": plate, "seats": str(seats), "wc": wc, "ins": "Progressive, expires June 21, 2027", **kw}

def facility(beds, extra=None, vend=None, tveh=None):
    a = {**COMMON, **IDENT, "beds": beds, "avg": max(1, beds - 1)}
    a.update(extra or {})
    rows = {"team": TEAM, "vend": vend if vend is not None else VEND, "ex": EX, "ll": LL}
    if tveh is not None: rows["tveh"] = tveh
    return a, rows

TRIPS = r"trips"
NOTREADY_T = r"^Transportation agreements isn't ready"
NOTREADY_L = r"^Location map isn't ready"
FUELH = r"hours of fuel"
AGREE = r"transportation agreement|staff vehicle agreement"
VANS = [lambda: card("co", "Ford Transit wheelchair van", 8, "Yes"), lambda: card("co", "Chevrolet Express van", 10)]
S = {}
def sc(id, title, a, rows, **kw): S[id] = {"id": id, "title": title, "answers": a, "rows": rows, **kw}

a, r = facility(4, {"fuel": "Piped natural gas", "fuelHrs": "", "gasBackup": "Evacuate residents under this plan", "genCover": "Cooled area and essential circuits", "cooled": "80", "trans": "Facility-owned vehicle", **NOTRANS,
                    "fireDate": "", "fireAHJ": "", "fireStatus": "", "fireInsp": "", "eecp": "", "eecpStatus": ""},
                vend=[x for x in VEND if x["role"] != "Fuel supplier"], tveh=[card("fac", "Toyota Sienna minivan", 6)])
sc("S01", "New, 4 beds, natural gas, not receiving, typed only, floor plan skipped (approved fire plan and EECP uploaded: nothing else needed)", a, r, mode="new", floors="skip", routes=True, locmap=True, attachLater=["*"],
   uploads=[{"slot": "fire_letter", "fixture": "fire-approval-letter.pdf"}, {"slot": "eecp_letter", "fixture": "eecp-approval-letter.pdf"}, {"slot": "hfrs", "fixture": "hfrs-screenshot.png"}],
   expected={"needed": 0, "neededAll": 0, "mustNotFlag": [FUELH, r"floor plan|maps"], "text": {"mustNot": [r"Additional Residents", r"\ba 8\b"]}})

a, r = facility(16, {"fuel": "Diesel", "fuelHrs": "48", **TRANSCO}, tveh=[f() for f in VANS])
sc("S02", "New, 16 beds, diesel 48 hours (the fuel boundary; 47 must fail)", a, r, mode="new", attachLater=["*"],
   probes=[{"set": {"fuelHrs": "47"}, "mustFlag": [FUELH]}], expected={"mustNotFlag": [FUELH, TRIPS, NOTREADY_T, NOTREADY_L]})

a, r = facility(17, {"fuel": "Diesel", "fuelHrs": "72", **TRANSCO}, tveh=[f() for f in VANS])
sc("S03", "New, 17 beds, diesel 72 hours (71 must fail)", a, r, mode="new", attachLater=["*"],
   probes=[{"set": {"fuelHrs": "71"}, "mustFlag": [FUELH]}], expected={"mustNotFlag": [FUELH, TRIPS, NOTREADY_T, NOTREADY_L]})

a, r = facility(24, {"stories": 2, "receive": "Yes", "receiveN": 6, "fireExits": "2", **TRANSCO, "trans": "Facility vehicles plus contracted buses"},
                tveh=[card("fac", "Ford Transit van", 8, "Yes", "QA1001"), card("co", "Blue Bird bus", 14, "No", "QA2002")])
sc("S04", "New, 24 beds, 2 floors, receiving 6, owned van + contracted bus: 22 seats for 24 beds asks for trips and time", a, r, mode="new", attachLater=["*"],
   floors=[{"fixture": "plan-2floor-1.png", "exits": "truth", "routes": "auto"}, {"fixture": "plan-2floor-2.png", "exits": "truth", "routes": "auto"}],
   probes=[{"set": {"trips": "2", "evacHrs": "4"}, "mustNotFlag": [TRIPS]}],
   expected={"mustFlag": [TRIPS], "mustNotFlag": [r"^Your vehicles carry", NOTREADY_T, NOTREADY_L], "zones": [{"floor": 0, "max": 1}, {"floor": 1, "max": 1}]})

a, r = facility(16, {"zone": "A", "flood": "AE", "fireExits": "2", **TRANSCO}, tveh=[f() for f in VANS])
sc("S05", "New, coastal evacuation zone A, flood zone AE, one floor with an L-shaped corridor (must be 1 zone)", a, r, mode="new", attachLater=["*"],
   floors=[{"fixture": "plan-L.png", "exits": "truth", "routes": "auto"}], expected={"zones": [{"floor": 0, "exact": 1}], "text": {"must": [r"[Zz]one A"]}, "mustNotFlag": [NOTREADY_T, NOTREADY_L]})

a, r = facility(16, {"fireExits": "3", **TRANSCO}, tveh=[f() for f in VANS])
sc("S06", "New, one floor with a T-shaped corridor (3 zones at most, every hall routed, no route through a wall)", a, r, mode="new", attachLater=["*"],
   floors=[{"fixture": "plan-T.png", "exits": "truth", "routes": "auto"}], expected={"zones": [{"floor": 0, "max": 3}]})

a, r = facility(6, {"fuel": "Propane", "fuelHrs": "72", "trans": "Facility-owned vehicle", **NOTRANS}, tveh=[card("fac", "Ford Transit van", 8, "Yes")])
sc("S07", "New, facility-owned vehicles only (no agreement required anywhere)", a, r, mode="new", attachLater=["x_hfrs"], expected={"mustNotFlag": [FUELH, AGREE, TRIPS]})

a, r = facility(26, {"receive": "No", **TRANSCO}, tveh=[f() for f in VANS])
sc("S08", "New, contracted transport only: 18 seats for 26 beds asks for trips and time, no seat-count blocker", a, r, mode="new", attachLater=["*"],
   probes=[{"set": {"trips": "2", "evacHrs": "5"}, "mustNotFlag": [TRIPS], "needed": 0}], expected={"mustFlag": [TRIPS], "mustNotFlag": [r"^Your vehicles carry", NOTREADY_T, NOTREADY_L]})

REN = dict(mode="renew", attachLater=["*"], fillBlanksOnly=True, fillExclude=[r"^trans(Name|Addr|Ph|Date|Exp)$", r"^host[12](Date|Exp|Ok)?$", r"^vend$", r"^tveh$", r"^hfrs(Proof)?$"])
a, r = facility(16, {"mode": "renew", "llOk": "Reviewed for this year (no new events)", **TRANSCO})
sc("S09", "Renewal: last year's plan with dates written 3 ways and one reversed signed/expires pair", a, r, renewal="prior-cemp-dates.pdf", **REN,
   probes=[{"set": {"llOk": ""}, "mustFlag": [r"lessons learned"]}],
   expected={"accuracy": True, "mustFlag": [r"look reversed"], "neededCited": {r"lessons learned": "PBC-lessons"}} if False else {"accuracy": True, "mustFlag": [r"look reversed"]})
a, r = facility(16, {"mode": "renew", "llOk": "Reviewed for this year (no new events)", **TRANSCO})
sc("S10", "Renewal: one agreement expired, one expiring within 60 days, HFRS registered without a screenshot", a, r, renewal="prior-cemp-expired.pdf", **{**REN, "attachLater": ["*", "!x_hfrs"]},
   probes=[{"set": {"llOk": ""}, "mustFlag": [r"lessons learned"]}],
   expected={"accuracy": True, "mustFlag": [r"ran out on Jul 1, 2025", r"Coastal Diesel Supply's agreement runs out on .*within 60 days of your planned submission", r"registration screenshot"], "mustNotFlag": [r"Coastal Diesel Supply.*ran out", r"^Recommended: renew"],
             "neededCited": {r"within 60 days of your planned submission": "PBC-60"}})
a, r = facility(16, {"mode": "renew", "llOk": "Reviewed for this year (no new events)", "stories": 2, "fireExits": "2", **TRANSCO})
sc("S11", "Renewal: 2 floors with Stair A and Stair B on one corridor, last year's plan with two contracted vans (10 + 8)", a, r, renewal="prior-cemp-basic.pdf", **REN,
   floors=[{"fixture": "plan-2floor-1.png", "exits": "truth", "routes": "auto"}, {"fixture": "plan-2floor-2.png", "exits": "truth", "routes": "auto"}],
   expected={"accuracy": True, "zones": [{"floor": 0, "exact": 1}, {"floor": 1, "exact": 1}], "vehicles": [{"kind": "co", "seats": 10}, {"kind": "co", "seats": 8}]})

S["S12"] = {"id": "S12", "title": "Built-in sample (Load test facility · with uploads): 100%, 0 needed, 0 worth fixing", "builtin": "uploads",
            "expected": {"pct": 100, "needed": 0, "neededAll": 0, "worth": 0, "reviewer": {"needed": 0, "worth": 0}}}

a, r = facility(6, {"trans": "Staff-owned vehicles under signed agreements", **NOTRANS},
                tveh=[card("staff", "Honda Odyssey minivan", 6, "No", "QA5005", owner="Morgan Diaz", oaddr="9 Palm Ct, Riviera Beach, FL 33404", oph="561-555-0103"),
                      card("staff", "Toyota Highlander", 4, "No", "QA5006", owner="Casey Lee", oaddr="40 Pine Ave, Lake Park, FL 33403", oph="561-555-0102")])
sc("S13", "New, staff-owned vehicles only: each staff vehicle agreement is needed until signed and dated, then nothing is needed", a, r, mode="new", attachLater=["*"], routes=True, locmap=True,
   probes=[{"set": {"tveh[0].sdate": "{d-5}", "tveh[1].sdate": "{d-5}"}, "mustNotFlag": [r"staff vehicle agreement"], "needed": 0}],
   expected={"mustFlag": [r"staff vehicle agreement for Morgan Diaz", r"staff vehicle agreement for Casey Lee"], "mustNotFlag": [r"transportation agreement", TRIPS]})

for k, v in S.items():
    json.dump(v, open(os.path.join(OUT, k + ".json"), "w"), indent=1)
json.dump([{"id": k, "title": v["title"]} for k, v in S.items()], open(os.path.join(OUT, "index.json"), "w"), indent=1)
print("wrote", len(S), "scenarios")
