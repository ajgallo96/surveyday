// Prints, as JSON, what each county page shows: the same reviewing office, submission, documents and send-back
// details the free snapshot shows (assets/countyinfo.js on snapshot/counties.js). Used by make_layouts.py.
import { createRequire } from "node:module"; import path from "node:path"; import { fileURLToPath } from "node:url";
const require = createRequire(import.meta.url), ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
globalThis.window = globalThis;
require(path.join(ROOT, "snapshot/counties.js")); require(path.join(ROOT, "assets/countyinfo.js"));
const slug = n => n.toLowerCase().replace(/\./g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") + "-county";
const out = SD_COUNTIES.map(c => {
  const cx = c.cx || {}, verified = !!(cx.verified && !cx.partial);
  return { n: c.n, slug: slug(c.n), verified, updated: cx.verified || "December 2026", method: c.m || "", fee: cx.fee || c.fee || "",
    office: c.n === "Palm Beach" ? "Palm Beach County Office of Emergency Management" : c.n + " County Emergency Management",
    ph: c.ph || "", countyHTML: SDC.countyHTML(c), docs: SDC.docs(c), back: SDC.back(c), extras: (cx.uploads || c.extras || []).map(SDC.expand),
    ahca: c.ahca || null };
});
process.stdout.write(JSON.stringify({ counties: out, regs: window.SD_REGS }));
