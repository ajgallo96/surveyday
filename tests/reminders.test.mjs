// node --test tests/   (no dependencies; core.js only reads env at call time)
import test from "node:test";
import assert from "node:assert/strict";
import { testMail, reminderMail, action, dayIn, todayIn, okTZ } from "../api/_lib/reminders.js";

const fac = { key: "p1", name: "Seagrape Gardens Assisted Living - QA Test", county: "Palm Beach",
  items: [{ id: "fire", type: "fire", label: "Fire approval letter", due: "2027-03-01", doc: true },
          { id: "ex:jan", type: "drills", label: "Fire drill", due: "2027-01-01" },
          { id: "lic", type: "license", label: "AHCA license", due: "2027-08-10", doc: true }] };

test("test email: one message listing every item of the one facility", () => {
  const m = testMail(fac, "https://x/stop", "2026-12-02T23:30:00Z", "America/New_York");
  assert.match(m.subject, /^\[Test\] 3 reminders for Seagrape Gardens/);
  for (const it of fac.items) assert.ok(m.text.includes(action(it, fac.name, fac.county).short), it.id);
  assert.equal((m.text.match(/^- /gm) || []).length, 3);
  assert.ok(!/Your facility/.test(m.html));
  /* the facility name is a heading once, not repeated on every line; every line has a date */
  assert.equal((m.html.match(/Seagrape Gardens Assisted Living - QA Test/g) || []).length, 1);
  for (const l of m.text.split("\n").filter(x => x.startsWith("- "))) assert.match(l, /\d{4}|January|February|March|April|May|June|July|August|September|October|November|December/);
  /* readable: 16px body, unsubscribe at 14px or more */
  assert.match(m.html, /font:16px/); assert.match(m.html, /font-size:14px[^>]*><a href="https:\/\/x\/stop"/);
});

test("subjects carry the year when the date isn't this year", () => {
  const next = String(+todayIn("America/New_York").slice(0, 4) + 1);
  assert.ok(action({ type: "fire", label: "x", due: next + "-03-01" }, "F", "Palm Beach").subj.includes(next));
});

test("local dates: 9 PM Eastern on Dec 2 is still Dec 2", () => {
  const ts = Date.parse("2026-12-03T02:00:00Z");
  assert.equal(dayIn(ts, "America/New_York"), "2026-12-02");
  assert.equal(dayIn(ts, "UTC"), "2026-12-03");
  assert.equal(okTZ("Not/AZone"), "");
});

test("reminder mail takes the timezone without crashing", () => {
  const m = reminderMail(fac.items[0], fac.name, fac.county, "https://x/stop", "2026-12-02T23:30:00Z", "America/Chicago");
  assert.ok(m.subject && m.html);
});

test("enrollments without a facility name are removed and never saved", async () => {
  const { pruneNameless } = await import("../api/remind.js");
  const r = { facilities: { a: { name: "Your facility", items: [] }, b: { name: "", items: [] }, c: { name: "Coral Palms Assisted Living", items: [] } } };
  assert.equal(pruneNameless(r), true);
  assert.deepEqual(Object.keys(r.facilities), ["c"]);
});

test("agreements read naturally and the EECP check has a date", () => {
  assert.match(action({ type: "agreements", label: "Transportation agreements", due: "2027-05-01" }, "F").line, /agreements for F end May 1, 2027/);
  assert.match(action({ type: "agreements", label: "Mutual aid agreement", due: "2027-05-01" }, "F").line, /agreement for F ends/);
  assert.match(action({ type: "eecp", label: "EECP", due: "2027-05-01" }, "F").short, /May 1, 2027/);
});
