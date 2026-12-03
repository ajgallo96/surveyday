// Every statute and rule the app cites must be on this list. Add to it only after checking the citation is correct
// for an assisted living facility's CEMP (or, for zoning/fee notes, for that note's context).
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
const ALLOW = new Map([
  ["Chapter 252", "Emergency management (F.S.)"],
  ["Chapter 408", "Health care licensing, Part II (F.S.)"],
  ["s. 408.821", "Emergency management planning for licensees (F.S.)"],
  ["Chapter 429", "Assisted living facilities, Part I (F.S.)"],
  ["s. 419.001", "Siting of community residential homes: only in the house-choosing zoning note"],
  ["Chapter 59A-35", "Health care licensing procedures (F.A.C.)"],
  ["Chapter 59A-36", "Assisted living facility rules (F.A.C.)"],
  ["59A-36.019", "Emergency management, incl. training new staff within 30 days (F.A.C.)"],
  ["59A-36.025", "Emergency environmental control / EECP (F.A.C.)"],
  ["Chapter 27P-20", "County plan review fee schedule (F.A.C.)"],
]);
const RX = /(?:Chapter|chapter|Section|section|ss?\.|Rules?) ?[0-9]{2,3}[A-Z]?(?:-[0-9]+)?(?:\.[0-9]+)?|\b[0-9]{2}[A-Z]-[0-9]+\.[0-9]+/g;
const files = ["cemp/index.html", ...fs.readdirSync("api").filter(f => f.endsWith(".js")).map(f => "api/" + f), ...fs.readdirSync("api/_lib").map(f => "api/_lib/" + f)];
test("every cited statute or rule is on the allow-list", () => {
  const bad = [];
  for (const f of files) {
    const src = fs.readFileSync(new URL("../" + f, import.meta.url), "utf8");
    for (const m of src.matchAll(RX)) {
      const c = m[0].replace(/^(Rules?|Section|section) /, "").replace(/^chapter/, "Chapter");
      if (![...ALLOW.keys()].some(k => c === k || c.endsWith(k))) bad.push(`${f}: ${m[0]}`);
    }
  }
  assert.deepEqual(bad, []);
});
test("Chapter 419 is never cited as a CEMP legal authority", () => {
  const src = fs.readFileSync(new URL("../cemp/index.html", import.meta.url), "utf8");
  assert.ok(!/Chapter 419/.test(src));
});
