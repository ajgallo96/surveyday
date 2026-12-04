// Expiration reminders for signed-in account holders (opt-in only; off by default).
// POST /api/remind {action:"get"}                                   -> settings
// POST {action:"optin", types[], facility:{key,name,county,items}}  -> turns reminders on (consent recorded)
// POST {action:"sync", facility}                                    -> updates one facility's confirmed dates
// POST {action:"types", types[]} | {action:"email", email} | {action:"snooze", fac, item, until} | {action:"unsnooze", fac, item}
// POST {action:"stop"}                                              -> stops everything at once
// POST {action:"forget", fac}                                       -> removes a facility's dates
// POST {action:"test"}                                              -> one of each email, only to REMIND_TEST_TO
// GET  ?stop=TOKEN (link) | POST ?stop=TOKEN (List-Unsubscribe-Post) -> stops, no sign-in needed
// GET  ?confirm=TOKEN                                               -> confirms a changed reminder address
// GET  ?preview=1                                                   -> every template with sample data
// POST ?hook=resend                                                 -> Resend webhook: bounces and complaints stop sending
// GET  ?u=TOKEN                                                     -> legacy stop link from the first reminder version
// Stored per opted-in user: email, types, consent (time, text, version), facility names, items (label, type, due).
// No resident data and no document contents are ever sent here.
import crypto from "node:crypto";
import { env, kv, kvJSON, rand, sha, body, sessionEmail, sameSite, normEmail, okEmail, esc, SITE, storeReady, mailReady } from "./_lib/core.js";
import { TYPES, TYPE_KEYS, CONSENT_VER, CONSENT_TEXT, allowed, BETA, okDate, fmt, reminderMail, summaryMail, confirmMail, onMail, testMail, deliver, pause, okTZ, TEST_TO, TEST_MODE, REPLY_TO, POSTAL } from "./_lib/reminders.js";

export const config = { api: { bodyParser: false } };
/* the raw body (the webhook signature covers the exact bytes); falls back to a parsed body where one is given */
const readRaw = async req => { if (typeof req[Symbol.asyncIterator] === "function" && req.readableEnded !== true) { let s = ""; for await (const c of req) s += c; if (s) return s } const b = req.body; return typeof b === "string" ? b : b && typeof b === "object" ? JSON.stringify(b) : "" };
const page = (title, msg) => `<!doctype html><meta name=viewport content="width=device-width,initial-scale=1"><title>Surveyday reminders</title><div style="font:16px/1.55 -apple-system,Segoe UI,Arial,sans-serif;max-width:520px;margin:72px auto;padding:0 20px;color:#1d1d1f"><p style="font-weight:700;color:#0a7c59">Surveyday</p><h1 style="font-size:24px;margin:8px 0 12px">${title}</h1><p>${msg}</p><p><a href="${SITE}/cemp/#reminders">Reminder settings</a> · <a href="${SITE}/cemp/">CEMP Builder</a></p></div>`;
const clean = (s, n) => String(s ?? "").replace(/[\u0000-\u001f<>]/g, " ").replace(/\s+/g, " ").trim().slice(0, n);
const HITS = new Map();
const limited = (k, max, ms) => { const now = Date.now(), h = (HITS.get(k) || []).filter(t => now - t < ms); if (h.length >= max) return true; HITS.set(k, [...h, now]); return false };
const ukey = e => "r2:u:" + normEmail(e);
const stopUrl = tok => `${SITE}/api/remind/?stop=${tok}`;
export { stopUrl as remStopUrl };

