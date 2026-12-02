// Private contact list for Surveyday admins (ADMIN_EMAILS). Requires a signed-in admin session.
// GET  /api/admin                          -> {users:[...]}
// POST /api/admin {action:"paid", email, paid}  -> marks an account as paid or free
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
    if (b.action !== "paid") return res.status(400).json({ error: "Unknown action." });
    const u = await kvJSON("user:" + email); if (!u) return res.status(404).json({ error: "No account with that email." });
    u.paid = !!b.paid; u.paidAt = u.paid ? new Date().toISOString() : null;
    await kv("SET", "user:" + email, JSON.stringify(u));
    return res.status(200).json({ ok: true, paid: isPaid(email, u) });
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
