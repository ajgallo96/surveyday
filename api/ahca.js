// CEMP Builder: look up a facility's AHCA license by its address.
// Reads AHCA's public FloridaHealthFinder pages server-side (the site doesn't allow
// direct calls from other websites) and returns the license details for the address.
// GET /api/ahca?addr=1050+SW+Bellevue+Ave&zip=34953&lat=27.29&lon=-80.37

const FHF = "https://quality.healthfinder.fl.gov";
const UA = { "user-agent": "Mozilla/5.0 (compatible; SurveydayCEMP/1.0; +https://mysurveyday.com)", accept: "text/html" };
let LIST = null, LIST_AT = 0;

// Pull the JSON array that starts at `from` out of a page, respecting strings.
function sliceJSON(h, from) {
  let depth = 0, inStr = false, esc = false;
  for (let i = from; i < h.length; i++) {
    const c = h[i];
    if (inStr) { if (esc) esc = false; else if (c === "\\") esc = true; else if (c === '"') inStr = false; continue; }
    if (c === '"') inStr = true;
    else if (c === "[" || c === "{") depth++;
    else if (c === "]" || c === "}") { depth--; if (depth === 0) return JSON.parse(h.slice(from, i + 1)); }
  }
  throw new Error("unterminated data");
}

export async function getList() {
  if (LIST && Date.now() - LIST_AT < 12 * 3600e3) return LIST;
  /* tests: a fixed copy of the state's list */
  if (process.env.AHCA_LIST_FILE) { const fs = await import("node:fs"); LIST = JSON.parse(fs.readFileSync(process.env.AHCA_LIST_FILE, "utf8")); LIST_AT = Date.now(); return LIST }
  const r = await fetch(FHF + "/Facility-Provider/ALF?&type=1", { headers: UA });
  if (!r.ok) throw new Error("FloridaHealthFinder HTTP " + r.status);
  const h = await r.text(), k = h.indexOf("const data");
  if (k < 0) throw new Error("FloridaHealthFinder list format changed");
  const raw = sliceJSON(h, h.indexOf("[", k)).flat();
  LIST = raw.filter(f => f && f.Name).map(f => ({
    name: f.Name, file: f.FileNumber, lic: f.LicenseNumber, lid: f.LicenseID, status: f.LicenseStatus,
    addr: f.Address, city: f.City, zip: String(f.Zip || "").slice(0, 5), phone: f.PhoneNumber,
    beds: +f.BedCount || null, lat: +f.Latitude || null, lon: +f.Longitude || null
  }));
  LIST_AT = Date.now();
  return LIST;
}

const SUF = { STREET: "ST", AVENUE: "AVE", ROAD: "RD", DRIVE: "DR", BOULEVARD: "BLVD", LANE: "LN", COURT: "CT", CIRCLE: "CIR", PLACE: "PL", TERRACE: "TER", PARKWAY: "PKWY", HIGHWAY: "HWY", TRAIL: "TRL", WAY: "WAY", NORTH: "N", SOUTH: "S", EAST: "E", WEST: "W", NORTHWEST: "NW", NORTHEAST: "NE", SOUTHWEST: "SW", SOUTHEAST: "SE" };
export const norm = s => String(s || "").toUpperCase().replace(/#.*$|\b(UNIT|APT|STE|SUITE|BLDG)\b.*$/, "").replace(/[^A-Z0-9 ]/g, " ")
  .split(/\s+/).filter(Boolean).map(w => SUF[w] || w).join(" ");
const meters = (a, b, c, d) => { const k = Math.cos(a * Math.PI / 180); return Math.hypot((c - a) * 111320, (d - b) * 111320 * k); };

export function score(f, q) {
  const a = norm(f.addr).split(" "), b = q.addr.split(" ");
  let s = 0;
  const near = q.lat && f.lat ? meters(q.lat, q.lon, f.lat, f.lon) : 1e9;
  if (/^\d+$/.test(b[0] || "") && a[0] !== b[0] && near > 25) return 0; // different house number: a neighbor, not this facility
  if (a[0] && a[0] === b[0]) s += 3; // house number
  const core = w => w.filter(x => !/^\d+$/.test(x) && !/^(N|S|E|W|NW|NE|SW|SE|ST|AVE|RD|DR|BLVD|LN|CT|CIR|PL|TER|WAY)$/.test(x));
  const ca = core(a), cb = core(b);
  if (ca.length && cb.length && ca.some(w => cb.includes(w))) s += 3;
  if (q.zip && f.zip === q.zip) s += 1;
  if (q.lat && f.lat) { const m = meters(q.lat, q.lon, f.lat, f.lon); if (m < 60) s += 3; else if (m < 150) s += 1; }
  return s;
}

async function details(lid) {
  const r = await fetch(FHF + "/Facility-Provider/Facility-Map?LID=" + encodeURIComponent(lid), { headers: UA });
  if (!r.ok) return null;
  const h = await r.text(), k = h.indexOf('[[{"LABEL"');
  if (k < 0) return null;
  const sec = {};
  for (const block of sliceJSON(h, k)) if (Array.isArray(block) && block[0] && block[0].LABEL) sec[block[0].LABEL] = block.slice(1);
  const fd = (sec.FacilityDetails || [])[0] || {};
  const mods = sec.Modifiers || [], power = sec["Emergency Power Data"] || [];
  const date = s => { const m = String(s || "").match(/^(\d+)\/(\d+)\/(\d{4})/); return m ? `${m[3]}-${m[1].padStart(2, "0")}-${m[2].padStart(2, "0")}` : ""; };
  return {
    owner: fd.Owner || "", administrator: fd.Administrator || "", county: fd.County || "",
    licEffective: date(fd.LicenseEffectiveDate), licExpires: date(fd.LicenseExpirationDate), firstLicensed: date(fd.OriginalLicenseDate),
    fieldOffice: fd.FieldOffice || "",
    specialty: mods.filter(m => /specialty/i.test(m.Category || "")).map(m => m.Description),
    power: power.filter(p => /^yes$/i.test(p.Value || "") || p.Category === "Plan Approval").map(p => ({ category: p.Category, item: p.Description, value: p.Value }))
  };
}

export default async function handler(req, res) {
  const q = req.query || {};
  const want = { addr: norm(q.addr), zip: String(q.zip || "").slice(0, 5), lat: +q.lat || null, lon: +q.lon || null };
  if (!want.addr && !want.lat) return res.status(400).json({ error: "addr or lat/lon required" });
  try {
    const list = await getList();
    const ranked = list.map(f => ({ f, s: score(f, want) })).filter(x => x.s >= 6).sort((a, b) => b.s - a.s);
    res.setHeader("Cache-Control", "public, s-maxage=43200, stale-while-revalidate=86400");
    if (!ranked.length) return res.status(200).json({ match: null, count: list.length });
    const best = ranked[0].f;
    /* tests use a fixed list and never call the state's site; live details are capped at 8 seconds */
    const more = process.env.AHCA_LIST_FILE ? null : await Promise.race([details(best.lid), new Promise(ok => setTimeout(() => ok(null), 8000))]).catch(() => null);
    return res.status(200).json({ match: { ...best, ...(more || {}) }, count: list.length, source: "AHCA FloridaHealthFinder" });
  } catch (e) {
    return res.status(502).json({ error: String(e.message || e) });
  }
}