/* a facility key "p<project id>" belongs to a saved project; test projects carry test:true */
export async function isTestFacility(f) { const k = String((f && f.key) || f || ""), m = k.match(/^p([a-f0-9]{24})$/); if (!m) return false; const p = await kvJSON("proj:" + m[1]); return !!(p && p.test) }
const NONAME = /^\s*(your|the|my)\s+facility\s*$/i;
/* drop legacy enrollments that have no facility name; returns true if anything was removed */
export function pruneNameless(r) {
  if (!r || !r.facilities) return false; let n = 0;
  for (const [k, f] of Object.entries(r.facilities)) if (!f || !clean(f.name, 120) || NONAME.test(f.name)) { delete r.facilities[k]; n++ }
  return n > 0;
}
function cleanFacility(f) {
  if (!f || typeof f !== "object") return null;
  const key = clean(f.key, 40).replace(/[^\w-]/g, ""); if (!key) return null;
  const items = (Array.isArray(f.items) ? f.items : []).slice(0, 60).map(x => ({ id: clean(x && x.id, 40).replace(/[^\w:.-]/g, ""), type: String(x && x.type), label: clean(x && x.label, 120), due: String(x && x.due), doc: !!(x && x.doc) }))
    /* any confirmed date can be reminded; an attached copy of the document is optional */
    .filter(x => x.id && TYPES[x.type] && x.type !== "summary" && x.label && okDate(x.due));
  /* no enrollment without a real facility name (old builds saved "Your facility" when the name was blank) */
  const name = clean(f.name, 120); if (!name || NONAME.test(name)) return null;
  return { key, name, county: clean(f.county, 40), items, updated: new Date().toISOString() };
}
const pub = r => r ? { removed: Object.keys(r.removed || {}), on: !!r.on, email: r.email, pending: r.pending ? r.pending.email : "", types: r.types || [], consent: r.consent || null, facilities: Object.values(r.facilities || {}).map(f => ({ key: f.key, name: f.name, items: f.items })), snooze: r.snooze || {}, bounced: r.bounced || null, stoppedAt: r.stoppedAt || null } : { on: false, types: [], facilities: [], snooze: {} };
async function stopByToken(tok) {
  if (!/^[a-f0-9]{40}$/.test(tok)) return null;
  const email = await kv("GET", "r2:tok:" + tok); if (!email) return null;
  const r = await kvJSON(ukey(email)); if (!r) return null;
  r.on = false; r.stoppedAt = new Date().toISOString(); await kv("SET", ukey(email), JSON.stringify(r)); return r;
}
/* Resend signs webhooks with Svix: HMAC-SHA256 of "id.timestamp.body" with the base64 secret after "whsec_" */
/* The webhook is registered with Resend from this server using the existing API key, so its
   signing secret never has to be copied by hand: it's kept in storage (or RESEND_WEBHOOK_SECRET). */
const HOOK_URL = () => `${SITE}/api/remind/?hook=resend`;
async function hookSecret() { return env("RESEND_WEBHOOK_SECRET") || (await kv("GET", "r2:whsec")) || "" }
async function hookSetup() {
  const H = { authorization: `Bearer ${env("RESEND_API_KEY")}`, "content-type": "application/json" };
  const list = await fetch("https://api.resend.com/webhooks", { headers: H }); const lj = await list.json().catch(() => ({}));
  if (!list.ok) return { ok: false, step: "list", status: list.status, error: (lj && (lj.message || lj.name)) || "" };
  let w = (lj.data || []).find(x => x.endpoint === HOOK_URL());
  if (w && !w.signing_secret) { const g = await fetch("https://api.resend.com/webhooks/" + w.id, { headers: H }); const gj = await g.json().catch(() => ({})); if (g.ok) w = { ...w, ...gj } }
  if (!w) { const c = await fetch("https://api.resend.com/webhooks", { method: "POST", headers: H, body: JSON.stringify({ endpoint: HOOK_URL(), events: ["email.bounced", "email.complained"] }) }); const cj = await c.json().catch(() => ({})); if (!c.ok) return { ok: false, step: "create", status: c.status, error: (cj && (cj.message || cj.name)) || "" }; w = cj }
  if (!w.signing_secret) return { ok: false, step: "secret" };
  await kv("SET", "r2:whsec", w.signing_secret); return { ok: true, id: w.id, endpoint: HOOK_URL(), events: w.events || ["email.bounced", "email.complained"] };
}
function svixOK(req, raw, secret) {
  if (!secret) return false;
  const id = req.headers["svix-id"], ts = req.headers["svix-timestamp"], sig = String(req.headers["svix-signature"] || "");
  if (!id || !ts || Math.abs(Date.now() / 1000 - Number(ts)) > 600) return false;
  const key = Buffer.from(secret.replace(/^whsec_/, ""), "base64"), mac = crypto.createHmac("sha256", key).update(`${id}.${ts}.${raw}`).digest("base64");
  return sig.split(" ").some(p => { const v = p.split(",")[1] || ""; return v.length === mac.length && crypto.timingSafeEqual(Buffer.from(v), Buffer.from(mac)) });
}

