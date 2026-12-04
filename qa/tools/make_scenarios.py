"""Writes qa/scenarios/*.json. Run from the repo root:  python3 qa/tools/make_scenarios.py [path to an exported sample plan]
_base.json holds every answer of the built-in "manual" test facility (a complete 16-bed Palm Beach plan); each scenario changes
only what makes it different. The QA loader fills a fresh test project through the app's own answer, upload and import functions.

Scenario fields
  title, mode           "new" or "renew"
  base                  "_base" to start from the complete sample, or omitted to start blank
  answers               {field: value}; null clears a base answer
  rows                  {team|vend|tveh: [...]} replaces those lists
  fillBlanksOnly        renewals: the base fills only what last year's plan left blank
  fillExclude           [regex] base answers never used (renewals: the agreements must come from last year's plan alone)
  renewal               a fixture to bring in through "Bring last year's plan"
  uploads               [{slot, fixture}] each goes through that slot's normal upload
  floors                [{fixture, exits: "truth", routes: "auto"}], or "skip" to press Skip for now on the floor plan
  builtin               "uploads" | "manual": the existing Load test facility button instead of the steps above
  probes                [{set: {...}, mustFlag: [...], mustNotFlag: [...]}] tried after loading, then put back
  expected              what runChecks() must find:
     pct / pctMin / pctMax      Plan progress
     needed / neededMin / neededMax, worth (worth fixing)
     mustFlag / mustNotFlag     regular expressions matched against open items (needed or worth fixing)
     zones                      [{floor, max, exact}] zones per floor
     text                       {mustNot: [regex], must: [regex]} over the generated plan text
     accuracy                   true: the extraction report must have no mismatches
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "scenarios"); os.makedirs(OUT, exist_ok=True)

if len(sys.argv) > 1:
    o = json.load(open(sys.argv[1])); d = o.get("d", o)
    base = {k: v for k, v in d.items() if not k.startswith("_") and k not in ("att", "sample", "radarOK", "aiReview", "lat", "lon", "parcel")}
    json.dump({"title": "Complete 16-bed Palm Beach plan (the built-in manual test facility's answers)", "answers": base}, open(os.path.join(OUT, "_base.json"), "w"), indent=1)

OWNED_VAN = {"src": "Owned by us", "vy": "2021", "vm": "Ford Transit van", "plate": "QA1001", "seats": "8", "wc": "Yes", "ins": "Progressive, expires June 21, 2027"}
BUS = {"src": "Contracted", "owner": "Sunshine Medical Transport", "oaddr": "100 Main St, Lake Park, FL 33403", "oph": "561-555-0900", "vy": "2020", "vm": "Blue Bird bus", "plate": "QA2002", "seats": "14", "wc": "No", "ins": "Progressive, expires June 21, 2027"}
VAN8 = {**BUS, "vm": "Ford Transit wheelchair van", "plate": "QA3003", "seats": "8", "wc": "Yes"}
VAN10 = {**BUS, "vm": "Chevrolet Express van", "plate": "QA3004", "seats": "10", "wc": "No"}
CAR = {"src": "Owned by us", "vy": "2019", "vm": "Toyota Sienna minivan", "plate": "QA4004", "seats": "6", "wc": "No", "ins": "State Farm, expires March 3, 2027"}
NOTRANS = {"transName": None, "transAddr": None, "transPh": None, "transDate": None, "transExp": None}
FLAG_FUEL = r"hours of fuel|fuel.*\bhours\b|\bhours\b.*fuel"
FLAG_SEATS = r"seat"
FLAG_TAGREE = r"transportation agreement|transport.*agreement"

S = {
 "S01": {"title": "New, 4 beds, natural gas, not receiving, typed only, floor plan skipped", "mode": "new", "base": "_base",
         "answers": {"mode": "new", "beds": 4, "avg": 4, "wc": 1, "dem": 1, "oxy": 0, "mh": 0, "fuel": "Piped natural gas", "fuelHrs": None, "fuelDist": None, "receive": "No", "receiveN": None, "cooled": "80", "genCover": "Cooled area and essential circuits", "maps": None},
         "rows": {"tveh": [CAR], "vend": "NO_FUEL_VENDOR"}, "floors": "skip",
         "expected": {"pctMax": 99, "mustFlag": [r"floor plan|maps"], "mustNotFlag": [FLAG_FUEL], "text": {"mustNot": [r"evacuees? from other|additional residents|receiving residents from another facility.*will", r"\ba 8\b"]}}},
 "S02": {"title": "New, 16 beds, diesel 48 hours (the fuel boundary; 47 must fail)", "mode": "new", "base": "_base",
         "answers": {"mode": "new", "beds": 16, "fuel": "Diesel", "fuelHrs": "48"},
         "probes": [{"set": {"fuelHrs": "47"}, "mustFlag": [FLAG_FUEL]}],
         "expected": {"mustNotFlag": [FLAG_FUEL]}},
 "S03": {"title": "New, 17 beds, diesel 72 hours (71 must fail)", "mode": "new", "base": "_base",
         "answers": {"mode": "new", "beds": 17, "avg": 15, "fuel": "Diesel", "fuelHrs": "72"},
         "probes": [{"set": {"fuelHrs": "71"}, "mustFlag": [FLAG_FUEL]}],
         "expected": {"mustNotFlag": [FLAG_FUEL]}},
 "S04": {"title": "New, 24 beds, 2 floors, receiving 6, owned van + contracted bus, fewer seats than people", "mode": "new", "base": "_base",
         "answers": {"mode": "new", "beds": 24, "avg": 22, "stories": 2, "fireExits": "2", "receive": "Yes", "receiveN": 6, "trans": "Facility vehicles plus contracted buses"},
         "rows": {"tveh": [OWNED_VAN, BUS]},
         "floors": [{"fixture": "plan-2floor-1.png", "exits": "truth", "routes": "auto"}, {"fixture": "plan-2floor-2.png", "exits": "truth", "routes": "auto"}],
         "expected": {"pctMax": 99, "mustFlag": [FLAG_SEATS], "zones": [{"floor": 0, "max": 1}, {"floor": 1, "max": 1}]}},
 "S05": {"title": "New, coastal evacuation zone A, flood zone AE, one floor with an L-shaped corridor (must be 1 zone)", "mode": "new", "base": "_base",
         "answers": {"mode": "new", "zone": "A", "flood": "AE", "fireExits": "2"},
         "floors": [{"fixture": "plan-L.png", "exits": "truth", "routes": "auto"}],
         "expected": {"zones": [{"floor": 0, "exact": 1}], "text": {"must": [r"[Zz]one A"]}}},
 "S06": {"title": "New, one floor with a T-shaped corridor (3 zones at most, no route through a wall)", "mode": "new", "base": "_base",
         "answers": {"mode": "new", "fireExits": "3"},
         "floors": [{"fixture": "plan-T.png", "exits": "truth", "routes": "auto"}],
         "expected": {"zones": [{"floor": 0, "max": 3}]}},
 "S07": {"title": "New, propane 72 hours, one owned car only (no signed transport agreement needed)", "mode": "new", "base": "_base",
         "answers": {"mode": "new", "fuel": "Propane", "fuelHrs": "72", "trans": "Facility-owned vehicle", **NOTRANS},
         "rows": {"tveh": [CAR]},
         "expected": {"mustNotFlag": [FLAG_FUEL, FLAG_TAGREE]}},
 "S08": {"title": "New, contracted transport only, 18 seats for 26 people (must flag)", "mode": "new", "base": "_base",
         "answers": {"mode": "new", "beds": 26, "avg": 24, "receive": "No", "receiveN": None, "trans": "Contracted transport company"},
         "rows": {"tveh": [VAN8, VAN10]},
         "expected": {"pctMax": 99, "mustFlag": [FLAG_SEATS]}},
 "S09": {"title": "Renewal: last year's plan with dates written 3 ways and one reversed signed/expires pair", "mode": "renew", "base": "_base", "fillBlanksOnly": True, "fillExclude": [r"^trans(Name|Addr|Ph|Date|Exp)$", r"^host[12]"],
         "renewal": "prior-cemp-dates.pdf",
         "expected": {"accuracy": True, "mustFlag": [r"Burns Road Pharmacy"]}},
 "S10": {"title": "Renewal: one agreement expired, one expiring within 60 days, HFRS registered", "mode": "renew", "base": "_base", "fillBlanksOnly": True, "fillExclude": [r"^trans(Name|Addr|Ph|Date|Exp)$", r"^host[12]"],
         "renewal": "prior-cemp-expired.pdf",
         "expected": {"accuracy": True, "pctMax": 99, "mustFlag": [r"ran out on Jul 1, 2025", r"Coastal Diesel Supply"], "mustNotFlag": [r"HFRS"]}},
 "S11": {"title": "Renewal: 2 floors with Stair A and Stair B on one corridor, last year's floor plan uploaded", "mode": "renew", "base": "_base", "fillBlanksOnly": True, "fillExclude": [r"^trans(Name|Addr|Ph|Date|Exp)$", r"^host[12]"],
         "renewal": "prior-cemp-basic.pdf", "answers": {"stories": 2, "fireExits": "2"},
         "floors": [{"fixture": "plan-2floor-1.png", "exits": "truth", "routes": "auto"}, {"fixture": "plan-2floor-2.png", "exits": "truth", "routes": "auto"}],
         "expected": {"accuracy": True, "zones": [{"floor": 0, "exact": 1}, {"floor": 1, "exact": 1}]}},
 "S12": {"title": "Built-in sample (Load test facility · with uploads): 100%, 0 needed, 0 worth fixing", "builtin": "uploads",
         "expected": {"pct": 100, "needed": 0, "worth": 0, "reviewer": {"needed": 0, "worth": 0}}},
}
BASE = json.load(open(os.path.join(OUT, "_base.json")))["answers"]
for v in S.values():
    if v.get("rows", {}).get("vend") == "NO_FUEL_VENDOR": v["rows"]["vend"] = [x for x in BASE.get("vend", []) if "fuel" not in x.get("role", "").lower()]
for k, v in S.items():
    json.dump({"id": k, **v}, open(os.path.join(OUT, k + ".json"), "w"), indent=1)
json.dump([{"id": k, "title": v["title"]} for k, v in S.items()], open(os.path.join(OUT, "index.json"), "w"), indent=1)
print("wrote", len(S), "scenarios")
