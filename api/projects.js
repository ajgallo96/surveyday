// Saved projects (one per facility or location) for signed-in accounts.
// GET  /api/projects                        -> {projects:[meta], limit}
// GET  /api/projects?id=ID                  -> {meta}
// GET  /api/projects?id=ID&part=N           -> {data} one chunk of the saved plan
// POST {action:"create", name, test?}         -> {meta}     (free accounts: 1 project; test:true only for admins, never counted)
// POST {action:"put", id, up, part, of, data} -> stores one chunk of an upload
// POST {action:"commit", id, up, of, base, force, info} -> makes the upload the saved copy
// POST {action:"rename", id, name} | {action:"delete", id}
// The plan is compressed in the browser and sent in chunks so large floor plan images fit.
import { kv, kvJSON, rand, body, sessionEmail, sameSite, projectLimit, storeReady, ADMINS, isPaid } from "./_lib/core.js";
import { normLic, isActive } from "./_lib/billing.js";

export const config = { api: { bodyParser: { sizeLimit: "4mb" } } };
const MAXPART = 900000, MAXPARTS = 24;
const clean = s => String(s || "").replace(/\s+/g, " ").trim().slice(0, 90);
const pub = m => ({ id: m.id, name: m.name, license: m.license || "", created: m.created, updated: m.updated, rev: m.rev, parts: m.parts, size: m.size || 0, info: m.info || {}, ...(m.test ? { test: true, scenario: m.scenario || "" } : {}) });