/* a facility enrolled from a saved project ("p" + project id) goes away when that project is deleted */
export async function pruneOrphans(r, email) {
  let n = 0;
  for (const k of Object.keys(r.facilities || {})) {
    if (!/^p[a-f0-9]{24}$/.test(k)) continue;
    const m = await kvJSON("proj:" + k.slice(1));
    if (!m || normEmail(m.owner) !== normEmail(email)) { delete r.facilities[k]; r.removed = r.removed || {}; r.removed[k] = new Date().toISOString(); n++ }
  }
  return n > 0;
}
export default async function handler(req, res) {
  try { return await main(req, res) } catch (e) { console.error("remind", e && e.stack || e); if (!res.headersSent) return res.status(500).json({ ok: false, error: "Something went wrong. Try again in a minute." }) }
}
async function main(req, res) {
  res.setHeader("cache-control", "no-store");
  const q = req.query || {};
  const ready = storeReady() && mailReady();

  /* ---------- links from emails (no sign-in) ---------- */
  if (q.stop === "test") { if (req.method === "POST") return res.status(200).json({ ok: true }); res.setHeader("content-type", "text/html; charset=utf-8"); return res.status(200).send(page("This was a test email", "Test emails aren't tied to any reminders, so there's nothing to stop. On a real reminder this link stops them at once.")) }
  if (q.stop !== undefined) {
    if (req.method === "POST") { if (ready) await stopByToken(String(q.stop)); return res.status(200).json({ ok: true }) }
    res.setHeader("content-type", "text/html; charset=utf-8");
    const r = ready ? await stopByToken(String(q.stop)) : null;
    return res.status(r ? 200 : 400).send(r ? page("Reminders stopped", `We won't email ${esc(r.email)} any more deadline reminders. You can turn them back on any time in Surveyday.`) : page("That link isn't valid", "It may be old. You can manage reminders in Surveyday."));
  }
  if (q.confirm !== undefined && req.method === "GET") {
    res.setHeader("content-type", "text/html; charset=utf-8");
    const tok = String(q.confirm); if (!ready || !/^[a-f0-9]{40}$/.test(tok)) return res.status(400).send(page("That link isn't valid", "Ask for a new confirmation from reminder settings."));
    const owner = await kv("GET", "r2:conf:" + tok); const r = owner && await kvJSON(ukey(owner));
    if (!r || !r.pending || r.pending.tok !== tok) return res.status(400).send(page("That link has expired", "Ask for a new confirmation from reminder settings."));
    r.email = r.pending.email; r.pending = null; r.bounced = null; await kv("SET", ukey(owner), JSON.stringify(r)); await kv("DEL", "r2:conf:" + tok);
    return res.status(200).send(page("Address confirmed", `Reminders will go to ${esc(r.email)}.`));
  }
  if (q.u !== undefined && req.method === "GET") { /* first version's stop link */
    res.setHeader("content-type", "text/html; charset=utf-8");
    const tok = String(q.u); if (ready && /^[a-f0-9]{32}$/.test(tok)) { const rec = await kv("GET", "rem:" + tok); if (rec) { const o = JSON.parse(rec); await kv("DEL", "rem:" + tok); await kv("SREM", "rem:ids", tok); await kv("DEL", "rem:e:" + o.key) } }
    return res.status(200).send(page("Reminders stopped", "You won't get any more emails about this plan."));
  }
  if (q.preview !== undefined && req.method === "GET") {
    res.setHeader("content-type", "text/html; charset=utf-8");
    const S = sample(), su = `${SITE}/api/remind/?stop=${"0".repeat(40)}`, at = new Date().toISOString();
    const parts = [...S.items.map(it => reminderMail(it, S.fac, S.county, su, at)), summaryMail(S.items.map(x => ({ ...x, fac: S.fac })), su, at), onMail(["agreements", "fire", "cemp"], [S.fac], su, at), confirmMail("#", "you@example.com")];
    return res.status(200).send(`<!doctype html><meta name=viewport content="width=device-width"><title>Reminder email previews</title><div style="font:14px -apple-system,Arial;max-width:680px;margin:30px auto;padding:0 16px"><h1>Reminder email previews (sample data)</h1><p>From ${esc(env("REMIND_FROM") || "Surveyday <reminders@mysurveyday.com>")} · Reply-To ${esc(REPLY_TO())} · Postal address: ${esc(POSTAL() || "NOT SET (SD_POSTAL_ADDRESS)")} · Test mode: ${TEST_MODE() ? "on, all mail to " + esc(TEST_TO()) : "off"}</p>${parts.map(m => `<h3 style="margin-top:34px">${esc(m.subject)}</h3><iframe style="width:100%;height:560px;border:1px solid #ddd;border-radius:10px" srcdoc="${esc(m.html)}"></iframe>`).join("")}</div>`);
  }

  /* ---------- Resend webhook ---------- */
  if (q.hook === "resend") {
    if (req.method !== "POST") return res.status(405).end();
    const raw = await readRaw(req); if (!svixOK(req, raw, await hookSecret())) return res.status(401).json({ error: "bad signature" });
    let ev = {}; try { ev = JSON.parse(raw) } catch (e) {}
    const t = String(ev.type || ""), to = [].concat((ev.data && ev.data.to) || []).map(normEmail);
    const hard = t === "email.bounced" && !/soft|transient|temporary/i.test(JSON.stringify((ev.data && ev.data.bounce) || ""));
    if (hard || t === "email.complained") for (const e of to) {
      const owner = (await kv("GET", "r2:addr:" + e)) || e, r = await kvJSON(ukey(owner));
      if (r) { r.on = false; r.bounced = { at: new Date().toISOString(), reason: t === "email.complained" ? "marked as spam" : "bounced", email: e }; await kv("SET", ukey(owner), JSON.stringify(r)) }
      await kv("LPUSH", "r2:log", JSON.stringify({ at: new Date().toISOString(), user: owner, to: e, tag: "webhook", subject: t, id: ev.data && ev.data.email_id || "", status: "stopped" }));
    }
    return res.status(200).json({ ok: true });
  }

  /* ---------- the signed-in person's own settings ---------- */
  /* /api/remind/status/ and /api/remind/list/ (GET): the signed-in person's reminder settings, read-only */
  const sub = String(q.sub || "").replace(/\/+$/, "");
  if (sub && !/^(status|list)$/.test(sub)) return res.status(404).json({ error: "Not found" });
  if (req.method !== "POST" && !(sub && req.method === "GET")) return res.status(405).json({ error: "POST only" });
  if (!ready) return res.status(503).json({ error: "Email reminders aren't switched on yet." });
  let b = {}; if (sub) b = { action: "get" }; else try { b = JSON.parse(await readRaw(req) || "{}") } catch (e) {}
  const a = String(b.action || "");
  const ip = String(req.headers["x-forwarded-for"] || "").split(",")[0] || "x";
  if (limited("r:" + ip, 120, 3600e3)) return res.status(429).json({ error: "Too many requests. Try again later." });

  if (a === "hooksetup") { /* idempotent: finds or creates this site's own bounce/complaint webhook */
    const n = await kv("INCR", "r2:hookn"); if (n === 1) await kv("EXPIRE", "r2:hookn", 3600); if (n > 5) return res.status(429).json({ error: "Try again later." });
    try { return res.status(200).json(await hookSetup()) } catch (e) { return res.status(502).json({ ok: false, error: String(e.message || e).slice(0, 160) }) }
  }
  if (a === "status") return res.status(200).json({ webhook: !!(await hookSecret()), postal: !!POSTAL(), testMode: TEST_MODE(), replyTo: REPLY_TO(), beta: BETA() });
  if (a === "test") { /* only ever to the owner's test address */
    const n = await kv("INCR", "r2:testn"); if (n === 1) await kv("EXPIRE", "r2:testn", 3600);
    if (n > 3) return res.status(429).json({ error: "Test emails were already sent this hour." });
    const S = sample(), to = TEST_TO(), at = new Date().toISOString(), tok = await tokenFor(to), su = stopUrl(tok), ids = [];
    for (const it of S.items) ids.push(await deliver(to, reminderMail(it, S.fac, S.county, su, at), { stopUrl: su, tag: "test-" + it.type, user: to }));
    ids.push(await deliver(to, summaryMail(S.items.map(x => ({ ...x, fac: S.fac })), su, at), { stopUrl: su, tag: "test-summary", user: to }));
    return res.status(200).json({ ok: true, to, sent: ids.length });
  }

  if (!sameSite(req)) return res.status(403).json({ error: "Missing header." });
  const email = await sessionEmail(req); if (!email) return res.status(401).json({ error: "Sign in first." });
  { const { entitled } = await import("./_lib/billing.js"); if (!(await entitled(email))) return res.status(402).json({ error: "Reminders are part of a paid facility plan.", kind: "plan" }) }
  const user = await kvJSON("user:" + email);
  let r = await kvJSON(ukey(email));
  const save = async () => { r.updated = new Date().toISOString(); await kv("SET", ukey(email), JSON.stringify(r)); await kv("SADD", "r2:users", email); await kv("SET", "r2:addr:" + normEmail(r.email), email) };
  if (r && (pruneNameless(r) | await pruneOrphans(r, email))) await save();
  const meta = { beta: BETA(), allowed: allowed(user), consentText: CONSENT_TEXT, consentVer: CONSENT_VER, types: Object.fromEntries(TYPE_KEYS.map(k => [k, TYPES[k].label])) };

  if (a === "get") return res.status(200).json({ ...meta, rem: pub(r) });
  /* test projects (made by the admin QA tools) are never enrolled and never email anyone: the call is answered as if
     it worked and the QA panel logs what would have been sent */
  if (["optin", "sync", "add", "mytest"].includes(a) && await isTestFacility(b.facility)) return res.status(200).json({ ...meta, rem: pub(r), test: true, skipped: "test project", wouldSend: a === "optin" || a === "mytest" ? (r && r.email) || email : "" });
  if (!allowed(user)) return res.status(402).json({ error: "Reminders are part of paid plans." });

  if (a === "optin") {
    const types = (Array.isArray(b.types) ? b.types : []).filter(t => TYPES[t]);
    if (!types.length) return res.status(400).json({ error: "Check at least one kind of reminder." });
    if (b.consentVer !== CONSENT_VER) return res.status(400).json({ error: "Reload the page and try again." });
    const f = cleanFacility(b.facility);
    if (b.facility && !f) return res.status(400).json({ error: "Add your facility's name on Facility details first." });
    r = r || { email, created: new Date().toISOString(), facilities: {}, snooze: {} };
    if (!r.tok) { r.tok = rand(20); await kv("SET", "r2:tok:" + r.tok, email) }
    r.on = true; r.types = types; r.stoppedAt = null; r.bounced = null; r.email = r.email || email;
    r.consent = { at: new Date().toISOString(), ver: CONSENT_VER, text: CONSENT_TEXT, types, ip: sha(ip).slice(0, 16) };
    if (f) { r.facilities[f.key] = f; if (r.removed) delete r.removed[f.key] } if (okTZ(b.tz)) r.tz = okTZ(b.tz);
    await save();
    try { await deliver(r.email, onMail(types, Object.values(r.facilities).map(x => x.name), stopUrl(r.tok), r.consent.at, r.tz), { stopUrl: stopUrl(r.tok), tag: "on", user: email }) } catch (e) { console.error("remind on", e.message) }
    return res.status(200).json({ ...meta, rem: pub(r) });
  }
  if (!r) return res.status(200).json({ ...meta, rem: pub(null) });
  if (a === "mytest") {
    if (!(await kv("SET", "r2:mytest:" + email, "1", "NX", "EX", 60))) return res.status(429).json({ error: "A test was just sent. Wait a minute before sending another." });
    try {
      if (!r.tok) { r.tok = rand(20); await kv("SET", "r2:tok:" + r.tok, email) }
      /* a test shows this facility's dates but never enrolls it */
      const f = cleanFacility(b.facility); if (f && r.facilities && r.facilities[f.key]) r.facilities[f.key] = f; if (okTZ(b.tz)) r.tz = okTZ(b.tz); await save();
      const fac = f || Object.values(r.facilities || {})[0]; if (!fac) return res.status(400).json({ error: "Confirm a date first." });
      const su = stopUrl(r.tok); await deliver(r.email, testMail(fac, su, r.consent && r.consent.at, r.tz), { stopUrl: su, tag: "mytest", user: email });
      return res.status(200).json({ ok: true, sent: 1, items: fac.items.length, facility: fac.name, to: TEST_MODE() ? TEST_TO() : r.email });
    } catch (e) { console.error("mytest", e.message); await kv("DEL", "r2:mytest:" + email); return res.status(502).json({ ok: false, error: "The test email couldn't be sent. Try again in a minute.", detail: String(e.message || e).slice(0, 120) }) }
  }
  /* sync only updates a facility the person enrolled; "add" is the person saying Yes for this facility */
  if (a === "sync" || a === "add") { const f = cleanFacility(b.facility); if (!f) return res.status(400).json({ error: "Add your facility's name on Facility details first." }); r.facilities = r.facilities || {};
    if (a === "sync" && !r.facilities[f.key]) return res.status(200).json({ ...meta, rem: pub(r), skipped: "not enrolled" });
    if (Object.keys(r.facilities).length >= 60 && !r.facilities[f.key]) return res.status(400).json({ error: "Too many facilities." }); r.facilities[f.key] = f; if (r.removed) delete r.removed[f.key]; if (okTZ(b.tz)) r.tz = okTZ(b.tz); await save(); return res.status(200).json({ ...meta, rem: pub(r) }) }
  if (a === "forget") { const k = clean(b.fac, 40); delete (r.facilities || {})[k]; r.removed = r.removed || {}; r.removed[k] = new Date().toISOString(); await save(); return res.status(200).json({ ...meta, rem: pub(r) }) }
  if (a === "types") { const types = (Array.isArray(b.types) ? b.types : []).filter(t => TYPES[t]); r.types = types; if (!types.length) { r.on = false; r.stoppedAt = new Date().toISOString() } r.consent = { ...(r.consent || {}), types, typesAt: new Date().toISOString() }; await save(); return res.status(200).json({ ...meta, rem: pub(r) }) }
  if (a === "stop") { r.on = false; r.stoppedAt = new Date().toISOString(); await save(); return res.status(200).json({ ...meta, rem: pub(r) }) }
  if (a === "snooze" || a === "unsnooze") { const k = clean(b.fac, 40) + "|" + clean(b.item, 40); r.snooze = r.snooze || {}; if (a === "snooze" && okDate(b.until)) r.snooze[k] = b.until; else delete r.snooze[k]; await save(); return res.status(200).json({ ...meta, rem: pub(r) }) }
  if (a === "email") {
    const ne = normEmail(b.email); if (!okEmail(ne)) return res.status(400).json({ error: "Enter a valid email address." });
    if (ne === normEmail(email)) { r.email = email; r.pending = null; await save(); return res.status(200).json({ ...meta, rem: pub(r) }) }
    if (limited("re:" + email, 5, 3600e3)) return res.status(429).json({ error: "Too many requests. Try again later." });
    const tok = rand(20); r.pending = { email: ne, tok, at: new Date().toISOString() }; await kv("SET", "r2:conf:" + tok, email, "EX", 7 * 86400); await save();
    try { await deliver(ne, confirmMail(`${SITE}/api/remind/?confirm=${tok}`, email), { tag: "confirm", user: email }) } catch (e) { return res.status(502).json({ error: "We couldn't send the confirmation email. Check the address." }) }
    return res.status(200).json({ ...meta, rem: pub(r) });
  }
  return res.status(400).json({ error: "Unknown action." });
}
async function tokenFor(email) { const owner = (await kv("GET", "r2:addr:" + normEmail(email))) || email, r = await kvJSON(ukey(owner)); return r && r.tok ? r.tok : "test" }
function sample() {
  const t = new Date(), iso = n => new Date(t.getTime() + n * 864e5).toISOString().slice(0, 10);
  return { fac: "Amazing Grace Assisted Living Home I", county: "Palm Beach", items: [
    { id: "vend:beeline", type: "agreements", label: "Beeline Distributors fuel agreement", due: iso(90), doc: true },
    { id: "fire", type: "fire", label: "Fire safety plan approval letter", due: iso(60) },
    { id: "eecp", type: "eecp", label: "EECP approval check", due: iso(30) },
    { id: "license", type: "license", label: "AHCA license", due: iso(60) },
    { id: "cemp", type: "cemp", label: "CEMP annual renewal", due: iso(75) },
    { id: "ex:0", type: "drills", label: "Fire drill", due: iso(0) }] };
}
