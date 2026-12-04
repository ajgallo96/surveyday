"""Builds the QA fixture library in qa/fixtures: test documents and floor plans, each with a ground-truth JSON beside it.
Run from the repo root:  python3 qa/tools/make_fixtures.py
Everything is generated, so the text in each file is exact and the truth files say exactly what should come out.

Truth file shape (name.truth.json):
  kind      what the document is ("license", "prior_cemp", "eecp_letter", "fire_letter", "transport", "host", "other", "floor")
  slot      the upload slot it belongs in (the "Use test file" picker lists it there first)
  expect    {field: value} the plan should hold after the file is read (dates as YYYY-MM-DD), compared by the accuracy report
  labels    {field: "Plain label"} for the report
  seed      for AI-read files: the answer a correct reading gives, used by Replay until a live answer is recorded
  plan      for floor plans: W, H, px per foot (P) and origin (O), rooms and exits in pixels, expected zone count
"""
import json, math, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fixtures")
os.makedirs(OUT, exist_ok=True)
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tests", "e2e", "fixtures")
WATER = "SAMPLE - TEST DATA - not a real document"


def save_truth(name, t):
    json.dump(t, open(os.path.join(OUT, name + ".truth.json"), "w"), indent=1)


# ------------------------------------------------------------------ documents
def pdf(name, title, lines):
    """a plain letter-size PDF: title, then lines (a line starting with two spaces is indented)"""
    # uncompressed: date tokens like {DM120___} (10 characters) become real MM/DD/YYYY dates when the file is used
    c = canvas.Canvas(os.path.join(OUT, name), pageCompression=0); W, H = letter; y = H - 60
    c.setFont("Helvetica", 7); c.drawString(50, H - 30, WATER)
    c.setFont("Helvetica-Bold", 14); c.drawString(50, y, title); y -= 28; c.setFont("Helvetica", 10.5)
    for l in lines:
        if y < 60: c.showPage(); c.setFont("Helvetica", 7); c.drawString(50, H - 30, WATER); c.setFont("Helvetica", 10.5); y = H - 60
        c.drawString(70 if l.startswith("  ") else 50, y, l.strip()); y -= 15
    c.save()


