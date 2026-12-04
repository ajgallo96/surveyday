// Private contact list for Surveyday admins (ADMIN_EMAILS). Requires a signed-in admin session.
// GET  /api/admin                          -> {users:[...]}
// POST /api/admin {action:"paid", email, paid}  -> marks an account as paid or free
// GET  /api/admin?view=cleanup             -> {enrollments:[...], projects:[...]} for removing QA data
// POST /api/admin {action:"cleanup", enrollments:[email], projects:[{owner,id}]} -> removes them (at most 200 each; more than one project only if all are test projects)
// GET  /api/admin?view=tests | POST {action:"delete-tests", ids?}  -> test projects made by the QA tools; only those are removed
// GET  /api/admin?view=replay | POST {action:"replay-put", entries} | {action:"replay-clear"} -> recorded AI answers for Replay
import { pruneOrphans } from "./remind.js";
import { kv, kvJSON, body, sessionEmail, sameSite, ADMINS, isPaid, normEmail, storeReady, sendMail, mailReady, env } from "./_lib/core.js";

async function testProjects() {
  const out = [];
  for (const e of ((await kv("SMEMBERS", "users")) || [])) for (const id of ((await kv("SMEMBERS", "uproj:" + e)) || [])) {
    const m = await kvJSON("proj:" + id); if (m && m.test) out.push({ id, owner: e, name: m.name, scenario: m.scenario || "", created: m.created, updated: m.updated || "" });
  }
  return out;
}
export default async function handler(req, res) {
  res.setHeader("cache-control", "no-store");
  if (!storeReady()) return res.status(503).json({ error: "Accounts aren't switched on yet." });
  const me = await sessionEmail(req);
  if (!me) return res.status(401).json({ error: "Sign in first." });
  if (!ADMINS().includes(me)) return res.status(403).json({ error: "This page is for Surveyday admins." });

  if (req.method === "POST") {
    if (!sameSite(req)) return res.status(403).json({ error: "Missing header." });
    const b = body(req), email = normEmail(b.email);
    /* test projects made by the QA tools; real projects are never removed here */
    /* QA "Simulate AI outage": the same admin alert a real billing error raises (banner + one email), marked simulated */
    if (b.action === "simulate-ai-alert") {
      const text = "(simulated) invalid_request_error: Your credit balance is too low to access the Anthropic API.";
      await kv("SET", "aialert", JSON.stringify({ kind: "billing", status: 400, text, at: Date.now(), first: Date.now(), simulated: true }), "EX", 3600);
      let mailed = false;
      if (mailReady() && (await kv("SET", "aialert:mail:sim", "1", "NX", "EX", 3600))) { try { await sendMail(env("ALERT_EMAIL") || ADMINS()[0], "[Simulated] Surveyday AI is down: the AI provider's credit or billing", `This is a test from the QA panel's "Simulate AI outage".\n\nProvider said (400): ${text}\n\nA real outage sends this email once every 6 hours while it lasts.`); mailed = true } catch (e) { } }
      return res.status(200).json({ ok: true, mailed });
    }
    if (b.action === "delete-tests") {
      const want = new Set((Array.isArray(b.ids) ? b.ids : []).map(String)); let n = 0; const names = [];
      for (const p of await testProjects()) { if (want.size && !want.has(p.id)) continue; const m = await kvJSON("proj:" + p.id); if (!m || !m.test) continue;
        for (let i = 0; i < (m.parts || 0); i++) await kv("DEL", `pdata:${m.id}:${m.rev}:${i}`);
        await kv("DEL", "proj:" + m.id); await kv("SREM", "uproj:" + m.owner, m.id); n++; names.push(m.name) }
      return res.status(200).json({ ok: true, deleted: n, names });
    }
    /* AI answers recorded live for test projects, so Replay gives the same answer every time (QA tools) */
    if (b.action === "replay-put") {
      const E = b.entries && typeof b.entries === "object" ? b.entries : {}; let n = 0;
      for (const [k, v] of Object.entries(E).slice(0, 200)) { if (!/^[a-z]+:[a-f0-9]{16,64}$/.test(k)) continue; const j = JSON.stringify(v); if (j.length > 200000) continue; await kv("SET", "qa:ai:" + k, j); await kv("SADD", "qa:ai", k); n++ }
      return res.status(200).json({ ok: true, stored: n });
    }
    if (b.action === "replay-clear") { for (const k of ((await kv("SMEMBERS", "qa:ai")) || [])) { await kv("DEL", "qa:ai:" + k); await kv("SREM", "qa:ai", k) } return res.status(200).json({ ok: true }) }
    if (b.action === "cleanup") {
      /* bulk removal is for test data only: real projects go one at a time */
      const pl = (Array.isArray(b.projects) ? b.projects : []);
      if (pl.length > 1) for (const p of pl) { const m = await kvJSON("proj:" + String(p && p.id || "")); if (m && !m.test) return res.status(400).json({ error: "Real projects can't be removed in bulk. Select test projects only, or remove a real project on its own." }) }
      let enr = 0, prj = 0;
      for (const e of (Array.isArray(b.enrollments) ? b.enrollments : []).slice(0, 200).map(normEmail).filter(Boolean)) {
        const r = await kvJSON("r2:u:" + e);
        if (r) { if (r.tok) await kv("DEL", "r2:tok:" + r.tok); for (const a of new Set([r.email, e].filter(Boolean).map(normEmail))) await kv("DEL", "r2:addr:" + a); await kv("DEL", "r2:u:" + e); enr++ }
        await kv("SREM", "r2:users", e);
      }
      for (const p of (Array.isArray(b.projects) ? b.projects : []).slice(0, 200)) {
        const owner = normEmail(p && p.owner), id = String(p && p.id || "").replace(/[^\w-]/g, "").slice(0, 80); if (!owner || !id) continue;
        const m = await kvJSON("proj:" + id); if (!m || normEmail(m.owner || owner) !== owner) { await kv("SREM", "uproj:" + owner, id); continue }
        for (let i = 0; i < (m.parts || 0); i++) await kv("DEL", `pdata:${id}:${m.rev}:${i}`);
        await kv("DEL", "proj:" + id); await kv("SREM", "uproj:" + owner, id); prj++;
        const u = await kvJSON("user:" + owner); if (u) { u.projects = Math.max(0, (u.projects || 1) - 1); await kv("SET", "user:" + owner, JSON.stringify(u)) }
      }
      return res.status(200).json({ ok: true, enrollments: enr, projects: prj });
    }
    if (b.action !== "paid") return res.status(400).json({ error: "Unknown action." });
    const u = await kvJSON("user:" + email); if (!u) return res.status(404).json({ error: "No account with that email." });
    u.paid = !!b.paid; u.paidAt = u.paid ? new Date().toISOString() : null;
    await kv("SET", "user:" + email, JSON.stringify(u));
    return res.status(200).json({ ok: true, paid: isPaid(email, u) });
  }

  const view = String((req.query || {}).view || new URL(req.url, "http://x").searchParams.get("view") || "");
  if (view === "leads") { const out = []; for (const id of ((await kv("SMEMBERS", "leads")) || [])) { const v = await kvJSON("lead:" + id); if (v) out.push({ id, ...v }) } out.sort((x, y) => String(y.at).localeCompare(String(x.at))); return res.status(200).json({ leads: out }) }
  if (view === "messages") { const out = []; for (const id of ((await kv("SMEMBERS", "msgs")) || [])) { const v = await kvJSON("msg:" + id); if (v) out.push({ id, ...v }) } out.sort((x, y) => String(y.at).localeCompare(String(x.at))); return res.status(200).json({ messages: out }) }
  if (view === "tests") return res.status(200).json({ projects: await testProjects() });
  /* AI calls and estimated cost: today, the last 7 days, per project (QA panel) */
  if (view === "aiusage") { const alert = await kvJSON("aialert"); const days = []; for (let i = 0; i < 7; i++) { const dt = new Date(Date.now() - i * 864e5).toISOString().slice(0, 10); const v = await kvJSON("aiu:" + dt); days.push({ day: dt, ...(v || {}) }) } return res.status(200).json({ alert, days, budget: +process.env.QA_DAILY_BUDGET || 2 }) }
  if (view === "replay") { const out = {}; for (const k of ((await kv("SMEMBERS", "qa:ai")) || [])) { const v = await kvJSON("qa:ai:" + k); if (v) out[k] = v } return res.status(200).json({ entries: out }) }
  if (view === "cleanup") {
    const enrollments = [], projects = [];
    for (const e of ((await kv("SMEMBERS", "r2:users")) || [])) {
      const r = await kvJSON("r2:u:" + e);
      /* facilities of deleted projects are removed as soon as this list is opened */
      if (r && await pruneOrphans(r, e)) await kv("SET", "r2:u:" + e, JSON.stringify(r));
      if (!r) { enrollments.push({ email: e, on: false, gone: true, facilities: [] }); continue }
      enrollments.push({ email: e, to: r.email || e, on: !!r.on, updated: r.updated || r.created || "", facilities: Object.values(r.facilities || {}).map(f => ({ name: f.name, dates: (f.items || []).length })) });
    }
    for (const e of ((await kv("SMEMBERS", "users")) || [])) for (const id of ((await kv("SMEMBERS", "uproj:" + e)) || [])) {
      const m = await kvJSON("proj:" + id); if (m) projects.push({ id, owner: e, name: m.name, addr: (m.info || {}).addr || "", updated: m.updated || "", test: !!m.test });
    }
    return res.status(200).json({ enrollments, projects });
  }
  const emails = (await kv("SMEMBERS", "users")) || [], users = [];
  for (const email of emails) {
    const u = await kvJSON("user:" + email); if (!u) continue;
    const ids = (await kv("SMEMBERS", "uproj:" + email)) || [], projects = [];
    for (const id of ids) { const m = await kvJSON("proj:" + id); if (m && !m.test) projects.push({ name: m.name, county: (m.info || {}).county || "", addr: (m.info || {}).addr || "", pct: (m.info || {}).pct || 0, updated: m.updated }) }
    users.push({ email, created: u.created, last: u.last, logins: u.logins || 0, optIn: !!u.optIn, paid: isPaid(email, u), paidManual: !!u.paid, projects });
  }
  users.sort((a, b) => String(b.created).localeCompare(String(a.created)));
  return res.status(200).json({ users });
}
