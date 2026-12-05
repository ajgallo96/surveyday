"""Writes qa/county_rules.json: what each county's emergency management office (and, where it publishes one, the fire
authority) asks of an assisted living facility's fire safety plan and Emergency Environmental Control Plan (EECP), beyond
the statewide rules. Every line names the published document it comes from. A county that isn't listed publishes nothing
beyond AHCA's criteria and Rule 59A-36.025, F.A.C. (as far as we found); the builder says so and drafts an email asking.
Run from the repo root:  python3 qa/tools/make_county_rules.py   (then python3 qa/tools/inline_companion.py)

Each county: fire / eecp / other are lists of [text, source title, url]. Flags the builder acts on:
  fire_flags  noInspection  an inspection report isn't accepted in place of the approval letter
              within60      the approval can't expire within 60 days of submitting
              months12      the approval letter must be dated within the last 12 months
              routes        fire evacuation route maps go with the plan
              inspection    the fire inspection report goes with the plan
              annualInsp    a passing annual fire inspection goes with the plan
  eecp_docs   documents the county asks for with the EECP (keys of DOCS below)
  eecp_fields extra details the county asks for (keys of FIELDS below)"""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CHECKED = "December 2026"

DOCS = {  # what the builder's "Documents you'll attach" list calls each one
 "electrical": "Electrical sufficiency letter (engineer or licensed electrician)",
 "hvac": "HVAC sufficiency letter (mechanical engineer or licensed contractor)",
 "floor": "Floor plan with the cooled area outlined",
 "floorCO": "Carbon monoxide alarm locations marked on the floor plan",
 "site": "Site or property map showing the generator and fuel storage",
 "fuel": "Fuel agreement",
 "maint": "Maintenance agreement",
 "photos": "Generator photos and load test results",
 "inspRpt": "Latest generator inspection report",
 "thirdParty": "Third-party compliance letter (yearly)",
 "attesting": "Letter of attesting from a licensed professional",
 "specs": "Manufacturer specifications and fuel supply calculations",
}
FIELDS = {  # extra generator details some counties ask for, shown only there
 "serial": "Generator serial number",
 "kw": "Rated output (kW or kVA)",
 "volts": "Voltage and phase",
 "nfpa110": "Is it an NFPA 110 Level 1 system?",
 "genLoc": "Where the generator sits, and how it's protected from debris",
 "meter": "Electric utility customer and meter number",
 "thirdPartyContact": "Third-party attestation contact and cell phone",
 "burn": "Fuel burn rate at full load",
 "lastInsp": "Date of the last generator maintenance inspection",
}