export default async function handler(req, res) {
  res.setHeader("cache-control", "no-store");
  if (!storeReady()) return res.status(503).json({ error: "Accounts aren't switched on yet." });
  const email = await sessionEmail(req);
  if (!email) return res.status(401).json({ error: "Sign in first." });
  const user = await kvJSON("user:" + email), limit = projectLimit(email, user);
  const own = async id => { if (!/^[a-f0-9]{24}$/.test(String(id || ""))) return null; const m = await kvJSON("proj:" + id); return m && m.owner === email ? m : null };

  if (req.method === "GET") {
    const { id, part } = req.query || {};
    if (!id) {
      const ids = (await kv("SMEMBERS", "uproj:" + email)) || [], list = [];
      for (const pid of ids) { const m = await kvJSON("proj:" + pid); if (m) list.push(pub(m)); else await kv("SREM", "uproj:" + email, pid) }
      list.sort((a, b) => String(b.updated || b.created).localeCompare(String(a.updated || a.created)));
      return res.status(200).json({ projects: list, limit });
    }
    const m = await own(id); if (!m) return res.status(404).json({ error: "Project not found." });
    if (part === undefined) return res.status(200).json({ meta: pub(m) });
    const n = +part; if (!(n >= 0 && n < m.parts)) return res.status(400).json({ error: "Bad part." });
    return res.status(200).json({ rev: m.rev, part: n, of: m.parts, data: (await kv("GET", `pdata:${id}:${m.rev}:${n}`)) || "" });
  }
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });
  if (!sameSite(req)) return res.status(403).json({ error: "Missing header." });
  const b = body(req), a = String(b.action || "");

  if (a === "create") {
    const ids = (await kv("SMEMBERS", "uproj:" + email)) || [], admin = ADMINS().includes(email), test = !!b.test && admin;
    /* test projects (admin QA tools) don't count toward the project limit */
    let real = ids.length; if (admin) { real = 0; for (const pid of ids) { const pm = await kvJSON("proj:" + pid); if (pm && !pm.test) real++ } }
    /* a paid facility gets one project, tied to its license; admins and complimentary accounts aren't tied */
    let fac = null;
    if (!test && !admin && !isPaid(email, user)) {
      const n = normLic(b.license); fac = n && await kvJSON("fac:" + n);
      if (!fac || fac.owner !== email || !isActive(fac)) return res.status(402).json({ error: "Each plan is for one licensed facility. Add the facility's plan from your account first.", kind: "plan" });
      const had = fac.projId && await kvJSON("proj:" + fac.projId);
      if (had && had.owner === email) return res.status(200).json({ meta: pub(had), existing: true });
    }
    else if (!test && real >= limit) return res.status(402).json({ error: limit === 1 ? "Free accounts include one project. Paid plans for more locations are coming." : `Your plan includes ${limit} projects.`, limit });
    const now = new Date().toISOString(), m = { id: rand(12), owner: email, name: clean(b.name) || "My facility", created: now, updated: null, rev: 0, parts: 0, info: {}, named: !!b.named, ...(test ? { test: true, scenario: String(b.scenario || "").replace(/[^\w-]/g, "").slice(0, 20) } : {}) };
    if (fac) { m.license = fac.license; m.name = clean(b.name) || fac.name; fac.projId = m.id; await kv("SET", "fac:" + fac.license, JSON.stringify(fac)) }
    await kv("SET", "proj:" + m.id, JSON.stringify(m)); await kv("SADD", "uproj:" + email, m.id);
    if (user && !test) { user.projects = real + 1; await kv("SET", "user:" + email, JSON.stringify(user)) }
    return res.status(200).json({ meta: pub(m) });
  }
  const m = await own(b.id); if (!m) return res.status(404).json({ error: "Project not found." });

  if (a === "put") {
    const up = String(b.up || ""), part = +b.part, of = +b.of, data = String(b.data || "");
    if (!/^[a-z0-9]{8,32}$/.test(up) || !(part >= 0 && part < of && of <= MAXPARTS) || data.length > MAXPART) return res.status(400).json({ error: "Bad upload." });
    await kv("SET", `pup:${m.id}:${up}:${part}`, data, "EX", 900);
    return res.status(200).json({ ok: true });
  }
  if (a === "commit" && m.license) { const f = await kvJSON("fac:" + m.license); if (!f || f.owner !== email || !isActive(f)) return res.status(402).json({ error: `The plan for ${m.name} has ended. Renew it from your account to keep saving.`, kind: "plan" }) }
  if (a === "commit") {
    const up = String(b.up || ""), of = +b.of;
    if (!/^[a-z0-9]{8,32}$/.test(up) || !(of >= 1 && of <= MAXPARTS)) return res.status(400).json({ error: "Bad upload." });
    if (!b.force && +b.base !== m.rev) return res.status(409).json({ error: "This project was saved from another device.", meta: pub(m) });
    const rev = m.rev + 1; let size = 0;
    for (let i = 0; i < of; i++) { const v = await kv("GET", `pup:${m.id}:${up}:${i}`); if (v == null) return res.status(400).json({ error: "Upload incomplete. Try again." }); size += v.length; await kv("SET", `pdata:${m.id}:${rev}:${i}`, v); await kv("DEL", `pup:${m.id}:${up}:${i}`) }
    const old = m.rev, oldParts = m.parts;
    m.rev = rev; m.parts = of; m.size = size; m.updated = new Date().toISOString();
    if (b.info && typeof b.info === "object") m.info = { name: clean(b.info.name), addr: clean(b.info.addr), county: clean(b.info.county), pct: Math.max(0, Math.min(100, +b.info.pct || 0)), dates: (Array.isArray(b.info.dates) ? b.info.dates : []).slice(0, 8).filter(x => x && /^\d{4}-\d{2}-\d{2}$/.test(String(x.due))).map(x => ({ label: clean(x.label), due: String(x.due), ok: !!x.ok })) };
    if (!m.named && m.info.name) m.name = m.info.name;
    await kv("SET", "proj:" + m.id, JSON.stringify(m));
    for (let i = 0; i < oldParts; i++) await kv("DEL", `pdata:${m.id}:${old}:${i}`);
    if (user) { user.last = m.updated; await kv("SET", "user:" + email, JSON.stringify(user)) }
    return res.status(200).json({ meta: pub(m) });
  }
  if (a === "rename") { const nm = clean(b.name); if (!nm) return res.status(400).json({ error: "Enter a name." }); m.name = nm; m.named = true; await kv("SET", "proj:" + m.id, JSON.stringify(m)); return res.status(200).json({ meta: pub(m) }); }
  if (a === "delete") {
    for (let i = 0; i < m.parts; i++) await kv("DEL", `pdata:${m.id}:${m.rev}:${i}`);
    await kv("DEL", "proj:" + m.id); await kv("SREM", "uproj:" + email, m.id);
    try { const rk = "r2:u:" + email, rr = await kvJSON(rk); if (rr && rr.facilities && rr.facilities["p" + m.id]) { delete rr.facilities["p" + m.id]; rr.removed = rr.removed || {}; rr.removed["p" + m.id] = new Date().toISOString(); await kv("SET", rk, JSON.stringify(rr)) } } catch (e) { }
    if (user && !m.test) { user.projects = Math.max(0, (user.projects || 1) - 1); await kv("SET", "user:" + email, JSON.stringify(user)) }
    return res.status(200).json({ ok: true });
  }
  return res.status(400).json({ error: "Unknown action." });
}
