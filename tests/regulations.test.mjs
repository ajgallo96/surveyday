// FIX PASS 2 regressions that need no browser: the citation table, the import date reader and the AI-cost rules.
// Pieces of cemp/index.html are cut out by their own text and run here, so the test reads the shipped code.
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
const SRC = fs.readFileSync(new URL("../cemp/index.html", import.meta.url), "utf8");
const JSONREGS = JSON.parse(fs.readFileSync(new URL("../qa/regulations.json", import.meta.url), "utf8"));
const AI = fs.readFileSync(new URL("../api/ai.js", import.meta.url), "utf8");
// from `start` to the end of that line, or through `untilText` when given
function cut(start, untilText) {
  const i = SRC.indexOf(start); assert.ok(i >= 0, "missing in app: " + start);
  const j = untilText ? SRC.indexOf(untilText, i) + untilText.length : SRC.indexOf("\n", i);
  return SRC.slice(i, j);
}
const regsSrc = cut("const REGS=");
const REGS = JSON.parse(regsSrc.slice("const REGS=".length).replace(/;\s*$/, ""));
const CLS = { REGULATION: "R", COUNTY: "C", "SITE POLICY": "S" };

test("the app's citation table is qa/regulations.json (same ids, citations and classes)", () => {
  const want = Object.fromEntries(JSONREGS.items.map(x => [x.id, [x.citation, CLS[x.class]]]));
  assert.deepEqual(Object.keys(REGS).sort(), Object.keys(want).sort());
  for (const [id, [cit, cls]] of Object.entries(want)) { assert.equal(REGS[id][0], cit, id); assert.equal(REGS[id][1], cls, id) }
  for (const x of JSONREGS.items) if (x.class !== "SITE POLICY") assert.ok(x.source && /^https:/.test(x.source), x.id + " has a source");
});

test("every citation id the app names exists, and a SITE item is never NEEDED", () => {
  const ids = new Set(Object.keys(REGS));
  for (const m of SRC.matchAll(/"((?:R0\d\d|PBC|SP|F)-[A-Za-z0-9.-]+)"/g)) {
    const id = m[1]; if (/^F-/.test(id)) continue; // form items fall back to their parent item by design
    assert.ok(ids.has(id), "unknown citation id " + id);
  }
  const ctx = new Function(`${regsSrc}
    ${cut("const CITES=[", "];")}
    ${cut("const KCITE=", "[1];")}
    ${cut("function cite(", "return C}")}
    return {cite,citeOf}`)();
  const out = ctx.cite([{ k: "x", t: "An agreement runs out on Jan 2, 2027 (within 60 days)", lvl: "stop" }, { k: "fuelHrs", t: "Fuel for 72 hours", lvl: "stop" }]);
  assert.equal(out[0].cls, "S"); assert.equal(out[0].lvl, "fix"); assert.match(out[0].t, /^Recommended: /);
  assert.equal(out[1].cite, "R025-1b"); assert.equal(out[1].lvl, "stop");
});

const dates = new Function(`${cut("const MON3=")}${cut("const DATE_RE=")}
  ${cut("function parseDate(", "padStart(2,\"0\")}`}")}
  ${cut("const SIGN_RE=")}
  ${cut("function labeledDates(", "\n return out}")}
  return {parseDate,labeledDates}`)();

test("the date reader is deterministic and reads the formats in last year's plans", () => {
  const P = dates.parseDate;
  assert.equal(P("Expires 07/01/2025"), "2025-07-01");
  assert.equal(P("Exp. Jul. 1, 2025"), "2025-07-01");
  assert.equal(P("valid through September 30, 2026"), "2026-09-30");
  assert.equal(P("Sept 3, 2026"), "2026-09-03");
  assert.equal(P("2026-12-03"), "2026-12-03");
  assert.equal(P("12/3/26"), "2026-12-03");
  assert.equal(P("13/45/2026"), "");
  assert.equal(P("no date here"), "");
});

test("each vendor keeps its own dates and the line they came from (never copied between rows)", () => {
  const doc = "Coastal Medical Transport  signed: 01/15/2025  expires: 07/01/2025\nGreen Pharmacy   Expires: 03/01/2025  Signed: 03/01/2026\nOcean Generator Service";
  const a = dates.labeledDates(doc, "Coastal Medical Transport");
  assert.deepEqual([a.signed, a.exp], ["2025-01-15", "2025-07-01"]); assert.match(a.src, /Coastal Medical/);
  const b = dates.labeledDates(doc, "Green Pharmacy");
  assert.deepEqual([b.signed, b.exp], ["2026-03-01", "2025-03-01"], "reversed dates are kept as printed");
  const c = dates.labeledDates(doc, "Ocean Generator Service");
  assert.deepEqual([c.signed, c.exp], ["", ""], "a row with no dates gets none from its neighbours");
});

test("import says 'Added N', matching the 'Add N' button", () => {
  assert.match(SRC, /Added \$\{promised\}/);
  assert.ok(!/Imported \$\{promised\}/.test(SRC));
});

test("AI cost: nothing reviews on open or navigation; test projects can't run up a bill", () => {
  assert.match(SRC, /function reviewSoon\(gi\)\{\}/, "reviewSoon is a no-op");
  assert.match(SRC, /sd-revauto:/, "the automatic re-check on Review & send is rate-limited per project");
  assert.match(AI, /QA_DAILY_BUDGET/); assert.match(AI, /x-sd-test/);
  assert.match(fs.readFileSync(new URL("../qa/qa.js", import.meta.url), "utf8"), /This uses AI credits/);
});

test("a map-service failure says what happened and offers a retry", () => {
  assert.match(SRC, /Couldn.t reach the map service/);
  assert.match(SRC, /data-lookretry/);
});
