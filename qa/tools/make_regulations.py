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
# "Palm Beach County Expectations" in PBC OEM's Online CEMP Portal New User Guide (Rev. Jul 2025; Rev. Jan 2026 adds the routes line)
UG = "https://discover.pbcgov.org/publicsafety/dem/HCEMP/Online%20CEMP%20Portal%20New%20User%20Guide.pdf"
UGC = "PBC OEM Online CEMP Portal New User Guide, Palm Beach County Expectations"
E019, E025, EFORM = "2023-11-23", "2023-11-23", "2023-11-21"

def F(item, summary, eff=EFORM): return {"id": "F-" + item, "class": "REGULATION", "citation": f"Form 3180-5006, {item}", "summary": summary, "source": FORM, "effective": eff}
def R(id, cit, summary, src, eff): return {"id": id, "class": "REGULATION", "citation": cit, "summary": summary, "source": src, "effective": eff}
def C(id, cit, summary, src=PBC): return {"id": id, "class": "COUNTY", "citation": cit, "summary": summary, "source": src, "effective": ""}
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
 R("R025-1a2", "Rule 59A-36.025(1)(a)2.-3., F.A.C.", "The plan accounts for the facility's evacuation zone, alternate power shared across a campus, and flood planning for multistory buildings.", R025, E025),
 R("R025-3a", "Rule 59A-36.025(3)(a), F.A.C.", "Keep a copy of the approved plan readily available at the facility.", R025, E025),
 R("R025-3c", "Rule 59A-36.025(3)(c), F.A.C.", "Send AHCA a consumer-friendly summary of the emergency power plan; AHCA posts it within 10 business days.", R025, E025),
 R("R025-7b", "Rule 59A-36.025(7)(b), F.A.C.", "Submit the approved EECP as an addendum with every future emergency plan (CEMP) submission.", R025, E025),
 R("R025-5", "Rule 59A-36.025(5), F.A.C.", "Policies: cooling devices, refrigerated medications and ice, wellness checks for heat injury, emergency medical help.", R025, E025),
 R("R025-8", "Rule 59A-36.025(8), F.A.C.", "Written notice to residents within 5 business days of the EECP's first submission, its implementation, or a significant modification (not every annual renewal).", R025, E025),
 F("1.2.1", "Date of the last approved plan."),
 F("1.3", "Facility name, address, phones, license number and licensed beds."),
 F("1.3.4", "24-hour emergency phone."),
 F("1.3.5", "AHCA license number."),
 F("1.4", "Licensee contact information."),
 F("1.6", "Administrator contact information."),
 F("1.7", "Alternate administrator contact information."),
 F("1.8", "Safety liaison."),
 F("1.9", "Plan developer: name, position, phones and email."),
 F("2.1", "Hazard vulnerability analysis."),
 F("2.2.2", "First finished floor elevation, or FEMA flood map elevation data."),
 F("2.2.5", "Distance in miles to a railroad or major transportation artery."),
 F("2.3.2", "Minimum staffing."),
 F("3.1.1", "Chain of command."),
 F("3.1.2", "Position responsible for updating the AHCA emergency status database, and the procedure (Appendix H screenshot)."),
 F("3.3", "Sheltering in place: supplies, food and water."),
 F("3.3.2", "Food, water and supplies: at least a 3-day supply on site."),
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
 F("5.4", "Signed agreements: receiving facilities, transportation and vendors (Appendix D)."),
 F("5.4.2", "Transportation agreements or contracts (Appendix D)."),
 F("5.4.3", "Agreements with vendors of essential supplies and services (Appendix D)."),
 F("5.5.1", "Street-level location map (Appendix E)."),
 F("5.5.2", "Primary and secondary evacuation routes with driving directions (Appendix E)."),
 F("5.5.3", "Floor plan, including evacuee areas if sheltering evacuees (Appendix E)."),
 F("5.6", "Current approved fire safety plan with the fire marshal's approval letter (Appendix F)."),
 F("5.7", "Emergency Environmental Control Plan and approval letter (Appendix G)."),
 F("5.8.1", "Screenshot of the AHCA emergency status database registration (Appendix H)."),
 C("PBC-60", UGC, "Contracts cannot expire within 60 days (of submission): receiving-facility, transport, vendor and staff vehicle agreements, and the fire plan approval.", UG),
 C("PBC-mutual", UGC, "Two mutual aid (receiving-facility) agreements of the same license type; ALF mutual aid agreements are renewed annually, so an undated one is taken to last a year from signing.", UG),
 C("PBC-routes", UGC, "Primary and alternate routes to each receiving facility; alternate routes must be distinct and not overlap more than absolutely required (Rev. Jan 2026).", UG),
 C("PBC-lessons", UGC, "Lessons learned must be updated annually; on renewal, past history and lessons learned are updated (PBC OEM Healthcare CEMP page, Renewing my CEMP Annually).", UG),
 C("PBC-uploads", "PBC OEM Healthcare CEMP page, Renewing my CEMP Annually", "Upload all contracts, agreements and fire plans associated with the facility."),
 C("PBC-chain", UGC, "Chain of command / hierarchy of authority must show a clear vertical succession of authority.", UG),
 C("PBC-staffveh", "Palm Beach County OEM, county reviewer practice (no published document)", "Staff vehicles used for evacuation need a signed agreement per driver, renewed annually."),
 C("PBC-fire", "PBC Fire Rescue CEMP/Fire Plan Review Procedure", "A copy of the fire safety plan approved by the local or county fire department, uploaded through the county's CEMP portal (electronic submissions only).", "https://discover.pbcgov.org/pbcfr/PDF/PBCFR%20CEMP%20Fire%20Plan%20Review%20Procedure%202.12.26%20-%20from%20PP.pdf"),
 S("SP-gas", "Piped natural gas: say what happens if gas service is interrupted (no county document on file)."),
 S("SP-agree", "Each agreement names this facility and its address (no county source on file yet)."),
 S("SP-onsite", "The chain of command lists people who work at the facility (no county source on file yet)."),
 S("SP-supplies", "A county-specific amount of food and water beyond the 3-day minimum in Form 3180-5006, 3.3.2 (no county source on file yet)."),
 S("SP-locmarkers", "Entrance, access road and parking marked on the location map."),
 S("SP-expiring", "Outside Palm Beach County: renew agreements that run out within 60 days of submitting."),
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
# ---- fire safety (statewide): the Florida Fire Prevention Code and the State Fire Marshal's ALF rules ----
S435 = "https://www.flsenate.gov/Laws/Statutes/2025/429.435"
FR40 = "https://www.flrules.org/gateway/ChapterHome.asp?Chapter=69A-40"
FFPC = "https://myfloridacfo.com/division/sfm/bfp/florida-fire-prevention-code"
NFPA101 = "https://www.nfpa.org/codes-and-standards/nfpa-101-standard-development/101"
R36 = "https://www.flrules.org/gateway/ChapterHome.asp?Chapter=59a-36"
REGS += [
 R("FS-inspect", "s. 429.435(2)(c), F.S.", "Every licensed assisted living facility has an annual fire inspection by the local fire marshal or authority having jurisdiction.", S435, "2025-07-01"),
 R("FS-ahj", "Rule 59A-36.005(2), F.A.C.", "The local fire authority (or the State Fire Marshal) inspects assisted living facilities for fire safety under Chapter 69A-40, F.A.C.", R36, "2019-07-01"),
 R("FS-copy", "Rule 59A-36.004(5), F.A.C.", "A copy of the annual fire safety and sanitation inspections goes to AHCA's central office every year.", R36, "2019-07-01"),
 R("FS-ffpc", "Rule 69A-60.004, F.A.C.", "The Florida Fire Prevention Code, 8th edition (NFPA 1 and NFPA 101, Florida 2021 editions), in effect since December 31, 2023; the 9th edition (2024 editions) takes effect December 31, 2026.", FFPC, "2023-12-31"),
 R("FS-plan48", "NFPA 101 (Florida 2021), 4.8.2.1", "The written emergency plan covers: reporting emergencies; occupant and staff response; evacuation, relocation and shelter-in-place procedures; use of elevators; design and conduct of fire drills; type and coverage of the building's fire protection systems; and anything else the authority having jurisdiction requires.", NFPA101, "2023-12-31"),
 R("FS-plan33", "NFPA 101 (Florida 2021), 32.7.1 and 33.7.1", "Residential board and care: a written plan for protecting everyone in a fire (staying in place, moving to areas of refuge, evacuating), available to supervisors and kept in the facility; revised when a resident with unusual needs is admitted; staff instructed on their duties and the plan reviewed with staff at least every two months.", NFPA101, "2023-12-31"),
 R("FS-drills", "NFPA 101 (Florida 2021), 32.7.3 and 33.7.3; Rule 69A-40.038, F.A.C.", "Emergency egress and relocation drills at least six times a year on a bimonthly basis, at least two at night while residents are sleeping, as the occupancy designated by your fire authority requires.", FR40, "2020-04-15"),
 R("FS-legacy", "Rule 69A-40.036, F.A.C.", "Legacy facilities (permitted before July 1, 2016): unsprinklered, a drill every month (twelve a year, four per shift); sprinklered, at least six a year, one every two months, two at night while residents are sleeping.", FR40, "2019-11-13"),
 R("FS-watch", "NFPA 101 (Florida 2021), 9.6.1.6 and 9.7.6.1", "If a required fire alarm is out of service more than 4 hours in 24, or a required sprinkler system more than 10 hours in 24, notify the fire authority and evacuate or provide an approved fire watch.", NFPA101, "2023-12-31"),
 C("PBC-firewatch", "Palm Beach County Fire Rescue, Fire Watch Requirements (Ver. 2024-02)", "Fire watch: patrols every 15 minutes in residential occupancies, 24 hours a day until the Fire Marshal ends it; the fire watch person has no other duties and keeps a Fire Watch Log for the Fire Marshal.", "https://discover.pbc.gov/pbcfr/CRRD/Documents/Fire%20Watch%20Requirements.pdf"),
 C("PBC-firereview", "PBC Fire Rescue CEMP/Fire Plan Review Procedure (Version 2, 2/12/2026)", "ALFs upload the fire plan in the county's CEMP portal, then email Fire-EmergencyPlans@pbc.gov to request review; corrections come from “Inspector – No Reply”; the fire plan is approved before the CEMP's annual approval.", "https://discover.pbc.gov/pbcfr/PDF/PBCFR%20CEMP%20Fire%20Plan%20Review%20Procedure%202.12.26%20-%20from%20PP.pdf"),
 C("MD-fireplan", "Miami-Dade DEM, Fire Safety Plan & Approval Letter Instructions", "The fire safety plan (also called the Emergency Action Plan) is reviewed by the fire department of the facility's jurisdiction; upload the approval letter as the first page followed by the plan, in one document.", "https://www.miamidade.gov/apps/DEM/RHCF/Admin/DocumentTemplate/Download/181"),
 C("LEE-fireplan", "Lee County Emergency Management, CEMP Criteria for ALFs (2021), Support Material", "A copy of the fire safety plan approved annually by the local fire department, with the annual letter of approval.", "https://www.leegov.com/publicsafety/Documents/Emergency%20Management/2021-ALF_CEMP%20Criteria.pdf"),
 C("SR-fireplan", "Santa Rosa County Emergency Management, Healthcare CEMP", "The fire safety plan with an inspection approval letter from the local fire inspector or marshal, current within one year.", "https://www.santarosa.fl.gov/970/Healthcare-CEMP"),
 C("OK-fireplan", "Okaloosa County Emergency Management, Health Care Facility CEMP Guide", "The fire safety plan, maps of the fire evacuation routes, the fire inspection report and the fire approval letter from a certified fire inspector or marshal.", "https://myokaloosa.gov/sites/default/files/PDFHealthCareFacilityGuide-CEMP.pdf"),
 C("PIN-fireplan", "Pinellas County Healthcare Facility CEMP Guidance", "A fire plan approval letter from the fire district, updated every year and covering the full plan year; expired approvals are left out.", "https://pinellas.gov/wp-content/uploads/2021/11/Disaster_Plan_Guidance.pdf"),
 S("SP-sip", "A written shelter-in-place procedure for when conditions inside or outside make moving people more dangerous: the safest interior rooms away from windows and exterior doors, staff duties, accounting for every resident, staff member and visitor, and communication until it's safe (fire reviewers have asked for it)."),
 S("SP-firelog", "Keep the drill log, fire watch log, staff training sign-offs and the posted evacuation floor plan with the fire plan."),
 # ---- EECP: county worksheets ----
 C("OC-epp", "Orange County OEM, Emergency Power Plan Criteria for ALFs (2018)", "Engineer or licensed electrician certification that backup power is sized for 81°F for 96 hours; a Florida-licensed HVAC contractor or mechanical engineer letter for the cooled area; a site plan with generator and fuel locations; testing and maintenance steps (the county cites monthly testing under NFPA 110); CO alarm locations on a floor plan.", "https://www.ocfl.net/Portals/0/Library/Emergency-Safety/docs/20180927%20%208OC%20Emergency%20Power%20Plan%20criteria%20FINAL%205.pdf"),
 C("PBC-eecp", "Palm Beach County OEM, EECP worksheet (CEMP portal)", "The county's EECP worksheet: facility information, alternate power source, fuel, cooling method, cooled area, policies and procedures, carbon monoxide alarm and supporting documentation (generator policies, floor plan with the cooled area outlined, fuel and maintenance agreements, an electrical sufficiency letter and, for an area of refuge, an HVAC sufficiency letter).", PBC),
 R("R025-new", "Rule 59A-36.025, F.A.C.", "A new assisted living facility implements its EECP before it is licensed; additions or alterations that change the power or cooling need the plan updated.", R025, E025),
 S("SP-gentest", "Run the generator under load at least monthly for 30 minutes or more through the transfer switch, look it over weekly, and have it serviced yearly following the manufacturer's schedule; log every check."),
 # ---- licensing ----
 R("L-renew", "s. 408.806(2), F.S.", "A renewal application must reach AHCA at least 60 and no more than 120 days before the license expires; a late application costs $50 a day, capped.", "https://www.flsenate.gov/Laws/Statutes/2025/408.806", "2025-07-01"),
 R("L-term", "s. 408.808(1), F.S.", "A standard license expires 2 years after it's issued, unless revoked sooner.", "https://www.flsenate.gov/Laws/Statutes/2025/408.808", "2025-07-01"),
 R("L-screen", "s. 408.809, F.S.; ch. 435, F.S.", "Level 2 background screening for the licensee, administrator and staff, through AHCA's Care Provider Background Screening Clearinghouse.", "https://www.flsenate.gov/Laws/Statutes/2025/408.809", "2025-07-01"),
 R("L-ecc", "s. 429.07(3)(b), F.S.", "An extended congregate care license requires 2 or more years as a licensed ALF; a newer facility's first ECC license is provisional, for up to 6 months.", "https://www.flsenate.gov/Laws/Statutes/2024/429.07", "2024-07-01"),
 R("L-admin", "s. 429.52, F.S.", "Administrators complete the assisted living core training and pass the competency test.", "https://www.flsenate.gov/Laws/Statutes/2025/429.52", "2025-07-01"),
]
out = {"note": "Every readiness item, Run checks line and reviewer finding carries one of these ids. Only REGULATION and COUNTY items may be needed; SITE POLICY items are 'Worth fixing' or tips, worded 'Recommended:'.",
       "sources": {"59A-36.019": R019, "59A-36.025": R025, "Form 3180-5006 (Sept 2023)": FORM, "Palm Beach County OEM": PBC, UGC: UG}, "items": REGS}
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "regulations.json")
json.dump(out, open(p, "w"), indent=1, ensure_ascii=False)
# the compact table embedded in the app
print(json.dumps({x["id"]: [x["citation"], {"REGULATION": "R", "COUNTY": "C", "SITE POLICY": "S"}[x["class"]]] for x in REGS}, ensure_ascii=False, separators=(",", ":")))
