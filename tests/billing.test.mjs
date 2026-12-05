// Pricing rules in api/_lib/billing.js, against an in-memory store: founding price for the first FOUNDING_LIMIT paid
// facilities, then standard; 20% off every facility once an account has 3; live Stripe keys ignored until approved.
import test from "node:test"; import assert from "node:assert/strict";
process.env.KV_REST_API_URL = "https://kv.test"; process.env.KV_REST_API_TOKEN = "t"; process.env.FOUNDING_LIMIT = "2";
const db = new Map(), sets = new Map();
globalThis.fetch = async (u, o) => { const [c, ...a] = JSON.parse(o.body); let r = null;
  if (c === "GET") r = db.get(a[0]) ?? null; if (c === "SET") { db.set(a[0], a[1]); r = "OK" } if (c === "DEL") r = db.delete(a[0]) ? 1 : 0;
  if (c === "SADD") { (sets.get(a[0]) || sets.set(a[0], new Set()).get(a[0])).add(a[1]); r = 1 } if (c === "SMEMBERS") r = [...(sets.get(a[0]) || [])]; if (c === "SCARD") r = (sets.get(a[0]) || new Set()).size;
  return { ok: true, json: async () => ({ result: r }) } };
const B = await import("../api/_lib/billing.js");
const lic = n => ({ license: String(n), name: "F" + n, addr: "1 A St", city: "X", zip: "33460" });

test("founding price until the founding spots are gone, then standard", async () => {
  let q = await B.quote("a@x.com"); assert.equal(q.next.plan, "founding"); assert.equal(q.next.price, 19900); assert.equal(q.foundingLeft, 2);
  await B.activate({ email: "a@x.com", lic: lic(1), plan: "founding", base: 19900, mode: "test" });
  await B.activate({ email: "b@x.com", lic: lic(2), plan: "founding", base: 19900, mode: "test" });
  q = await B.quote("c@x.com"); assert.equal(q.foundingLeft, 0); assert.equal(q.next.plan, "standard"); assert.equal(q.next.price, 29900);
});
test("three facilities: 20% off each, founding and standard alike", async () => {
  await B.activate({ email: "a@x.com", lic: lic(3), plan: "standard", base: 29900, mode: "test" });
  let q = await B.quote("a@x.com"); assert.equal(q.next.multi, true); assert.equal(q.next.price, 23920);
  await B.activate({ email: "a@x.com", lic: lic(4), plan: "standard", base: 29900, mode: "test" });
  const fs = await B.facilitiesOf("a@x.com"); assert.equal(fs.length, 3);
  assert.deepEqual(fs.map(f => f.price).sort(), [15920, 23920, 23920]); assert.ok(fs.every(f => f.multi));
});
test("one license belongs to one account", async () => {
  await assert.rejects(B.activate({ email: "z@x.com", lic: lic(1), plan: "standard", base: 29900, mode: "test" }), /another account/);
});
test("license numbers normalize; live keys stay off until approved", async () => {
  assert.equal(B.normLic("AL 012345"), "12345"); assert.equal(B.normLic("al-90001"), "90001"); assert.equal(B.normLic("abc"), "");
  process.env.STRIPE_SECRET_KEY = "sk_live_x"; assert.equal(B.stripeKey(), ""); assert.equal(B.billingMode(), "test");
  process.env.BILLING_LIVE = "1"; assert.equal(B.billingMode(), "live");
  process.env.STRIPE_SECRET_KEY = "sk_test_x"; delete process.env.BILLING_LIVE; assert.equal(B.billingMode(), "stripe-test");
  delete process.env.STRIPE_SECRET_KEY;
});
test("an ended plan no longer counts", async () => {
  assert.equal(B.isActive({ status: "active", renews: "2000-01-01" }), false);
  assert.equal(B.isActive({ status: "canceling", renews: "2999-01-01" }), true);
  assert.equal(B.isActive({ status: "canceled", renews: "2999-01-01" }), false);
});
test("the snapshot's county data matches the CEMP Builder's", async () => {
  const { execFileSync } = await import("node:child_process");
  assert.match(execFileSync("node", ["qa/tools/make_snapshot_data.mjs", "--check"], { encoding: "utf8" }), /up to date/);
});
test("live site: checkout waits for Stripe (admins excepted); test purchases there don't use founding spots", async () => {
  process.env.VERCEL_ENV = "production"; process.env.ADMIN_EMAILS = "boss@x.com";
  assert.equal(B.checkoutOpen("someone@x.com"), false); assert.equal(B.checkoutOpen(""), false); assert.equal(B.checkoutOpen("boss@x.com"), true);
  const before = (await B.quote("boss@x.com")).foundingLeft;
  await B.activate({ email: "boss@x.com", lic: lic(77), plan: "founding", base: 19900, mode: "test" });
  assert.equal((await B.quote("boss@x.com")).foundingLeft, before);
  process.env.STRIPE_SECRET_KEY = "sk_test_x"; assert.equal(B.checkoutOpen("someone@x.com"), true);
  delete process.env.STRIPE_SECRET_KEY; delete process.env.VERCEL_ENV; assert.equal(B.checkoutOpen("someone@x.com"), true);
});
