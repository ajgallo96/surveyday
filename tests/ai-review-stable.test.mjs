// The reviewer gives the same plan the same answer: temperature 0, and a cached result for the same text.
// The AI service is mocked: each real call returns a different answer, so identical results prove the cache works.
import test from "node:test";
import assert from "node:assert/strict";

process.env.ANTHROPIC_API_KEY = "test-key";
process.env.KV_REST_API_URL = "https://kv.test";
process.env.KV_REST_API_TOKEN = "t";
/* the AI helper is for accounts with a plan: this test signs in as an admin */
process.env.ADMIN_EMAILS = "reviewer@example.com";
const SID = "a".repeat(64), { createHash } = await import("node:crypto");
const db = new Map([["sess:" + createHash("sha256").update(SID).digest("hex"), JSON.stringify({ email: "reviewer@example.com" })]]), sent = [];
let n = 0;
globalThis.fetch = async (u, o) => {
  u = String(u);
  if (u.startsWith("https://kv.test")) {
    const [c, k, v] = JSON.parse(o.body);
    const r = c === "GET" ? db.get(k) ?? null : c === "SET" ? (db.set(k, v), "OK") : null;
    return { ok: true, json: async () => ({ result: r }) };
  }
  sent.push(JSON.parse(o.body));
  n++;
  const items = n === 1 ? [] : [{ item: "3.1", level: "fix", note: "random " + n }];
  return { ok: true, json: async () => ({ stop_reason: "end_turn", content: [{ type: "text", text: JSON.stringify({ items }) }] }) };
};
const { default: handler } = await import("../api/ai.js");

const call = body => new Promise(done => {
  const res = { code: 0, status(c) { this.code = c; return this }, json(j) { done({ code: this.code, j }) }, setHeader() { } };
  handler({ method: "POST", headers: { "x-forwarded-for": "1.2.3.4", cookie: "sd_s=" + SID }, body }, res);
});

test("three reviews of the same plan text are identical, and only one reaches the AI service (temperature 0)", async () => {
  const body = { task: "review", county: "Palm Beach", section: "Whole plan", facts: "1.3.1 Facility name: Banyan Test Assisted Living\n3.3.1 Generator: 22 kW propane" };
  const a = await call(body), b = await call(body), c = await call(body);
  assert.equal(a.code, 200);
  assert.deepEqual(a.j.json, b.j.json);
  assert.deepEqual(b.j.json, c.j.json);
  assert.equal(b.j.cached, true);
  assert.equal(sent.length, 1);
  assert.equal(sent[0].temperature, 0);
});

test("a changed answer asks again", async () => {
  const before = sent.length;
  await call({ task: "review", county: "Palm Beach", section: "Whole plan", facts: "1.3.1 Facility name: Other Facility" });
  assert.equal(sent.length, before + 1);
});
