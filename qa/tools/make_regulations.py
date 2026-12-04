"""Writes qa/regulations.json, the list every check, report line and reviewer finding cites.
Run from the repo root:  python3 qa/tools/make_regulations.py
Sources, in order of authority:
  REGULATION  Rule 59A-36.019, F.A.C. (and AHCA Form 3180-5006, September 2023, which it incorporates); Rule 59A-36.025, F.A.C.
  COUNTY      Palm Beach County OEM healthcare CEMP practice; PBC Fire Rescue's fire plan review
  SITE POLICY practices Surveyday recommends; never presented as a legal requirement, never "needed"
The app embeds the id → label/class part of this file (cemp/index.html, REGS); tests/regulations.test.mjs checks they match."""
import json, os

R019 = "https://www.flrules.org/gateway/RuleNo.asp?ID=59A-36.019"
R025 = "https://www.flrules.org/gateway/RuleNo.asp?ID=59A-36.025"
FORM = "https://www.flrules.org/Gateway/reference.asp?No=Ref-15964"
PBC = "https://discover.pbc.gov/publicsafety/dem/Pages/Healthcare-CEMP.aspx"
E019, E025, EFORM = "2023-11-23", "2023-11-23", "2023-11-21"

def F(item, summary, eff=EFORM): return {"id": "F-" + item, "class": "REGULATION", "citation": f"Form 3180-5006, {item}", "summary": summary, "source": FORM, "effective": eff}
def R(id, cit, summary, src, eff): return {"id": id, "class": "REGULATION", "citation": cit, "summary": summary, "source": src, "effective": eff}
def C(id, cit, summary): return {"id": id, "class": "COUNTY", "citation": cit, "summary": summary, "source": PBC, "effective": ""}
def S(id, summary): return {"id": id, "class": "SITE POLICY", "citation": "Surveyday recommendation", "summary": summary, "source": "", "effective": ""}