def portal(name, title, items):
    """the county portal's "Download Plan Copy" layout: item number and question on the left, answers indented on the right"""
    # uncompressed, so "{SOON_DT_}" (10 characters) can be swapped for a real MM/DD/YYYY date when the file is used
    c = canvas.Canvas(os.path.join(OUT, name), pageCompression=0); W, H = letter; y = H - 60; pg = 1
    def foot():
        c.setFont("Helvetica", 7); c.drawString(50, H - 30, WATER); c.drawString(50, 30, f"Page {pg}")
    foot(); c.setFont("Helvetica-Bold", 13); c.drawString(50, y, title); y -= 30
    for n, q, ans in items:
        need = 16 + 14 * max(1, sum(max(1, -(-len(a) // 58)) for a in (ans or [""])))
        if y - need < 60: c.showPage(); pg += 1; foot(); y = H - 60
        c.setFont("Helvetica-Bold", 10); c.drawString(50, y, f"{n} {q}"[:60]); y -= 15; c.setFont("Helvetica", 10)
        import textwrap
        for a in (ans or [""]):
            for part in (textwrap.wrap(a, 58) or [""]): c.drawString(260, y, part); y -= 14
        y -= 6
    c.save()


FAC = {"name": "Seagrape Gardens ALF", "addr": "1200 Seagrape Way", "city": "West Palm Beach", "zip": "33409", "county": "Palm Beach",
       "ph": "561-555-0100", "lic": "AL13579", "beds": 16, "licensee": "Seagrape Gardens LLC"}


def license_doc():
    pdf("ahca-license.pdf", "STATE OF FLORIDA - AGENCY FOR HEALTH CARE ADMINISTRATION", [
        "ASSISTED LIVING FACILITY LICENSE", "", f"License Number: {FAC['lic']}", f"Licensee: {FAC['licensee'].upper()}",
        f"Facility: {FAC['name'].upper()}", f"Address: {FAC['addr']}, {FAC['city']}, FL {FAC['zip']}", f"Licensed Capacity: {FAC['beds']} beds",
        "Specialty Licenses: None", "Effective Date: 04/15/2025", "Expiration Date: 04/14/2027"])
    save_truth("ahca-license.pdf", {"kind": "license", "slot": "license", "expect": {"lic": FAC["lic"], "beds": FAC["beds"], "licExp": "2027-04-14"},
                                     "labels": {"lic": "License number", "beds": "Licensed beds", "licExp": "License expires"}})


def letters():
    pdf("eecp-approval-letter.pdf", "PALM BEACH COUNTY DIVISION OF EMERGENCY MANAGEMENT", [
        "{DM060___}", "", f"RE: Environmental Emergency Control Plan - {FAC['name']}", "",
        "Your Environmental Emergency Control Plan (EECP) has been reviewed and APPROVED.",
        "Approval date: {DM060___}", "This approval remains in effect until the next annual submission."])
    save_truth("eecp-approval-letter.pdf", {"kind": "eecp_letter", "slot": "eecp_letter", "expect": {"eecp": "{d-60}"}, "labels": {"eecp": "EECP approval date"},
                                            "note": "Dates are printed as {DM060___} and become 60 days before the day the file is used, so the approval is always current."})
    pdf("fire-approval-letter.pdf", "PALM BEACH COUNTY FIRE RESCUE - FIRE MARSHAL", [
        "Date: {DM120___}", "", f"Facility: {FAC['name']}", "Subject: Fire Safety Plan review", "",
        "The fire safety and evacuation plan for the above facility is APPROVED.", "Inspector: J. Morales, Fire Inspector II"])
    save_truth("fire-approval-letter.pdf", {"kind": "fire_letter", "slot": "fire_letter", "expect": {"fireDate": "{d-120}", "fireAHJ": "Palm Beach County Fire Rescue"},
                                            "labels": {"fireDate": "Fire plan approved", "fireAHJ": "Fire authority"}})
    pdf("utility-bill.pdf", "FLORIDA POWER & LIGHT - MONTHLY STATEMENT", [
        "Account: 1234567890", f"Service address: {FAC['addr']}, {FAC['city']}, FL {FAC['zip']}", "Statement date: 11/02/2025",
        "Amount due: $412.17", "Due date: 11/23/2025", "Usage: 3,412 kWh"])
    save_truth("utility-bill.pdf", {"kind": "other", "slot": "", "expect": {}, "labels": {},
                                    "note": "Not a CEMP document. The app should not file it as an agreement or letter, and no date from it should be used."})


def agreements():
    pdf("transport-agreement.pdf", "EMERGENCY TRANSPORTATION AGREEMENT", [
        f"This agreement is between {FAC['name']} (the Facility) and Sunshine Medical Transport, Inc. (the Provider).",
        f"Facility address: {FAC['addr']}, {FAC['city']}, FL {FAC['zip']}",
        "The Provider will supply 2 wheelchair vans (8 seats each) within 4 hours of a request during an emergency.",
        "Signed: January 14, 2026", "Expires: January 14, 2028", "Provider contact: Dana Ortiz, 561-555-0900"])
    save_truth("transport-agreement.pdf", {"kind": "transport", "slot": "transport", "expect": {"transName": "Sunshine Medical Transport", "transDate": "2026-01-14", "transExp": "2028-01-14"},
                                           "labels": {"transName": "Transport company", "transDate": "Transport signed", "transExp": "Transport expires"},
                                           "seed": {"agreement": {"json": {"kind": "transport", "org": "Sunshine Medical Transport", "signed": "2026-01-14", "expires": "2028-01-14", "names_facility": True, "contact": "Dana Ortiz", "phone": "561-555-0900"}}}})
    pdf("host-agreement.pdf", "MUTUAL AID / RECEIVING FACILITY AGREEMENT", [
        f"{FAC['name']} and Palm Haven Assisted Living agree to receive each other's residents in an evacuation.",
        "Receiving facility: Palm Haven Assisted Living, 4500 Okeechobee Blvd, West Palm Beach, FL 33417",
        "AHCA license: AL24680", "Administrator: Chris Lane, 561-555-0300", "Date signed: 03/02/2026", "Term ends: 03/01/2027"])
    save_truth("host-agreement.pdf", {"kind": "host", "slot": "host", "expect": {"host1": "Palm Haven Assisted Living", "host1Date": "2026-03-02", "host1Exp": "2027-03-01"},
                                      "labels": {"host1": "Receiving facility", "host1Date": "Host signed", "host1Exp": "Host expires"},
                                      "seed": {"agreement": {"json": {"kind": "host", "org": "Palm Haven Assisted Living", "signed": "2026-03-02", "expires": "2027-03-01", "names_facility": True, "addr": "4500 Okeechobee Blvd, West Palm Beach, FL 33417", "lic": "AL24680", "contact": "Chris Lane", "phone": "561-555-0300"}}}})


def blurry():
    im = Image.new("RGB", (1240, 1600), "white"); dr = ImageDraw.Draw(im)
    try: f = ImageFont.truetype("DejaVuSans.ttf", 34)
    except Exception: f = ImageFont.load_default()
    y = 120
    for l in ["STATE OF FLORIDA - AHCA", "ASSISTED LIVING FACILITY LICENSE", f"License Number: {FAC['lic']}", f"Facility: {FAC['name'].upper()}", "Expiration Date: 04/14/2027"]:
        dr.text((100, y), l, fill="black", font=f); y += 70
    im = im.rotate(1.5, fillcolor="white").filter(ImageFilter.GaussianBlur(4.5))
    im.save(os.path.join(OUT, "blurry-scan.jpg"), quality=55)
    save_truth("blurry-scan.jpg", {"kind": "license", "slot": "license", "expect": {}, "labels": {},
                                   "note": "Too blurry to read reliably: the app should say it couldn't read it, never invent a license number or date."})


def hfrs_shot():
    """a plain picture standing in for the registration screenshot (Appendix H); clearly test data, no real branding"""
    im = Image.new("RGB", (1200, 700), "white"); dr = ImageDraw.Draw(im)
    try: f = ImageFont.truetype("DejaVuSans.ttf", 30); fb = ImageFont.truetype("DejaVuSans-Bold.ttf", 36)
    except Exception: f = fb = ImageFont.load_default()
    dr.rectangle([0, 0, 1200, 90], fill=(230, 236, 242)); dr.text((40, 26), "Emergency status database: registration (TEST DATA)", fill=(20, 30, 40), font=fb)
    y = 150
    for l in [f"Facility: {FAC['name']}", f"License: {FAC['lic']}", "Status: Registered", "Contact: Casey Lee, 561-555-0111", WATER]:
        dr.text((60, y), l, fill="black", font=f); y += 70
    im.save(os.path.join(OUT, "hfrs-screenshot.png"))
    save_truth("hfrs-screenshot.png", {"kind": "hfrs", "slot": "hfrs", "expect": {}, "labels": {}, "note": "Stands in for the AHCA emergency status database registration screenshot (Form 3180-5006, 5.8.1, Appendix H)."})


# ------------------------------------------------------------------ last year's plans (county portal layout)
BASE_ITEMS = lambda: [
    ("1.2.1", "Date of last approved plan", ["Approved 11/20/2024"]),
    ("1.3.1", "Facility Name", [FAC["name"]]),
    ("1.3.2", "Facility Address", ["Street Address: " + FAC["addr"], f"City, State Zip: {FAC['city']}, FL {FAC['zip']}", "County: Palm Beach"]),
    ("1.3.3", "Facility Phone", [FAC["ph"]]),
    ("1.3.4", "24 Hour Phone", ["561-555-0199"]),
    ("1.3.5", "AHCA License Number", [FAC["lic"]]),
    ("1.3.6", "Specialty License", ["None"]),
    ("1.4.1", "Licensee", [FAC["licensee"]]),
    ("1.6.1", "Administrator", ["Pat Rivera"]),
    ("1.6.3", "Administrator Cell", ["561-555-0110"]),
    ("1.7.1", "Alternate Administrator", ["Casey Lee"]),
    ("1.7.3", "Alternate Cell", ["561-555-0111"]),
    ("2.2.1", "Licensed Beds", ["16"]),
]


def vend_lines(rows):
    out = []
    for r in rows:
        out += [f"Role (During Emergency): {r['role']}", f"Organization Name: {r['org']}", f"Phone: {r['phone']}"]
    return out


def prior(name, title, extra_items, vend, seed, expect, labels, note=""):
    items = BASE_ITEMS() + extra_items + [("5.2.3", "Contacts", vend_lines(vend))]
    portal(name, title, items)
    base_expect = {"name": FAC["name"], "addr": FAC["addr"], "city": FAC["city"], "zip": FAC["zip"], "lic": FAC["lic"]}
    base_labels = {"name": "Facility name", "addr": "Street address", "city": "City", "zip": "ZIP", "lic": "License number"}
    save_truth(name, {"kind": "prior_cemp", "slot": "renewal", "expect": {**base_expect, **expect}, "labels": {**base_labels, **labels}, "seed": {"import": {"json": seed}}, "note": note})


def priors():
    V = [{"role": "Transportation", "org": "Sunshine Medical Transport", "phone": "561-555-0900"},
         {"role": "Pharmacy", "org": "Burns Road Pharmacy", "phone": "561-555-0440"},
         {"role": "Fuel supplier", "org": "Coastal Diesel Supply", "phone": "561-555-0420"}]
    # A: the plain renewal
    prior("prior-cemp-basic.pdf", "COMPREHENSIVE EMERGENCY MANAGEMENT PLAN - PLAN COPY", [
        ("3.3.1", "Emergency power", ["Generator fuel: diesel, 72 hours on site"]),
        ("3.5.4.1", "Transportation", ["Contracted transport: Sunshine Medical Transport, a 10-seat Ford Transit and an", "8-seat Chevrolet Express. Agreement signed 01/14/2026, expires 01/14/2028."]),
    ], V, {"fields": {"name": FAC["name"], "beds": "16", "fuel": "Diesel", "fuelHrs": "72"}, "evidence": {"fuel": "Generator fuel: diesel, 72 hours on site"},
           "vend": [{"role": "Transportation", "org": "Sunshine Medical Transport", "phone": "561-555-0900", "signed": "2026-01-14", "expires": "2028-01-14"}],
           "veh": [{"type": "van", "year": "2021", "make": "Ford", "model": "Transit", "seats": "10", "wheelchair": "Yes", "owner": "Contracted company", "company": "Sunshine Medical Transport"},
                   {"type": "van", "year": "2022", "make": "Chevrolet", "model": "Express", "seats": "8", "wheelchair": "No", "owner": "Contracted company", "company": "Sunshine Medical Transport"}],
           "notes": []},
          {"beds": 16, "fuel": "Diesel"}, {"beds": "Licensed beds", "fuel": "Fuel"})
    # S09: dates written three ways, and one agreement whose signed and expires dates are reversed in the source
    prior("prior-cemp-dates.pdf", "COMPREHENSIVE EMERGENCY MANAGEMENT PLAN - PLAN COPY", [
        ("3.5.4.1", "Transportation", ["Sunshine Medical Transport agreement. Expires 07/01/2027. Signed July 1, 2025."]),
        ("5.4.1", "Receiving Facility Agreement", ["Palm Haven Assisted Living. Signed 2026-03-02. Valid through March 1, 2027."]),
        ("5.4.3", "Vendor Agreements", ["Burns Road Pharmacy: Signed 2027-02-01, Expires 2026-02-01 (as printed)"]),
    ], V, {"fields": {"name": FAC["name"], "host1": "Palm Haven Assisted Living"}, "evidence": {},
           "vend": [{"role": "Transportation", "org": "Sunshine Medical Transport", "phone": "561-555-0900", "signed": "2025-07-01", "expires": "2027-07-01"},
                    {"role": "Pharmacy", "org": "Burns Road Pharmacy", "phone": "561-555-0440", "signed": "2027-02-01", "expires": "2026-02-01"}],
           "notes": []},
          {"transDate": "2025-07-01", "transExp": "2027-07-01", "host1": "Palm Haven Assisted Living", "host1Date": "2026-03-02", "host1Exp": "2027-03-01", "pharmacySigned": "2027-02-01", "pharmacyExp": "2026-02-01"},
          {"transDate": "Transport signed", "transExp": "Transport expires", "host1": "Receiving facility", "host1Date": "Host signed", "host1Exp": "Host expires", "pharmacySigned": "Pharmacy signed", "pharmacyExp": "Pharmacy expires"},
          "The pharmacy's dates are printed reversed (signed after it expires): the app keeps them exactly as printed and says they look reversed or mistyped.")
    # S10: one agreement already expired, one expiring within 60 days, HFRS registered
    prior("prior-cemp-expired.pdf", "COMPREHENSIVE EMERGENCY MANAGEMENT PLAN - PLAN COPY", [
        ("3.1.2", "AHCA Emergency Status System (HFRS)", ["Registered - Yes", "Casey Lee updates HFRS."]),
        ("3.5.4.1", "Transportation", ["Sunshine Medical Transport. Expires 07/01/2025."]),
        ("5.4.3", "Vendor Agreements", ["Coastal Diesel Supply fuel agreement, expires {SOON_DT_}."]),
    ], V, {"fields": {"name": FAC["name"], "hfrsProof": "Yes", "hfrs": "Casey Lee"}, "evidence": {"hfrsProof": "Registered - Yes"},
           "vend": [{"role": "Transportation", "org": "Sunshine Medical Transport", "phone": "561-555-0900", "signed": "", "expires": "2025-07-01"},
                    {"role": "Fuel supplier", "org": "Coastal Diesel Supply", "phone": "561-555-0420", "signed": "", "expires": "{SOON}"}],
           "notes": []},
          {"transExp": "2025-07-01", "hfrsProof": "Yes", "hfrs": "Casey Lee", "fuelExp": "{SOON}"},
          {"transExp": "Transport expires", "hfrsProof": "Registered in HFRS", "hfrs": "Updates HFRS", "fuelExp": "Fuel agreement expires"},
          "The fuel agreement's date is printed as {SOON_DT_} and filled in when the file is used: 30 days after that day, so it is always inside the 60-day window.")


# ------------------------------------------------------------------ floor plans
P, O = 20, (100, 120)
WALL = 10


def plan_png(name, ft_w, ft_h, rooms, doors, exits, expected_zones, stairs=(), tilt=0, noise=False, note=""):
    """rooms: (name, x0, y0, x1, y1) in feet; doors and exits: (x, y, "h"|"v") gap centres in feet on a wall line"""
    W, H = int(O[0] * 2 + ft_w * P), int(O[1] * 2 + ft_h * P)
    im = Image.new("L", (W, H), 255); dr = ImageDraw.Draw(im)
    X = lambda fx: O[0] + fx * P; Y = lambda fy: O[1] + fy * P
    for (_, x0, y0, x1, y1) in rooms:
        dr.rectangle([X(x0) - WALL / 2, Y(y0) - WALL / 2, X(x1) + WALL / 2, Y(y1) + WALL / 2], outline=0, width=WALL)
    for dd in list(doors) + list(exits):
        fx, fy, o = dd[:3]; g = (dd[3] / 2 if len(dd) > 3 else 1.0) * P
        if o == "h": dr.rectangle([X(fx) - g, Y(fy) - WALL, X(fx) + g, Y(fy) + WALL], fill=255)
        else: dr.rectangle([X(fx) - WALL, Y(fy) - g, X(fx) + WALL, Y(fy) + g], fill=255)
    try: f = ImageFont.truetype("DejaVuSans-Bold.ttf", 18)
    except Exception: f = ImageFont.load_default()
    labels = []
    for (nm, x0, y0, x1, y1) in rooms:
        cx, cy = (X(x0) + X(x1)) / 2, (Y(y0) + Y(y1)) / 2
        tw = dr.textlength(nm, font=f); dr.text((cx - tw / 2, cy - 10), nm, fill=17, font=f); labels.append({"name": nm, "x": cx, "y": cy})
    im = im.convert("RGB")
    if tilt: im = im.rotate(tilt, expand=False, fillcolor="white")
    if noise:
        rnd = random.Random(7); px = im.load()
        for _ in range(W * H // 60):
            x, y = rnd.randrange(W), rnd.randrange(H); v = rnd.randrange(200, 245); px[x, y] = (v, v, v)
        im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(os.path.join(OUT, name))
    t = {"kind": "floor", "slot": "floor", "plan": {"W": W, "H": H, "P": P, "O": list(O), "tilt": tilt,
         "rooms": labels, "exits": [{"x": X(e[0]), "y": Y(e[1]), "stair": False} for e in exits] + [{"x": X(e[0]), "y": Y(e[1]), "stair": True} for e in stairs],
         "zones": expected_zones}, "expect": {}, "labels": {}, "note": note,
         "seed": {"planread": {"json": {"rooms": [{"name": r["name"], "x": r["x"], "y": r["y"], "px": True} for r in labels], "exits": []}}}}
    save_truth(name, t)


def plans():
    # straight corridor, exits at both ends: one zone
    top = [("Bedroom %d" % (i + 1), i * 16, 0, (i + 1) * 16, 12) for i in range(4)]
    bot = [("Bath 1", 0, 17, 12, 30), ("Laundry", 12, 17, 24, 30), ("Kitchen", 24, 17, 44, 30), ("Living room", 44, 17, 64, 30)]
    hall = [("Hallway", 0, 12, 64, 17)]
    doorsS = [(8 + i * 16, 12, "h") for i in range(4)] + [(6, 17, "h"), (18, 17, "h"), (34, 17, "h"), (54, 17, "h")]
    plan_png("plan-straight.png", 64, 30, top + bot + hall, doorsS, [(0, 14.5, "v"), (64, 14.5, "v")], {"max": 1, "exact": 1},
             note="One corridor reaching two exits: one zone with a primary and a secondary route.")
    # L corridor: along the top, then down the right side; exits at the west end and the south end
    rooms = [("Bedroom 1", 0, 0, 14, 12), ("Bedroom 2", 14, 0, 28, 12), ("Bedroom 3", 28, 0, 44, 12), ("Office", 44, 0, 64, 12),
             ("Bedroom 4", 0, 17, 14, 30), ("Bedroom 5", 14, 17, 28, 30), ("Kitchen", 28, 17, 44, 50), ("Living room", 0, 30, 28, 50),
             ("Bedroom 6", 49, 12, 64, 33), ("Bath", 49, 33, 64, 50),
             ("Hallway", 0, 12, 44, 17), ("Hallway 2", 44, 12, 49, 50)]
    doorsL = [(7, 12, "h"), (21, 12, "h"), (36, 12, "h"), (46.5, 12, "h"), (7, 17, "h"), (21, 17, "h"), (36, 17, "h"), (14, 30, "h"),
              (49, 25, "v"), (49, 41, "v"), (44, 14.5, "v", 4.6)]
    plan_png("plan-L.png", 64, 50, rooms, doorsL, [(0, 14.5, "v"), (46.5, 50, "h")], {"max": 1, "exact": 1},
             note="One L-shaped corridor reaching two exits: one zone.")
    # T corridor: across the top, and a branch down the middle; exits at both ends and the bottom of the branch
    rooms = [("Bedroom %d" % (i + 1), i * 16, 0, (i + 1) * 16, 12) for i in range(4)] + \
            [("Bedroom 5", 0, 17, 15, 33), ("Bedroom 6", 0, 33, 15, 50), ("Dining room", 15, 17, 30, 50),
             ("Kitchen", 35, 17, 50, 50), ("Bedroom 7", 50, 17, 64, 33), ("Bedroom 8", 50, 33, 64, 50),
             ("Hallway", 0, 12, 64, 17), ("Hallway 2", 30, 17, 35, 50)]
    doorsT = [(8 + i * 16, 12, "h") for i in range(4)] + [(7, 17, "h"), (57, 17, "h"), (15, 41, "v"), (30, 30, "v"), (35, 30, "v"), (50, 41, "v"), (32.5, 17, "h", 4.6)]
    plan_png("plan-T.png", 64, 50, rooms, doorsT, [(0, 14.5, "v"), (64, 14.5, "v"), (32.5, 50, "h")], {"max": 3},
             note="A T-shaped corridor with three exits: at most 3 zones, and no route may cross a wall.")
    # two floors: floor 1 like the straight plan with two stairwells; floor 2 has only the stairwells as ways out
    f1 = [("Bedroom 1", 0, 0, 14, 12), ("Stair A", 14, 0, 20, 12), ("Bedroom 2", 20, 0, 42, 12), ("Stair B", 42, 0, 48, 12), ("Bedroom 3", 48, 0, 64, 12)] + bot + hall
    dF = [(7, 12, "h"), (17, 12, "h"), (31, 12, "h"), (45, 12, "h"), (56, 12, "h"), (6, 17, "h"), (18, 17, "h"), (34, 17, "h"), (54, 17, "h")]
    plan_png("plan-2floor-1.png", 64, 30, f1, dF, [(0, 14.5, "v"), (64, 14.5, "v")], {"max": 1, "exact": 1}, note="Ground floor: two outside exits.")
    f2 = [("Bedroom 4", 0, 0, 14, 12), ("Stair A", 14, 0, 20, 12), ("Bedroom 5", 20, 0, 42, 12), ("Stair B", 42, 0, 48, 12), ("Bedroom 6", 48, 0, 64, 12),
          ("Bedroom 7", 0, 17, 22, 30), ("Bedroom 8", 22, 17, 44, 30), ("Lounge", 44, 17, 64, 30), ("Hallway", 0, 12, 64, 17)]
    dF2 = [(7, 12, "h"), (31, 12, "h"), (56, 12, "h"), (11, 17, "h"), (33, 17, "h"), (54, 17, "h")]
    plan_png("plan-2floor-2.png", 64, 30, f2, dF2, [], {"max": 1, "exact": 1}, stairs=[(17, 12, "h"), (45, 12, "h")],
             note="Upper floor: the two stairwell doors off one corridor are its exits; one zone, primary to one stair and secondary to the other.")
    # a tilted, noisy scan of the straight plan
    plan_png("plan-tilted.png", 64, 30, top + bot + hall, doorsS, [(0, 14.5, "v"), (64, 14.5, "v")], {"max": 1, "exact": 1}, tilt=3.5, noise=True,
             note="Scanned about 3.5 degrees off square with speckle: walls should still be found.")
    # the county's "no sketch available" picture
    import shutil
    shutil.copy(os.path.join(SRC, "county-no-sketch.png"), os.path.join(OUT, "county-no-sketch.png"))
    save_truth("county-no-sketch.png", {"kind": "floor", "slot": "floor", "placeholder": True, "expect": {}, "labels": {},
                                        "note": "The county's placeholder: it must be rejected with 'The county has no sketch for this address. Upload yours or skip.'"})


if __name__ == "__main__":
    license_doc(); letters(); agreements(); blurry(); hfrs_shot(); priors(); plans()
    names = sorted(f for f in os.listdir(OUT) if not f.endswith(".json"))
    idx = [{"name": n, **{k: v for k, v in json.load(open(os.path.join(OUT, n + ".truth.json"))).items() if k in ("kind", "slot", "note")}} for n in names]
    json.dump(idx, open(os.path.join(OUT, "index.json"), "w"), indent=1)
    print("\n".join(f"{x['name']:28} {x['kind']}" for x in idx))
