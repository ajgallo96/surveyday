// Private contact list for Surveyday admins (ADMIN_EMAILS). Requires a signed-in admin session.
// GET  /api/admin                          -> {users:[...]}
// POST /api/admin {action:"paid", email, paid}  -> marks an account as paid or free
// GET  /api/admin?view=cleanup             -> {enrollments:[...], projects:[...]} for removing QA data
// POST /api/admin {action:"cleanup", enrollments:[email], projects:[{owner,id}]} -> removes them (at most 200 each)
import { pruneOrphans } from "./remind.js";
import { kv, kvJSON, body, sessionEmail, sameSite, ADMINS, isPaid, normEmail, storeReady } from "./_lib/core.js";

export default async function handler(req, res) {
  res.setHeader("cache-control", "no-store");
  if (!storeReady()) return res.status(503).json({ error: "Accounts aren't switched on yet." });
  const me = await sessionEmail(req);
  if (!me) return res.status(401).json({ error: "Sign in first." });
  if (!ADMINS().includes(me)) return res.status(403).json({ error: "This page is for Surveyday admins." });

  if (req.method === "POST") {
    if (!sameSite(req)) return res.status(403).json({ error: "Missing header." });
    const b = body(req), email = normEmail(b.email);
    if (b.action === "cleanup") {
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

  if (String((req.query || {}).view || new URL(req.url, "http://x").searchParams.get("view") || "") === "cleanup") {
    const enrollments = [], projects = [];
    for (const e of ((await kv("SMEMBERS", "r2:users")) || [])) {
      const r = await kvJSON("r2:u:" + e);
      /* facilities of deleted projects are removed as soon as this list is opened */
      if (r && await pruneOrphans(r, e)) await kv("SET", "r2:u:" + e, JSON.stringify(r));
      if (!r) { enrollments.push({ email: e, on: false, gone: true, facilities: [] }); continue }
      enrollments.push({ email: e, to: r.email || e, on: !!r.on, updated: r.updated || r.created || "", facilities: Object.values(r.facilities || {}).map(f => ({ name: f.name, dates: (f.items || []).length })) });
    }
    for (const e of ((await kv("SMEMBERS", "users")) || [])) for (const id of ((await kv("SMEMBERS", "uproj:" + e)) || [])) {
      const m = await kvJSON("proj:" + id); if (m) projects.push({ id, owner: e, name: m.name, addr: (m.info || {}).addr || "", updated: m.updated || "" });
    }
    return res.status(200).json({ enrollments, projects });
  }
  const emails = (await kv("SMEMBERS", "users")) || [], users = [];
  for (const email of emails) {
    const u = await kvJSON("user:" + email); if (!u) continue;
    const ids = (await kv("SMEMBERS", "uproj:" + email)) || [], projects = [];
    for (const id of ids) { const m = await kvJSON("proj:" + id); if (m) projects.push({ name: m.name, county: (m.info || {}).county || "", addr: (m.info || {}).addr || "", pct: (m.info || {}).pct || 0, updated: m.updated }) }
    users.push({ email, created: u.created, last: u.last, logins: u.logins || 0, optIn: !!u.optIn, paid: isPaid(email, u), paidManual: !!u.paid, projects });
  }
  users.sort((a, b) => String(b.created).localeCompare(String(a.created)));
  return res.status(200).json({ users });
}