AHCA_EPP = "AHCA Emergency Power Plan sample format"
C = {
 "Alachua": dict(
  eecp=[["Emergency Power Plans are reviewed with the CEMP, through the county's online submission form, every year, with AHCA's ALF crosswalk; plans without the crosswalk are returned", "Alachua County EM, Healthcare Facility Emergency Plan Review", "https://alachuacounty.us/Depts/EM/Pages/healthcare-resources.aspx"]],
  other=[["Review takes up to 60 days; an invoice follows approval and the approval letter is issued after payment; a plan sent back must be resubmitted within 30 days", "Alachua County EM, Healthcare Facility Emergency Plan Review", "https://alachuacounty.us/Depts/EM/Pages/healthcare-resources.aspx"]]),
 "Brevard": dict(
  eecp=[["The state's Emergency Power Plan crosswalk for ALFs, sent with an emergency power plan addendum to the CEMP; a plan already approved is resubmitted only when it changes", "Brevard County EM, Step 3: Have a Plan (healthcare facilities)", "https://www.brevardfl.gov/EmergencyManagement/BePrepared/Step3HaveAPlan"]],
  other=[["Healthcare CEMP review fee of at least $62.50 (two hours at $31.25 an hour), payable online", "Brevard County EM, Step 3: Have a Plan (healthcare facilities)", "https://www.brevardfl.gov/EmergencyManagement/BePrepared/Step3HaveAPlan"]]),
 "Broward": dict(
  eecp=[["A Letter of Attesting from a licensed professional on company letterhead: the generator's make, model and kW, the contractor's license number, and that it keeps the cooled area at 81°F or cooler for 96 hours; signed and dated", "Broward County EMD, Emergency Environmental Control Plan", "https://www.broward.org/Emergency/Pages/EmergencyEnvironmentalControlPlan.aspx"],
        ["Broward's Uniform Generator Code (Florida Fire Prevention Code amendment F-124, adopted January 20, 2020) applies to ALF generators; coordinate a new generator with your city's fire marshal", "Broward County EMD, Emergency Environmental Control Plan", "https://www.broward.org/Emergency/Pages/EmergencyEnvironmentalControlPlan.aspx"],
        ["With the CEMP, submit the entire EECP with its latest approval letter; after approval, send AHCA the consumer-friendly summary and keep the EECP and CEMP approval letters with the CEMP on site", "Broward County EMD, Emergency Environmental Control Plan", "https://www.broward.org/Emergency/Pages/EmergencyEnvironmentalControlPlan.aspx"]],
  eecp_docs=["attesting"]),
 "Collier": dict(
  eecp=[["Collier's Emergency Power Plan Submission Checklist (version 3.27.25), typed, every year: it also asks for the FPL or LCEC customer and meter number, the third-party attestation contact, the fuel burn rate, and whether extra fuel is brought in to reach 96 hours when an emergency is declared (attach the contract)", "Collier County EM, Emergency Power Plan Submission Checklist (3.27.25)", "https://www.collier.gov/files/assets/county/v/1/emergency-management/documents/emergency-power-plan-2025-collier-county-requirement-2.docx"],
        ["A letter from a third party validating compliance every year, with the analysis and documentation behind it", "Collier County EM, Emergency Power Plan Submission Checklist (3.27.25)", "https://www.collier.gov/files/assets/county/v/1/emergency-management/documents/emergency-power-plan-2025-collier-county-requirement-2.docx"],
        ["County code: a permanent generator or alternate power source keeping 81°F or cooler for 96 hours; installed, tested and maintained under NFPA 99 and NFPA 110; a transfer switch for a backup generator connection; load testing and at least a yearly inspection, with a written statement on site from a manufacturer-authorized service organization; manufacturer specifications and fuel supply calculations with the plan", "Collier County Code 5.05.04(E) (Ord. No. 18-32)", "https://www.collier.gov/files/assets/county/v/1/emergency-management/documents/collier-county-epp-ordinance.pdf"]],
  other=[["No electronic review: plans go in person in a tabbed binder, or as one emailed document; no review fee", "Collier County EM, Healthcare Facility Plan Review", "https://www.collier.gov/Public-Safety/Emergency-Management/Healthcare-Facility-Plan-Review"]],
  eecp_docs=["thirdParty", "specs", "fuel"], eecp_fields=["meter", "thirdPartyContact", "burn", "nfpa110"]),
 "Duval": dict(
  fire=[["A passing JFRD fire inspection (inspected every year) goes with the facility form", "Jacksonville Emergency Preparedness, Health Care Facility Plan", "https://www.jaxready.com/preparedness/plans/health-care-facility-plan"]],
  other=[["Email the county's ALF facility form with the CEMP, floor plan, JFRD fire inspection, shelter and transportation agreements (renewed every year), facility vehicle details and two emergency contacts to CEMP@coj.net; reviewed within 60 days", "Jacksonville Emergency Preparedness, Health Care Facility Plan", "https://www.jaxready.com/preparedness/plans/health-care-facility-plan"]],
  fire_flags=["annualInsp"]),
 "Hillsborough": dict(
  fire=[["The fire safety plan approved by the Fire Marshal's office of your jurisdiction (unincorporated Hillsborough County, Tampa, Plant City or Temple Terrace), with its current approval letter or signed stamp", "Hillsborough County OEM, Healthcare CEMP Program", "https://hcfl.gov/residents/public-safety/emergency-management/health-care-cemp-program"],
        ["The approval isn't the fire inspection: an inspection report isn't accepted as proof the fire safety plan was approved", "Hillsborough County OEM, Healthcare CEMP Program", "https://hcfl.gov/residents/public-safety/emergency-management/health-care-cemp-program"]],
  eecp=[["The Emergency Power Plan is submitted with the CEMP; its criteria are part of the county's ALF CEMP criteria document", "Hillsborough County OEM, Healthcare CEMP Program", "https://hcfl.gov/residents/public-safety/emergency-management/health-care-cemp-program"]],
  fire_flags=["noInspection"]),
 "Lake": dict(
  fire=[["A copy of the fire plan approval letter from the fire inspector, with the AHCA ALF criteria and the CEMP Acknowledgment Form", "Lake County EM, Healthcare Facility Planning", "https://www.lakecountyfl.gov/194/Healthcare-Facility-Planning"]],
  eecp=[["Lake County's EECP criteria in AHCA's sections, signed by the licensee certifying compliance with Rule 59A-36.025", "Lake County, Emergency Power Plan Criteria", "https://www.lakecountyfl.gov/DocumentCenter/View/339/Emergency-Power-Plan-Criteria-DOCX"],
        ["Floor plan showing the cooled area and the carbon monoxide alarm locations", "Lake County, Emergency Power Plan Criteria", "https://www.lakecountyfl.gov/DocumentCenter/View/339/Emergency-Power-Plan-Criteria-DOCX"],
        ["Signed letters with license numbers: a licensed electrical engineer or electrical contractor (the power source is sufficient) and a licensed mechanical engineer or mechanical contractor (the HVAC for the cooled area is sufficient)", "Lake County, Emergency Power Plan Criteria", "https://www.lakecountyfl.gov/DocumentCenter/View/339/Emergency-Power-Plan-Criteria-DOCX"],
        ["A property map showing where the generator sits (or is used, if portable) and where a portable generator and fuel are stored, plus the generator maintenance agreement and the fuel agreement", "Lake County, Emergency Power Plan Criteria", "https://www.lakecountyfl.gov/DocumentCenter/View/339/Emergency-Power-Plan-Criteria-DOCX"]],
  other=[["Plans go through the Lake County CEMP Portal and are reviewed within 60 business days; $31.25 per review hour up to $500, paid before the approval letter", "Lake County EM, Healthcare Facility Planning", "https://www.lakecountyfl.gov/194/Healthcare-Facility-Planning"]],
  eecp_docs=["electrical", "hvac", "floor", "floorCO", "site", "maint", "fuel"]),
 "Lee": dict(
  fire=[["A copy of the fire safety plan approved every year by the local fire department, with the annual letter of approval", "Lee County EM, CEMP Criteria for ALFs (2021)", "https://www.leegov.com/publicsafety/Documents/Emergency%20Management/2021-ALF_CEMP%20Criteria.pdf"]],
  eecp=[["Lee reviews the CEMP and the EPP through its Emergency Plans Upload Portal, using AHCA's EPP crosswalk for ALFs; files can't be password protected", "Lee County EM, Healthcare Facilities", "https://www.leefl.gov/publicsafety/Pages/hcportal.aspx"]],
  fire_flags=["months12"]),
 "Marion": dict(
  fire=[["A complete copy of the fire safety plan with the local fire department's approval letter on top, dated within the last 12 months (or updated since the last submission)", "Marion County Sheriff's Office EM, Check-off Lists (Guidelines & Examples)", "https://www.marionso.com/s/Check-off-lists-Guidelines-Examples.pdf"],
        ["Floor plans for sheltering in place are separate from the fire safety floor plan", "Marion County Sheriff's Office EM, Check-off Lists (Guidelines & Examples)", "https://www.marionso.com/s/Check-off-lists-Guidelines-Examples.pdf"]],
  eecp=[["Emergency power: the generator's rating in kW, fuel type and quantity, and expected runtime", "Marion County Sheriff's Office EM, Check-off Lists (Guidelines & Examples)", "https://www.marionso.com/s/Check-off-lists-Guidelines-Examples.pdf"]],
  other=[["Submitted through the county's online Healthcare Plan Submission form; route maps have the primary and secondary routes highlighted, with written directions", "Marion County Sheriff's Office EM, Healthcare Facilities Plan Review", "https://www.marionso.com/healthcare-facilities"]],
  fire_flags=["months12"], eecp_fields=["kw"]),
 "Martin": dict(
  fire=[["The annual Life Safety inspection report from the fire department (Form 3180-5006, item 5.6a)", "Martin County EMA, ALF CEMP criteria", "https://martin.fl.us/resources/assisted-living-facility"]],
  eecp=[["Martin County's own ALF EECP form in AHCA's eight sections (updated March 2023), with a reviewer-comments box in each section and the licensee's attestation", "Martin County EMA, ALF Emergency Environmental Control Plan", "https://martin.fl.us/resources/assisted-living-facilities-epp"]],
  fire_flags=["inspection"]),
 "Miami-Dade": dict(
  fire=[["The fire safety plan (also called the Emergency Action Plan) is reviewed by the fire department of your jurisdiction; upload the approval letter as the first page, followed by the plan, in one document", "Miami-Dade DEM, Fire Safety Plan & Approval Letter Instructions", "https://www.miamidade.gov/apps/DEM/RHCF/Admin/DocumentTemplate/Download/181"]],
  eecp=[["Miami-Dade's EECP template also asks the cooling equipment's power source, how residents are moved into the cooled area, and load testing records", "Miami-Dade OEM, Emergency Power Plan template", "https://www.miamidade.gov/fire/library/OEM/emergency-power-plan.pdf"],
        ["Supporting documents: floor plan with the cooled area outlined, and a letter certifying the alternate power source can run the equipment that keeps the indoor temperature at 81°F or cooler", "Miami-Dade OEM, Emergency Power Plan template", "https://www.miamidade.gov/fire/library/OEM/emergency-power-plan.pdf"]],
  eecp_docs=["electrical", "floor", "photos"]),
 "Okaloosa": dict(
  fire=[["Appendix E: the fire safety plan, maps of the fire evacuation routes, the inspection report from the fire inspector, marshal or fire department appointee, and a fire approval letter from a certified fire inspector or marshal", "Okaloosa County EM, Health Care Facility CEMP Guide", "https://myokaloosa.gov/sites/default/files/PDFHealthCareFacilityGuide-CEMP.pdf"]],
  eecp=[["The generator's make, model and size, its last maintenance inspection and a copy of the latest inspection report", "Okaloosa County EM, Health Care Facility CEMP Guide", "https://myokaloosa.gov/sites/default/files/PDFHealthCareFacilityGuide-CEMP.pdf"],
        ["A letter from a licensed professional engineer or maintenance provider that the power source is sufficient, and a floor plan highlighting the powered areas", "Okaloosa County EM, Health Care Facility CEMP Guide", "https://myokaloosa.gov/sites/default/files/PDFHealthCareFacilityGuide-CEMP.pdf"],
        ["Fuel type, runtime and distributor, with a fuel distributor mutual aid agreement", "Okaloosa County EM, Health Care Facility CEMP Guide", "https://myokaloosa.gov/sites/default/files/PDFHealthCareFacilityGuide-CEMP.pdf"],
        ["The cooling equipment and the areas kept at 81°F or cooler, with a letter from a licensed professional", "Okaloosa County EM, Health Care Facility CEMP Guide", "https://myokaloosa.gov/sites/default/files/PDFHealthCareFacilityGuide-CEMP.pdf"],
        ["How many carbon monoxide alarms, their maintenance schedule and last test date, with a floor plan showing where they are", "Okaloosa County EM, Health Care Facility CEMP Guide", "https://myokaloosa.gov/sites/default/files/PDFHealthCareFacilityGuide-CEMP.pdf"]],
  other=[["Submitted by email with the CEMP; no review fee; up to 90 days to review; three chances to supply missing information, and one final EECP resubmission", "Okaloosa County EM, Health Care Facility CEMP Guide", "https://myokaloosa.gov/sites/default/files/PDFHealthCareFacilityGuide-CEMP.pdf"]],
  fire_flags=["routes", "inspection"], eecp_docs=["electrical", "hvac", "floor", "floorCO", "inspRpt", "fuel"], eecp_fields=["lastInsp"]),
 "Okeechobee": dict(
  eecp=[["The county's Emergency Power Plan Criteria, with the Facility Contact Information Form", "Okeechobee County EM, Healthcare Facility CEMP Reviews", "https://okeechobeecountyfl.gov/departments/public-safety/emergency-management/healthcare-facility-cemp-reviews"]],
  other=[["No electronic review: plans go in person in a tabbed binder, or as one emailed document; no review fee", "Okeechobee County EM, Healthcare Facility CEMP Reviews", "https://okeechobeecountyfl.gov/departments/public-safety/emergency-management/healthcare-facility-cemp-reviews"]]),
 "Orange": dict(
  fire=[["The fire plan with the approval letter from your local fire department; it can't expire within 60 days of submitting, and an inspection report counts only if it says the fire plan was reviewed and approved", "Orange County OEM, Healthcare Plans", "https://www.ocfl.net/EmergencySafety/HealthcarePlans.aspx"]],
  eecp=[["The approved Emergency Power Plan with Orange County's approval letter, attached to the CEMP", "Orange County OEM, Healthcare Plans", "https://www.ocfl.net/EmergencySafety/HealthcarePlans.aspx"],
        ["Orange County EPP criteria: an engineer's or licensed electrician's certification of the power source, an HVAC letter for the cooled area, a site plan showing the generator and fuel, the number and locations of carbon monoxide alarms on the floor plan, a transfer switch for portable units, monitoring and policies; deficiencies are fixed within 10 business days", "Orange County OEM, Emergency Power Plan Criteria for ALFs (2018)", "https://www.ocfl.net/Portals/0/Library/Emergency-Safety/docs/20180927%20%208OC%20Emergency%20Power%20Plan%20criteria%20FINAL%205.pdf"]],
  fire_flags=["within60"], eecp_docs=["electrical", "hvac", "site", "floorCO"]),
 "Palm Beach": dict(
  fire=[["Upload the fire plan in the county's CEMP portal (“Copy of the fire safety plan that is approved by the local or county fire department”), then email Fire-EmergencyPlans@pbc.gov with the facility name and location and the administrator's name, email and direct phone to ask for review; paper copies and binders aren't accepted", "PBC Fire Rescue, CEMP/Fire Plan Review Procedure (2/12/2026)", "https://discover.pbc.gov/pbcfr/PDF/PBCFR%20CEMP%20Fire%20Plan%20Review%20Procedure%202.12.26%20-%20from%20PP.pdf"],
        ["The fire plan approval letter can't expire within 60 days of submitting the CEMP", "PBC OEM, Healthcare Facility Plan Submission Checklist", "https://discover.pbc.gov/publicsafety/dem/HCEMP/PBC%20Healthcare%20Facility%20Plan%20Submission%20Checklist.pdf"],
        ["Fire watch: patrols every 15 minutes in residential occupancies, around the clock until the Fire Marshal ends it, by someone with no other duties, logged on a Fire Watch Log", "PBC Fire Rescue, Fire Watch Requirements", "https://discover.pbc.gov/pbcfr/CRRD/Documents/Fire%20Watch%20Requirements.pdf"]],
  eecp=[["The county's EECP worksheet in the CEMP portal: facility information, alternate power, fuel, cooling, cooled area, policies, carbon monoxide alarm and supporting documents, with an electrical sufficiency letter", "PBC OEM, Healthcare CEMP", "https://discover.pbc.gov/publicsafety/dem/Pages/Healthcare-CEMP.aspx"]],
  other=[["EECP review is $31.25 for one hour; CEMP review $62.50", "PBC OEM, Healthcare CEMP", "https://discover.pbc.gov/publicsafety/dem/Pages/Healthcare-CEMP.aspx"]],
  fire_flags=["within60"], eecp_docs=["electrical", "floor"]),
 "Pasco": dict(
  eecp=[["Pasco publishes AHCA's sample-format ALF EECP template (eight sections and the licensee's attestation)", "Pasco County EM, ALF EECP Template", "https://cms1files.revize.com/pasco/Documents/Services/Emergency%20Management/Medical/Assisted%20Living%20Facilities%20EECP%20Template%20(PDF).pdf"]]),
 "Pinellas": dict(
  fire=[["A copy of the fire plan approval letter from the fire inspector, with the full CEMP (or the ALF Review Form when the full CEMP was approved the year before)", "Pinellas County EM, Health Care Facility CEMP Planning", "https://pinellas.gov/healthcare-facility-planning/"],
        ["The fire plan approval letter from the fire district is updated every year and covers the full plan year; leave out expired approvals", "Pinellas County EM, Disaster Plan Guidance", "https://pinellas.gov/wp-content/uploads/2021/11/Disaster_Plan_Guidance.pdf"]],
  eecp=[["For each generator: manufacturer, model, serial number, kVA or kW, voltage and phase, fixed or portable, whether a fixed unit is an NFPA 110 Level 1 system, where it sits and how it's protected from debris", "Pinellas County EM, Emergency Power Plan Guidance", "https://pinellas.gov/wp-content/uploads/2022/08/Emergency-Power-Plan-Guidance.pdf"],
        ["For each generator's fuel: type (for natural gas, whether it can switch to diesel or propane), capacity, how much is stored on site and where, and runtime in hours", "Pinellas County EM, Emergency Power Plan Guidance", "https://pinellas.gov/wp-content/uploads/2022/08/Emergency-Power-Plan-Guidance.pdf"],
        ["Who is trained to start, run and maintain the generator, the written procedures, how new staff learn them, how often it's tested, and who to call if it fails", "Pinellas County EM, Emergency Power Plan Guidance", "https://pinellas.gov/wp-content/uploads/2022/08/Emergency-Power-Plan-Guidance.pdf"],
        ["Attachments: the floor plan with the cooled area outlined, generator photos and load test results, and the maintenance schedule", "Pinellas County EM, Emergency Power Plan Guidance", "https://pinellas.gov/wp-content/uploads/2022/08/Emergency-Power-Plan-Guidance.pdf"]],
  other=[["Pinellas 2025-26 county criteria: transport for licensed capacity (ambulatory, minimal-assistance, wheelchair and ambulance counts, provider and destination); shelter-in-place steps; five days of food and water (1 gallon of drinking water per person a day, 2 gallons of other water per licensed resident a day, a five-day menu from real inventory); handling human remains; an HFRS Facility Detail screenshot showing the access date", "Pinellas County EM, CEMP Criteria for Healthcare Facilities (2025-26)", "https://pinellas.gov/wp-content/uploads/2025/12/Pinellas-Criteria-202526_ADA.pdf"]],
  fire_flags=["months12"], eecp_docs=["floor", "photos", "maint"], eecp_fields=["serial", "kw", "volts", "nfpa110", "genLoc"]),
 "Polk": dict(
  fire=[["A letter from your local fire marshal approving the fire plan, every year; a copy of the annual fire inspection isn't accepted", "Polk County EM, Healthcare Facility Planning", "https://www.polkfl.gov/public-safety/emergency-management/healthcare-facility-management-planning/"]],
  eecp=[["The CEMP and Emergency Power Plan with all attachments every year, with the completed crosswalk (page numbers for each item), through the county's FTP site (request access at EOC_FTP@polkfl.gov)", "Polk County EM, Healthcare Facility Planning", "https://www.polkfl.gov/public-safety/emergency-management/healthcare-facility-management-planning/"]],
  other=[["Reviewed within 60 days; a plan out of compliance is resubmitted within 30 days; multi-year agreements need dated, signed proof of annual review by both parties", "Polk County EM, Healthcare Facility Planning", "https://www.polkfl.gov/public-safety/emergency-management/healthcare-facility-management-planning/"]],
  fire_flags=["noInspection", "months12"]),
 "Santa Rosa": dict(
  fire=[["The fire safety plan with an inspection approval letter from the local fire inspector or marshal, current within one year", "Santa Rosa County EM, Healthcare CEMP", "https://www.santarosa.fl.gov/970/Healthcare-CEMP"]],
  eecp=[["ALFs submit a completed Emergency Power Plan (EPP) and the Emergency Environmental Control Plan, on the ALF EECP form the county links", "Santa Rosa County EM, Healthcare CEMP", "https://www.santarosa.fl.gov/970/Healthcare-CEMP"]],
  fire_flags=["months12"]),
 "Seminole": dict(
  fire=[["The fire plan is a separate appendix, with the fire marshal's approval letter", "Seminole County OEM, ALF Emergency Planning Criteria", "https://www.seminolecountyfl.gov/core/fileparse.php/4364/urlt/Assisted-Living-Facility-Criteria.pdf"]],
  eecp=[["Seminole's Emergency Power Plan criteria crosswalk: the cooled space and how many residents and staff it holds at 20 sq ft each, fuel on site (48 hours for 16 beds or fewer, 72 hours for 17 or more), and a staff training procedure for running emergency power", "Seminole County OEM, Emergency Power Plan Criteria", "https://www.seminolecountyfl.gov/core/fileparse.php/3333/urlt/UPDATED-Emergency-Power-Order-Crosswalk.pdf"]],
  other=[["A risk reduction fee of $15 per licensed bed, waived when the facility takes part in at least two qualifying workshops or exercises a year", "Seminole County OEM, Healthcare Facility Plan Review", "https://www.seminolecountyfl.gov/departments-services/prepare-seminole/emergency-management/healthcare-facility-plan-review"]]),
 "St. Lucie": dict(
  eecp=[["The EECP goes with the CEMP every year, with St. Lucie's fillable EECP criteria crosswalk for ALFs", "St. Lucie County EM, Healthcare CEMPs", "https://www.stlucieco.gov/departments-and-services/public-safety/healthcare-cemp"]],
  other=[["Email PDFs in this order (crosswalk, CEMP base plan, then appendices and attachments) to CEMPReview@stlucieco.gov, with the facility name in the subject line", "St. Lucie County EM, Healthcare CEMPs", "https://www.stlucieco.gov/departments-and-services/public-safety/healthcare-cemp"]]),
 "Volusia": dict(
  fire=[["Upload the fire plan and the fire marshal's approval letter with the CEMP and all its addenda and appendixes (one PDF preferred)", "Volusia County EM, Healthcare Facilities CEMP Review", "https://www.volusia.org/services/public-protection/emergency-management/cemp.stml"]],
  eecp=[["The Emergency Power Plan is uploaded as its own single PDF named for the facility (for example FACILITYNAME-EPP.pdf), built on AHCA's Emergency Power Plan sample format", "Volusia County EM, Healthcare Facilities CEMP Review", "https://www.volusia.org/services/public-protection/emergency-management/cemp.stml"]]),
}

def norm(k, v):
    out = {"fire": v.get("fire", []), "eecp": v.get("eecp", []), "other": v.get("other", []),
           "fire_flags": v.get("fire_flags", []), "eecp_docs": v.get("eecp_docs", []), "eecp_fields": v.get("eecp_fields", [])}
    for key in ("fire", "eecp", "other"):
        for row in out[key]:
            assert len(row) == 3 and row[2].startswith("https://"), (k, row)
    for d in out["eecp_docs"]: assert d in DOCS, (k, d)
    for f in out["eecp_fields"]: assert f in FIELDS, (k, f)
    return out

data = {"checked": CHECKED, "docs": DOCS, "fields": FIELDS, "counties": {k: norm(k, v) for k, v in sorted(C.items())}}
p = os.path.join(ROOT, "qa/county_rules.json")
json.dump(data, open(p, "w"), ensure_ascii=False, indent=1)
print(f"wrote {p}: {len(C)} counties")
