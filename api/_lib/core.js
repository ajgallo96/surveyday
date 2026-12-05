// Shared helpers for Surveyday's server functions: storage (Upstash Redis REST), email (Resend),
// sessions (HttpOnly cookie) and account rules. Files in api/_lib are not public endpoints.
import crypto from "node:crypto";

export const env = k => String(process.env[k] || "").trim().replace(/^["'](.*)["']$/, "$1").replace(new RegExp("^" + k + "\\s*=\\s*"), "").trim();
export const KV_URL = env("KV_REST_API_URL") || env("UPSTASH_REDIS_REST_URL");
export const KV_TOKEN = env("KV_REST_API_TOKEN") || env("UPSTASH_REDIS_REST_TOKEN");
export const FROM = env("REMIND_FROM") || "Surveyday <reminders@mysurveyday.com>";
/* the test copy (Vercel preview) links to itself and keeps its data apart from the live site's */
export const IS_PREVIEW = env("VERCEL_ENV") === "preview";
export const SITE = (IS_PREVIEW && env("VERCEL_BRANCH_URL") ? "https://" + env("VERCEL_BRANCH_URL") : "") || env("SITE_URL") || "https://www.mysurveyday.com";
const KEY_PREFIX = IS_PREVIEW ? "pv:" : "";
export const storeReady = () => !!(KV_URL && KV_TOKEN);
export const mailReady = () => !!env("RESEND_API_KEY");

export async function kv(...cmd) {
  /* every command here takes one key, right after the command name; on the test copy it gets the "pv:" prefix, so a
     test purchase, account or license there never touches live data */
  if (KEY_PREFIX && cmd.length > 1 && typeof cmd[1] === "string") cmd = [cmd[0], KEY_PREFIX + cmd[1], ...cmd.slice(2)];
  const r = await fetch(KV_URL, { method: "POST", headers: { authorization: `Bearer ${KV_TOKEN}`, "content-type": "application/json" }, body: JSON.stringify(cmd) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok || j.error) throw new Error("storage: " + (j.error || r.status));
  return j.result;
}
export const kvJSON = async k => { const v = await kv("GET", k); try { return v ? JSON.parse(v) : null } catch (e) { return null } };
export async function sendMail(to, subject, text, html, attachments, replyTo, from) {
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST", headers: { authorization: `Bearer ${env("RESEND_API_KEY")}`, "content-type": "application/json" },
    body: JSON.stringify({ from: from || FROM, to: [to], subject, text, html, ...(attachments ? { attachments } : {}), ...(replyTo ? { reply_to: replyTo } : {}) })
  });
  if (!r.ok) throw new Error("email: HTTP " + r.status + " " + (await r.text()).slice(0, 200));
}
export const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
export const sha = s => crypto.createHash("sha256").update(String(s)).digest("hex");
export const rand = n => crypto.randomBytes(n).toString("hex");
export const normEmail = e => String(e || "").trim().toLowerCase().slice(0, 200);
export const okEmail = e => /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(e);
export const body = req => { const b = req.body; if (!b) return {}; if (typeof b === "string") { try { return JSON.parse(b) } catch (e) { return {} } } return b };

/* accounts */
export const ADMINS = () => (env("ADMIN_EMAILS") || "andrewjgallo96@gmail.com,babygotstr12@gmail.com").toLowerCase().split(/[,\s]+/).filter(Boolean);
export const paidByEnv = email => env("PAID_EMAILS").toLowerCase().split(/[,\s]+/).includes(normEmail(email));
export const isPaid = (email, user) => !!((user && user.paid) || paidByEnv(email) || ADMINS().includes(normEmail(email)));
export const projectLimit = (email, user) => isPaid(email, user) ? 50 : 1;
/* plan flag: "free" or "paid"; features read it so limits can change later without code changes */
export const planOf = (email, u) => isPaid(email, u) ? "paid" : "free";
export const publicUser = (email, u) => ({ email, optIn: !!(u && u.optIn), paid: isPaid(email, u), plan: planOf(email, u), remindBeta: env("REMIND_BETA") !== "0", limit: projectLimit(email, u), admin: ADMINS().includes(email), created: u && u.created, ack: u && u.ack ? u.ack.v : "" });

/* sessions */
const COOKIE = "sd_s", DAYS = 60;
export function getCookie(req, name) { const c = String(req.headers.cookie || ""); for (const p of c.split(/;\s*/)) { const i = p.indexOf("="); if (i > 0 && p.slice(0, i) === name) return decodeURIComponent(p.slice(i + 1)) } return "" }
export async function startSession(res, email) {
  const sid = rand(32);
  await kv("SET", "sess:" + sha(sid), JSON.stringify({ email, at: Date.now() }), "EX", DAYS * 86400);
  res.setHeader("set-cookie", `${COOKIE}=${sid}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${DAYS * 86400}`);
}
export async function endSession(req, res) {
  const sid = getCookie(req, COOKIE); if (sid) await kv("DEL", "sess:" + sha(sid));
  res.setHeader("set-cookie", `${COOKIE}=; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=0`);
}
export async function sessionEmail(req) {
  const sid = getCookie(req, COOKIE); if (!/^[a-f0-9]{64}$/.test(sid)) return "";
  const s = await kvJSON("sess:" + sha(sid)); return s && s.email ? s.email : "";
}
/* state-changing requests must carry this header; browsers won't send it cross-site without permission */
export const sameSite = req => req.headers["x-surveyday"] === "1";
const HITS = new Map();
export function limited(req, key, max, windowMs) {
  const ip = String(req.headers["x-forwarded-for"] || "").split(",")[0] || "x", k = key + ":" + ip, now = Date.now(), h = (HITS.get(k) || []).filter(t => now - t < windowMs);
  if (h.length >= max) return true; HITS.set(k, [...h, now]); return false;
}
export const mailWrap = (inner, foot) => `<div style="font:15px/1.55 -apple-system,Segoe UI,Arial,sans-serif;color:#1d1d1f;max-width:560px">${inner}<p style="color:#6e6e73;font-size:12.5px;margin-top:28px">${foot || "Surveyday · Emergency planning tools for Florida assisted living"}</p></div>`;
