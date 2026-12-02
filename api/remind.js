// CEMP Builder: plan review reminders.
// POST /api/remind  {email, facility, county, items:[{k,label,due:"YYYY-MM-DD"}]}  -> sign up (or update)
// GET  /api/remind?u=<token>                                                       -> unsubscribe
// Storage: Upstash Redis / Vercel KV over REST (KV_REST_API_URL + KV_REST_API_TOKEN, or
// UPSTASH_REDIS_REST_URL + UPSTASH_REDIS_REST_TOKEN). Email: Resend (RESEND_API_KEY, REMIND_FROM).
// Paid plans: set REMIND_REQUIRE_PAID=1 and list paying emails in PAID_EMAILS (comma separated)
// until billing is connected; isPaid() is the one place to swap in the billing check.
import crypto from "node:crypto";

const env = k => String(process.env[k] || "").trim().replace(/^["'](.*)["']$/, "$1").replace(new RegExp("^" + k + "\\s*=\\s*"), "").trim();
export const KV_URL = env("KV_REST_API_URL") || env("UPSTASH_REDIS_REST_URL");
export const KV_TOKEN = env("KV_REST_API_TOKEN") || env("UPSTASH_REDIS_REST_TOKEN");
export const FROM = env("REMIND_FROM") || "Surveyday <reminders@mysurveyday.com>";
export const SITE = env("SITE_URL") || "https://www.mysurveyday.com";

export async function kv(...cmd) {
  const r = await fetch(KV_URL, { method: "POST", headers: { authorization: `Bearer ${KV_TOKEN}`, "content-type": "application/json" }, body: JSON.stringify(cmd) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok || j.error) throw new Error("storage: " + (j.error || r.status));
  return j.result;
}
export async function sendMail(to, subject, text, html) {
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST", headers: { authorization: `Bearer ${env("RESEND_API_KEY")}`, "content-type": "application/json" },
    body: JSON.stringify({ from: FROM, to: [to], subject, text, html })
  });
  if (!r.ok) throw new Error("email: HTTP " + r.status + " " + (await r.text()).slice(0, 200));
}
export const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
export const fmtDate = iso => new Date(iso + "T12:00:00Z").toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" });
export const mailWrap = (body, unsub) => `<div style="font:15px/1.55 -apple-system,Segoe UI,Arial,sans-serif;color:#1d1d1f;max-width:560px">${body}<p style="color:#6e6e73;font-size:12.5px;margin-top:28px">Surveyday is a drafting tool, not legal advice. Your county emergency management office sets the final requirements.<br><a href="${unsub}" style="color:#6e6e73">Stop these reminders</a></p></div>`;

const isPaid = async email => { if ((env("ADMIN_EMAILS") || "andrewjgallo96@gmail.com,babygotstr12@gmail.com").toLowerCase().split(/[,\s]+/).includes(email.toLowerCase())) return true; if (env("PAID_EMAILS").toLowerCase().split(/[,\s]+/).includes(email.toLowerCase())) return true; try { const u = JSON.parse((await kv("GET", "user:" + email.toLowerCase())) || "null"); return !!(u && u.paid) } catch (e) { return false } };
const HITS = new Map();
const okDate = s => /^\d{4}-\d{2}-\d{2}$/.test(s) && !isNaN(Date.parse(s + "T12:00:00Z"));

export default async function handler(req, res) {
  res.setHeader("cache-control", "no-store");
  const configured = !!(KV_URL && KV_TOKEN && env("RESEND_API_KEY"));

  if (req.method === "GET") {
    const tok = String(req.query.u || "");
    res.setHeader("content-type", "text/html; charset=utf-8");
    const page = m => `<!doctype html><meta name=viewport content="width=device-width"><title>Surveyday reminders</title><div style="font:16px/1.5 -apple-system,Segoe UI,Arial,sans-serif;max-width:520px;margin:80px auto;padding:0 20px"><h1 style="font-size:24px">${m}</h1><p><a href="${SITE}/cemp/">Back to the CEMP Builder</a></p></div>`;
    if (!configured || !/^[a-f0-9]{32}$/.test(tok)) return res.status(400).send(page("That link isn't valid."));
    const rec = await kv("GET", "rem:" + tok);
    if (rec) { const o = JSON.parse(rec); await kv("DEL", "rem:" + tok); await kv("SREM", "rem:ids", tok); await kv("DEL", "rem:e:" + o.key); }
    return res.status(200).send(page("Reminders stopped. You won't get any more emails about this plan."));
  }
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });
  if (!configured) return res.status(503).json({ configured: false, error: "Email reminders aren't switched on yet." });

  const ip = String(req.headers["x-forwarded-for"] || "").split(",")[0] || "x", now = Date.now(), h = (HITS.get(ip) || []).filter(t => now - t < 3600e3);
  if (h.length >= 12) return res.status(429).json({ error: "Too many requests. Try again later." });
  HITS.set(ip, [...h, now]);

  const b = typeof req.body === "string" ? JSON.parse(req.body || "{}") : (req.body || {});
  const email = String(b.email || "").trim().slice(0, 200), facility = String(b.facility || "Your facility").trim().slice(0, 160), county = String(b.county || "").trim().slice(0, 60);
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return res.status(400).json({ error: "Enter a valid email address." });
  const items = (Array.isArray(b.items) ? b.items : []).slice(0, 6).filter(x => x && okDate(String(x.due))).map(x => ({ k: String(x.k || "plan").slice(0, 20), label: String(x.label || "Plan review").slice(0, 120), due: String(x.due), sent: {} }));
  if (!items.length) return res.status(400).json({ error: "Add the date your plan was last approved." });
  if (env("REMIND_REQUIRE_PAID") === "1" && !(await isPaid(email))) return res.status(402).json({ error: "Email reminders are part of the paid plan." });

  const key = crypto.createHash("sha256").update(email.toLowerCase() + "|" + facility.toLowerCase()).digest("hex").slice(0, 40);
  let id = await kv("GET", "rem:e:" + key);
  const fresh = !id;
  if (!id) id = crypto.randomBytes(16).toString("hex");
  const old = fresh ? null : JSON.parse((await kv("GET", "rem:" + id)) || "null");
  for (const it of items) { const o = old && old.items.find(x => x.k === it.k && x.due === it.due); if (o) it.sent = o.sent || {}; }
  const rec = { id, key, email, facility, county, items, created: old ? old.created : new Date().toISOString(), updated: new Date().toISOString() };
  await kv("SET", "rem:" + id, JSON.stringify(rec));
  await kv("SET", "rem:e:" + key, id);
  await kv("SADD", "rem:ids", id);

  const unsub = `${SITE}/api/remind?u=${id}`;
  const list = items.map(x => `<li><b>${esc(x.label)}</b>: due ${fmtDate(x.due)}</li>`).join("");
  try {
    await sendMail(email, `Reminders set for ${facility}`,
      `We'll email you a month and two weeks before each date:\n${items.map(x => `- ${x.label}: due ${fmtDate(x.due)}`).join("\n")}\n\nStop these reminders: ${unsub}`,
      mailWrap(`<p>Reminders are set for <b>${esc(facility)}</b>. We'll email you a month and two weeks before each date:</p><ul>${list}</ul><p>When it's time, open the <a href="${SITE}/cemp/">CEMP Builder</a> to update the plan.</p>`, unsub));
  } catch (e) { console.error("remind confirm", e.message); const m = String(e.message || "").match(/"message"\s*:\s*"([^"]+)"/); return res.status(502).json({ error: "Saved, but the confirmation email didn't send.", detail: m ? m[1] : String(e.message || "").slice(0, 160) }); }
  return res.status(200).json({ ok: true, id, items: items.map(x => ({ k: x.k, due: x.due })) });
}
