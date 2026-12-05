// The test copy (Vercel preview) keeps its data apart from the live site: every key gets the "pv:" prefix, so a test
// purchase, account or license there never touches live data. The live site and local tests use plain keys.
import test from "node:test"; import assert from "node:assert/strict";
const sent = [];
globalThis.fetch = async (u, o) => { sent.push(JSON.parse(o.body)); return { ok: true, json: async () => ({ result: "OK" }) } };
process.env.KV_REST_API_URL = "https://kv.test"; process.env.KV_REST_API_TOKEN = "t";
test("on the test copy every key is prefixed; links point at the test copy", async () => {
  process.env.VERCEL_ENV = "preview"; process.env.VERCEL_BRANCH_URL = "surveyday-git-redesign-surveyday.vercel.app";
  const C = await import("../api/_lib/core.js?preview");
  await C.kv("SET", "fac:90001", "x"); await C.kv("SADD", "founding:lics", "90001");
  assert.deepEqual(sent.map(c => c[1]), ["pv:fac:90001", "pv:founding:lics"]);
  assert.equal(C.SITE, "https://surveyday-git-redesign-surveyday.vercel.app");
});
test("on the live site keys are unchanged", async () => {
  sent.length = 0; process.env.VERCEL_ENV = "production";
  const C = await import("../api/_lib/core.js?live");
  await C.kv("SET", "fac:90001", "x"); assert.equal(sent[0][1], "fac:90001");
});