REGS = [
 R("R019-1", "Rule 59A-36.019(1), F.A.C.", "Each ALF prepares a written CEMP using AHCA Form 3180-5006 (September 2023).", R019, E019),
 R("R019-2a", "Rule 59A-36.019(2)(a), F.A.C.", "Review and submit the plan annually; a significant modification is submitted within 30 days; staff and contact changes go with the annual submission.", R019, E019),
 R("R019-3", "Rule 59A-36.019(3), F.A.C.", "All staff trained in their duties; new staff within 30 days of employment.", R019, E019),
 R("R019-4", "Rule 59A-36.019(4), F.A.C.", "Evacuate when the county directs; report the evacuation to the county and AHCA within 6 hours of the order; a 24/7 contact for AHCA until reoccupation.", R019, E019),
 R("R019-5", "Rule 59A-36.019(5), F.A.C.; s. 408.821, F.S.", "Sheltering above capacity in a declared emergency: report extra individuals to the AHCA Field Office within 48 hours; log name, usual address, arrival and departure dates.", R019, E019),
 R("R025-1a", "Rule 59A-36.025(1)(a), F.A.C.", "Alternate power keeps ambient air at or below 81°F for at least 96 hours; at least 20 net sq ft per resident, residents may be counted as 80% of licensed beds; the plan identifies the cooled area.", R025, E025),
 R("R025-1b", "Rule 59A-36.025(1)(b), F.A.C.", "Fuel on site: 48 hours (16 beds or fewer) or 72 hours (17 or more); 96 hours in a declared emergency (portable containers allowed); piped natural gas counts; if local rules cap storage, state the maximum and a resupply at least 24 hours before it runs out.", R025, E025),
 R("R025-1c", "Rule 59A-36.025(1)(c), F.A.C.", "Arrangements to maintain and test the power equipment.", R025, E025),
 R("R025-1d", "Rule 59A-36.025(1)(d), F.A.C.", "A carbon monoxide alarm.", R025, E025),
 R("R025-3b", "Rule 59A-36.025(3)(b), F.A.C.", "Written proof of county approval to AHCA (assistedliving@ahca.myflorida.com) within 30 days.", R025, E025),
 R("R025-5", "Rule 59A-36.025(5), F.A.C.", "Policies: cooling devices, refrigerated medications and ice, wellness checks for heat injury, emergency medical help.", R025, E025),
 R("R025-8", "Rule 59A-36.025(8), F.A.C.", "Written notice to residents within 5 business days of the EECP's first submission, its implementation, or a significant modification (not every annual renewal).", R025, E025),
 F("1.2.1", "Date of the last approved plan."),
 F("1.3", "Facility name, address, phones, license number and licensed beds."),
 F("1.3.4", "24-hour emergency phone."),
 F("1.3.5", "AHCA license number."),
 F("1.8", "Safety liaison and plan developer."),
 F("2.1", "Hazard vulnerability analysis."),
 F("2.2.2", "First finished floor elevation, or FEMA flood map elevation data."),
 F("2.2.5", "Distance in miles to a railroad or major transportation artery."),
 F("2.3.2", "Minimum staffing."),
 F("3.1.1", "Chain of command."),
 F("3.1.2", "Position responsible for updating the AHCA emergency status database, and the procedure (Appendix H screenshot)."),
 F("3.3", "Sheltering in place: supplies, food and water."),
 F("3.4.7", "Registration with the county emergency notification system, if applicable."),
 F("3.5.2.1", "Evacuation agreements, reviewed and updated annually (Appendix D)."),
 F("3.5.2.2", "Predetermined evacuation destinations."),
 F("3.5.2.3", "Primary and secondary evacuation routes to each destination (Appendix E)."),
 F("3.5.3.1", "Time to evacuate all residents; hurricane moves finish before tropical-storm-force winds."),
 F("3.5.4.1", "Transportation (facility-owned or contracted), reviewed annually (Appendix D)."),
 F("3.6", "Receiving evacuees: procedures, housing with floor plan, supplies, 24-hour operations, AHCA over-capacity notice."),
 F("4.5", "Exercise schedule, at least twice a year."),
 F("4.6", "After-action reports and lessons learned."),
 F("5.2.2", "Staff roster with contact information (Appendix B)."),
 F("5.2.3", "Contacts: utilities, generator, fuel, transportation, police, fire, county emergency management (Appendix B)."),
 F("5.4.2", "Transportation agreements or contracts (Appendix D)."),
 F("5.4.3", "Agreements with vendors of essential supplies and services (Appendix D)."),
 F("5.5.1", "Street-level location map (Appendix E)."),
 F("5.5.2", "Primary and secondary evacuation routes with driving directions (Appendix E)."),
 F("5.5.3", "Floor plan, including evacuee areas if sheltering evacuees (Appendix E)."),
 F("5.6", "Current approved fire safety plan with the fire marshal's approval letter (Appendix F)."),
 F("5.7", "Emergency Environmental Control Plan and approval letter (Appendix G)."),
 F("5.8.1", "Screenshot of the AHCA emergency status database registration (Appendix H)."),
 C("PBC-host", "Palm Beach County OEM", "Two receiving-facility agreements with ALFs, each naming this facility and address."),
 C("PBC-agree", "Palm Beach County OEM", "Agreements must name this facility and its address."),
 C("PBC-staffveh", "Palm Beach County OEM", "Staff vehicles used for evacuation need a signed agreement per driver, renewed annually."),
 C("PBC-chain", "Palm Beach County OEM", "The chain of command lists people who work at the facility."),
 C("PBC-supplies", "Palm Beach County OEM", "Days of food and water on site per county guidance."),
 C("PBC-fire", "PBC Fire Rescue fire plan review", "Fire safety plan approved within the past year; letter from the fire marshal."),
 C("PBC-gas", "Palm Beach County OEM guidance", "Piped natural gas: what happens if gas service is interrupted."),
 S("SP-expiring", "Renew agreements that run out within 60 days of submitting."),
 S("SP-submit60", "Submit at least 60 days before the plan expires."),
 S("SP-route2x", "An alternate route no more than twice the primary's length."),
 S("SP-bridge", "Avoid barrier-island crossings, since bridges close in high winds."),
 S("SP-address", "Full host addresses so routes can be drawn; home addresses for leaders."),
 S("SP-consistency", "Numbers match between the plan, the fire plan, the EECP and the maps."),
 S("SP-lookup", "Check building size and stories against public records."),
 S("SP-tips", "Good practice for specific residents and exercises."),
 S("SP-maps", "Drawn fire-evacuation, protected-space and family maps: the approved fire plan (Appendix F) and EECP (Appendix G) hold the official ones."),
 S("SP-zones", "Zones and routes on the drawn floor plan (interior evacuation is governed by the approved fire plan)."),
]
out = {"note": "Every readiness item, Run checks line and reviewer finding carries one of these ids. Only REGULATION and COUNTY items may be needed; SITE POLICY items are 'Worth fixing' or tips, worded 'Recommended:'.",
       "sources": {"59A-36.019": R019, "59A-36.025": R025, "Form 3180-5006 (Sept 2023)": FORM, "Palm Beach County OEM": PBC}, "items": REGS}
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "regulations.json")
json.dump(out, open(p, "w"), indent=1, ensure_ascii=False)
# the compact table embedded in the app
print(json.dumps({x["id"]: [x["citation"], {"REGULATION": "R", "COUNTY": "C", "SITE POLICY": "S"}[x["class"]]] for x in REGS}, ensure_ascii=False, separators=(",", ":")))
