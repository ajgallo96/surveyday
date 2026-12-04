// Email sign-in for Surveyday accounts. No passwords: we email a one-time link and a 6-digit code.
// GET  /api/auth                                   -> {user} for the signed-in person, or {user:null}
// POST /api/auth {action:"start", email, optIn}    -> emails the link and code
// POST /api/auth {action:"verify", token}           -> signs in from the emailed link
// POST /api/auth {action:"verify", email, code}     -> signs in with the 6-digit code
// POST /api/auth {action:"prefs", optIn}            -> updates the news opt-in
// POST /api/auth {action:"logout"}
// POST requests need the header x-surveyday: 1.
import crypto from "node:crypto";
import { kv, kvJSON, sendMail, esc, sha, rand, normEmail, okEmail, body, startSession, endSession, sessionEmail, sameSite, limited, publicUser, storeReady, mailReady, mailWrap, SITE } from "./_lib/core.js";

const TTL = 15 * 60;

async function signIn(res, email, optIn) {
  const now = new Date().toISOString();
  let u = await kvJSON("user:" + email);
  if (!u) u = { email, created: now, optIn: !!optIn, optInAt: optIn ? now : null, projects: 0 };
  else if (optIn && !u.optIn) { u.optIn = true; u.optInAt = now }
  u.last = now; u.logins = (u.logins || 0) + 1;
  await kv("SET", "user:" + email, JSON.stringify(u));
  await kv("SADD", "users", email);
  await startSession(res, email);
  return res.status(200).json({ user: publicUser(email, u) });
}

export default async function handler(req, res) {
  res.setHeader("cache-control", "no-store");
  if (!storeReady()) return res.status(503).json({ error: "Accounts aren't switched on yet." });

  if (req.method === "GET") {
    const email = await sessionEmail(req);
    if (!email) return res.status(200).json({ user: null });
    const u = await kvJSON("user:" + email);
    return res.status(200).json({ user: publicUser(email, u) });
  }
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });
  if (!sameSite(req)) return res.status(403).json({ error: "Missing header." });
  const b = body(req), action = String(b.action || "");

  if (action === "start") {
    if (!mailReady()) return res.status(503).json({ error: "Email isn't switched on yet." });
    const email = normEmail(b.email);
    if (!okEmail(email)) return res.status(400).json({ error: "Enter a valid email address." });
    if (limited(req, "auth-start", 8, 3600e3)) return res.status(429).json({ error: "Too many tries. Wait a few minutes and try again." });
    const n = await kv("INCR", "rl:login:" + email); if (n === 1) await kv("EXPIRE", "rl:login:" + email, 3600);
    if (n > 6) return res.status(429).json({ error: "We've sent several emails to this address. Check your inbox and spam folder, or try again in an hour." });
    const token = rand(24), code = String(crypto.randomInt(0, 1e6)).padStart(6, "0");
    await kv("SET", "login:t:" + sha(token), JSON.stringify({ email, optIn: !!b.optIn }), "EX", TTL);
    await kv("SET", "login:c:" + email, JSON.stringify({ h: sha(email + ":" + code), t: sha(token), tries: 0, optIn: !!b.optIn }), "EX", TTL);
    const nx = /^\/[\w\-\/?=&%.]*$/.test(String(b.next || "")) && !String(b.next).startsWith("//") ? String(b.next) : "";
    const link = `${SITE}/account/?signin=${token}` + (nx ? "&next=" + encodeURIComponent(nx) : "");
    try {
      await sendMail(email, `Your Surveyday sign-in code: ${code}`,
        `Sign in to Surveyday: ${link}\n\nOr enter this code: ${code}\n\nThe link and code work for 15 minutes. If you didn't ask to sign in, ignore this email.`,
        mailWrap(`<p style="font-size:17px;margin:0 0 16px"><b>Sign in to Surveyday</b></p><p><a href="${link}" style="display:inline-block;background:#0a7c59;color:#fff;padding:11px 20px;border-radius:10px;text-decoration:none;font-weight:600">Sign in</a></p><p>Or enter this code on the sign-in screen:</p><p style="font-size:28px;letter-spacing:6px;font-weight:700;margin:4px 0 16px">${esc(code)}</p><p style="color:#6e6e73">The link and code work for 15 minutes. If you didn't ask to sign in, you can ignore this email.</p>`));
    } catch (e) { console.error("auth mail", e.message); return res.status(502).json({ error: "We couldn't send the email. Check the address and try again." }); }
    return res.status(200).json({ ok: true });
  }

  if (action === "verify") {
    if (limited(req, "auth-verify", 30, 3600e3)) return res.status(429).json({ error: "Too many tries. Wait a few minutes." });
    if (b.token) {
      const k = "login:t:" + sha(String(b.token)), t = await kvJSON(k);
      if (!t) return res.status(400).json({ error: "That sign-in link has expired or was already used. Ask for a new one." });
      await kv("DEL", k); await kv("DEL", "login:c:" + t.email);
      return signIn(res, t.email, t.optIn);
    }
    const email = normEmail(b.email), code = String(b.code || "").replace(/\D/g, ""), k = "login:c:" + email, c = await kvJSON(k);
    if (!c) return res.status(400).json({ error: "That code has expired. Ask for a new one." });
    if (c.tries >= 5) { await kv("DEL", k); return res.status(400).json({ error: "Too many wrong codes. Ask for a new one." }); }
    if (sha(email + ":" + code) !== c.h) { c.tries++; await kv("SET", k, JSON.stringify(c), "KEEPTTL"); return res.status(400).json({ error: "That code doesn't match. Check the latest email." }); }
    await kv("DEL", k); if (c.t) await kv("DEL", "login:t:" + c.t);
    return signIn(res, email, c.optIn);
  }

  const email = await sessionEmail(req);
  if (action === "logout") { await endSession(req, res); return res.status(200).json({ ok: true }); }
  if (!email) return res.status(401).json({ error: "Sign in first." });
  if (action === "prefs") {
    const u = (await kvJSON("user:" + email)) || { email, created: new Date().toISOString() };
    /* the terms are accepted once per account; the news opt-in is only changed when it's sent */
    if (typeof b.optIn === "boolean") { u.optIn = b.optIn; u.optInAt = u.optIn ? new Date().toISOString() : null; }
    if (typeof b.ack === "string" && /^\d{4}-\d{2}-\d{2}$/.test(b.ack)) u.ack = { v: b.ack, at: new Date().toISOString() };
    await kv("SET", "user:" + email, JSON.stringify(u));
    return res.status(200).json({ user: publicUser(email, u) });
  }
  return res.status(400).json({ error: "Unknown action." });
}
