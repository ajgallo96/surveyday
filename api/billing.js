// Plans and paid facilities.
// GET  /api/billing?view=quote                    -> prices, founding spots left, what the next facility costs this account
// GET  /api/billing?view=me                       -> {user, entitled, facilities}
// POST {action:"verify", license, addr?}          -> the facility the state lists for that license (signed in)
// POST {action:"checkout", license}               -> {url}: Stripe Checkout (test keys) or the built-in test checkout
// POST {action:"testpay", token}                  -> completes a test checkout (test mode only; no card, no charge)
// POST {action:"cancel", license}                 -> stops renewal; the plan runs to the end of the paid year
// POST /api/billing?hook=stripe                   -> Stripe webhook (signature checked)
// Live payments stay off until the owner sets BILLING_LIVE=1 with a live Stripe key.
import crypto from "node:crypto";
import { kv, kvJSON, body, sessionEmail, sameSite, storeReady, env, rand, sendMail, mailReady, mailWrap, SITE, ADMINS, limited, okEmail, normEmail, esc } from "./_lib/core.js";
import { PLAN, quote, facilitiesOf, entitled, activate, verifyLicense, normLic, isActive, stripeKey, billingMode, dollars, reprice, checkoutOpen } from "./_lib/billing.js";
import { getList, norm, score } from "./ahca.js";

/* the webhook signature is over the exact bytes, so that request is read from the stream before anything parses it */
const readRaw = async req => { if (req[Symbol.asyncIterator]) { let s = ""; for await (const c of req) s += c; if (s) return s } return typeof req.body === "string" ? req.body : JSON.stringify(req.body || {}) };
const jsonBody = req => { const b = req.body; if (b && typeof b === "object") return b; try { return JSON.parse(b || "{}") } catch (e) { return {} } };

async function stripe(path, params) {
  const r = await fetch("https://api.stripe.com/v1/" + path, { method: params ? "POST" : "GET", headers: { authorization: "Bearer " + stripeKey(), "content-type": "application/x-www-form-urlencoded" }, body: params ? new URLSearchParams(params).toString() : undefined });
  const j = await r.json(); if (!r.ok) throw new Error((j.error && j.error.message) || "Stripe error"); return j;
}
const verifyStripeSig = (raw, header, secret) => {
  const parts = Object.fromEntries(String(header || "").split(",").map(x => x.split("="))), t = parts.t, v1 = parts.v1;
  if (!t || !v1 || Math.abs(Date.now() / 1000 - +t) > 600) return false;
  const want = crypto.createHmac("sha256", secret).update(`${t}.${raw}`).digest("hex");
  return want.length === v1.length && crypto.timingSafeEqual(Buffer.from(want), Buffer.from(v1));
};

async function welcome(f) {
  if (!mailReady()) return;
  try { await sendMail(f.owner, `Your Surveyday plan for ${f.name} is active`, `Your plan for ${f.name} (AHCA license ${f.license}) is active until ${f.renews}. It renews automatically each year at ${dollars(f.price)}; we'll email you before it renews, and you can cancel any time from your account.\n\nOpen the CEMP Builder: ${SITE}/cemp/`,
    mailWrap(`<p style="font-size:17px;margin:0 0 12px"><b>${f.name} is ready to build</b></p><p>Your plan for AHCA license ${f.license} is active until ${f.renews}. It renews automatically each year at ${dollars(f.price)}. We'll email you before it renews, and you can cancel any time from your account.</p><p><a href="${SITE}/cemp/" style="display:inline-block;background:#0a6b4f;color:#fff;padding:11px 20px;border-radius:10px;text-decoration:none">Open the CEMP Builder</a></p>`)) } catch (e) { }
}

/* snapshot and sign-up emails come from a general address, not the reminders one */
const SNAP_FROM = () => env("SNAPSHOT_FROM") || "Surveyday <hello@mysurveyday.com>";

export default async function handler(req, res) {
  res.setHeader("cache-control", "no-store");
  if (!storeReady()) return res.status(503).json({ error: "Accounts aren't switched on yet." });
  const q = req.query || {};

  /* Stripe tells us a payment went through, or a subscription ended */
  if (req.method === "POST" && q.hook === "stripe") {
    const raw = await readRaw(req), secret = env("STRIPE_WEBHOOK_SECRET");
    if (!secret || !verifyStripeSig(raw, req.headers["stripe-signature"], secret)) return res.status(400).json({ error: "bad signature" });
    const ev = JSON.parse(raw), o = ev.data && ev.data.object || {};
    if (ev.type === "checkout.session.completed" && o.metadata && o.metadata.license) {
      const lic = await kvJSON("pending:" + o.metadata.license);
      if (lic) { const f = await activate({ email: o.metadata.email, lic, plan: o.metadata.plan, base: +o.metadata.base, mode: billingMode(), stripeCustomer: o.customer, stripeSub: o.subscription }); await kv("DEL", "pending:" + o.metadata.license); await welcome(f) }
    }
    if (ev.type === "customer.subscription.deleted" && o.metadata && o.metadata.license) { const f = await kvJSON("fac:" + o.metadata.license); if (f) { f.status = "canceled"; await kv("SET", "fac:" + f.license, JSON.stringify(f)); await reprice(f.owner) } }
    return res.status(200).json({ received: true });
  }

  const email = await sessionEmail(req);
  if (req.method === "GET") {
    if (q.view === "quote") return res.status(200).json(await quote(email));
    if (q.view === "me") {
      if (!email) return res.status(200).json({ user: null, entitled: false, facilities: [] });
      const fs = await facilitiesOf(email);
      return res.status(200).json({ user: { email, admin: ADMINS().includes(email) }, entitled: await entitled(email), facilities: fs.map(f => ({ ...f, active: isActive(f), priceText: dollars(f.price) })), quote: await quote(email) });
    }
    return res.status(400).json({ error: "Unknown view." });
  }
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });
  if (!sameSite(req)) return res.status(403).json({ error: "Missing header." });
  const b = jsonBody(req);
  const a = String(b.action || "");
  const clean = (v, n) => String(v || "").replace(/[\u0000-\u001f]+/g, " ").trim().slice(0, n);

  /* website contact form: sent to the owner through our own email service */
  if (a === "contact") {
    const name = clean(b.name, 120), from = normEmail(b.email), msg = String(b.message || "").trim().slice(0, 4000);
    if (!name || !okEmail(from) || !msg) return res.status(400).json({ error: "Add your name, a valid email and your question." });
    if (limited(req, "contact", 5, 3600e3)) return res.status(429).json({ error: "Too many messages. Try again in an hour." });
    if (!mailReady()) return res.status(503).json({ error: "Email isn't switched on yet." });
    const id = rand(8); await kv("SET", "msg:" + id, JSON.stringify({ name, email: from, msg, page: clean(b.page, 80), at: new Date().toISOString() }), "EX", 365 * 86400); await kv("SADD", "msgs", id);
    try { await sendMail(env("CONTACT_EMAIL") || ADMINS()[0], `Surveyday question from ${name}`, `${name} <${from}> wrote (from ${clean(b.page, 80) || "the website"}):\n\n${msg}`, mailWrap(`<p><b>${esc(name)}</b> &lt;${esc(from)}&gt; wrote:</p><p style="white-space:pre-wrap">${esc(msg)}</p>`), null, from) }
    catch (e) { return res.status(502).json({ error: "That didn't go through. Try again in a minute." }) }
    return res.status(200).json({ ok: true });
  }
  /* "Email me when it's ready" on a coming-soon tool page: kept as a lead, one per email and tool */
  if (a === "notify") {
    const to = normEmail(b.email), tool = String(b.tool || "").replace(/[^a-z-]/g, "").slice(0, 30);
    if (!okEmail(to) || !tool) return res.status(400).json({ error: "Enter a valid email address, like you@example.com." });
    if (limited(req, "notify", 10, 3600e3)) return res.status(429).json({ error: "Too many tries. Try again in an hour." });
    const id = "n-" + tool + "-" + to.replace(/[^a-z0-9]/g, "").slice(0, 60);
    const fresh = !(await kvJSON("lead:" + id));
    await kv("SET", "lead:" + id, JSON.stringify({ email: to, tool, addr: "", county: "", optIn: true, consent: `Asked to be emailed when ${tool} is ready`, at: new Date().toISOString(), kind: "notify" }), "EX", 730 * 86400); await kv("SADD", "leads", id);
    /* a short confirmation, once per email and tool */
    const NAMES = { eecp: "the EECP builder", "fire-plan": "the fire safety plan builder", "generator-checklists": "generator checklists", licensing: "the licensing tools", plans: "online checkout for facility plans" };
    if (fresh && mailReady()) { const what = NAMES[tool] || "this Surveyday tool"; try { await sendMail(to, `You're on the list for ${what}`, `Thanks. We'll email you once, the day ${what} opens. Nothing else.\n\nSurveyday is an independent company, not affiliated with AHCA or any county emergency management office.`, mailWrap(`<p style="font-size:17px;margin:0 0 12px"><b>You're on the list</b></p><p>We'll email you once, the day ${esc(what)} opens. Nothing else.</p>`), null, null, SNAP_FROM()) } catch (e) { } }
    return res.status(200).json({ ok: true });
  }
  /* "Email me this snapshot": the PDF made in the browser, emailed; the lead is kept with the consent given */
  if (a === "snapmail") {
    const to = normEmail(b.email), pdf = String(b.pdf || "");
    if (!okEmail(to)) return res.status(400).json({ error: "Enter a valid email address, like you@example.com." });
    if (!pdf || pdf.length > 900000 || !Buffer.from(pdf.slice(0, 12), "base64").toString("latin1").startsWith("%PDF")) return res.status(400).json({ error: "The snapshot file couldn't be made. Reload the page and try again." });
    if (limited(req, "snapmail", 8, 3600e3)) return res.status(429).json({ error: "Too many emails from here. Try again in an hour." });
    if (!mailReady()) return res.status(503).json({ error: "Email isn't switched on yet." });
    const addr = clean(b.addr, 200), county = clean(b.county, 40), optIn = b.optIn === true, at = new Date().toISOString();
    const lead = { email: to, addr, county, optIn, consent: optIn ? "Yes, email me about Surveyday and my facility's plan. (checked by the visitor)" : "No follow-up emails (box left unchecked)", at, emailed: false };
    const id = rand(8);
    const file = (addr.split(",")[0] || "Facility").replace(/[^\w .-]/g, "").trim() + " - Surveyday snapshot.pdf";
    try {
      await sendMail(to, `Your facility snapshot: ${addr.split(",")[0] || "your facility"}`, `Here's the facility snapshot for ${addr}, as a PDF.\n\nWhen you're ready to build the plan: ${SITE}/snapshot/?addr=${encodeURIComponent(addr)}\n\nApproval is decided by your county's reviewers. Surveyday is an independent company, not affiliated with AHCA or any county emergency management office.`,
        mailWrap(`<p style="font-size:17px;margin:0 0 12px"><b>Your facility snapshot</b></p><p>The snapshot for ${esc(addr)} is attached as a PDF.</p><p><a href="${SITE}/snapshot/?addr=${encodeURIComponent(addr)}" style="display:inline-block;background:#0b5a43;color:#fff;padding:11px 20px;border-radius:10px;text-decoration:none">Open it online</a></p><p style="color:#666;font-size:13px">Approval is decided by your county's reviewers. Surveyday is an independent company, not affiliated with AHCA or any county emergency management office.</p>`),
        [{ filename: file, content: pdf }], null, SNAP_FROM());
      lead.emailed = true;
    } catch (e) { await kv("SET", "lead:" + id, JSON.stringify(lead), "EX", 730 * 86400); await kv("SADD", "leads", id); return res.status(502).json({ error: "We couldn't send the email. Check the address and try again." }) }
    await kv("SET", "lead:" + id, JSON.stringify(lead), "EX", 730 * 86400); await kv("SADD", "leads", id);
    return res.status(200).json({ ok: true });
  }
  if (!email) return res.status(401).json({ error: "Sign in first." });

  if (a === "checkout" && !checkoutOpen(email)) return res.status(503).json({ error: "Online checkout opens soon. Leave your email and we'll tell you the day it opens.", kind: "soon" });
  if (a === "testpay" && !checkoutOpen(email)) return res.status(503).json({ error: "Online checkout opens soon.", kind: "soon" });
  if (a === "verify" || a === "checkout") {
    const lic = await verifyLicense(b.license, getList);
    if (lic.error) return res.status(400).json(lic);
    /* the address they looked up should be this facility's; a different address is shown, not silently accepted */
    let addrMatch = null; if (b.addr) { const s = score({ ...lic, addr: lic.addr, zip: lic.zip }, { addr: norm(String(b.addr).split(",")[0]), zip: (String(b.addr).match(/\b\d{5}\b/) || [""])[0] }); addrMatch = s >= 6 }
    const cur = await kvJSON("fac:" + lic.license);
    if (cur && isActive(cur)) return res.status(409).json({ error: cur.owner === email ? `You already have an active plan for ${cur.name}. Each license needs one plan; this one is paid through ${cur.renews}.` : "This license already has an active Surveyday plan on another account. If that's a mistake, contact us.", license: lic.license });
    if (a === "verify") return res.status(200).json({ facility: lic, addrMatch, quote: await quote(email) });

    const Q = await quote(email), plan = Q.next.plan, base = Q.next.base;
    await kv("SET", "pending:" + lic.license, JSON.stringify(lic), "EX", 86400);
    if (stripeKey()) {
      const s = await stripe("checkout/sessions", {
        mode: "subscription", "line_items[0][quantity]": "1", "line_items[0][price_data][currency]": "usd", "line_items[0][price_data][unit_amount]": String(Q.next.price),
        "line_items[0][price_data][recurring][interval]": "year", "line_items[0][price_data][product_data][name]": `Surveyday CEMP plan · ${lic.name} (AHCA ${lic.license})`,
        customer_email: email, success_url: `${SITE}/account/?paid=1`, cancel_url: `${SITE}/checkout/?license=${lic.license}`,
        "metadata[license]": lic.license, "metadata[email]": email, "metadata[plan]": plan, "metadata[base]": String(base),
        "subscription_data[metadata][license]": lic.license, "subscription_data[metadata][email]": email
      });
      return res.status(200).json({ url: s.url, mode: billingMode() });
    }
    const token = rand(16); await kv("SET", "chk:" + token, JSON.stringify({ email, lic, plan, base, price: Q.next.price }), "EX", 3600);
    return res.status(200).json({ url: `/checkout/?test=${token}`, mode: "test" });
  }
  if (a === "testcheck") { const c = await kvJSON("chk:" + String(b.token || "")); if (!c || c.email !== email) return res.status(404).json({ error: "That test checkout has expired. Start again." }); return res.status(200).json({ checkout: c, mode: billingMode() }) }
  if (a === "testpay") {
    if (billingMode() !== "test") return res.status(400).json({ error: "Test checkout is off: payments go through Stripe." });
    const k = "chk:" + String(b.token || ""), c = await kvJSON(k);
    if (!c || c.email !== email) return res.status(404).json({ error: "That test checkout has expired. Start again." });
    await kv("DEL", k);
    try { const f = await activate({ email, lic: c.lic, plan: c.plan, base: c.base, mode: "test" }); await welcome(f); return res.status(200).json({ facility: f }) }
    catch (e) { return res.status(409).json({ error: e.message }) }
  }
  if (a === "cancel") {
    const n = normLic(b.license), f = n && await kvJSON("fac:" + n);
    if (!f || f.owner !== email) return res.status(404).json({ error: "Facility not found on your account." });
    if (f.stripeSub && stripeKey()) { try { await stripe("subscriptions/" + f.stripeSub, { cancel_at_period_end: "true" }) } catch (e) { return res.status(502).json({ error: "Stripe couldn't cancel it: " + e.message }) } }
    f.status = "canceling"; f.canceledAt = new Date().toISOString(); await kv("SET", "fac:" + f.license, JSON.stringify(f));
    return res.status(200).json({ facility: f, note: `Renewal is off. Your plan stays active through ${f.renews}.` });
  }
  if (a === "resume") {
    const n = normLic(b.license), f = n && await kvJSON("fac:" + n);
    if (!f || f.owner !== email) return res.status(404).json({ error: "Facility not found on your account." });
    if (f.stripeSub && stripeKey()) { try { await stripe("subscriptions/" + f.stripeSub, { cancel_at_period_end: "false" }) } catch (e) { return res.status(502).json({ error: e.message }) } }
    f.status = "active"; delete f.canceledAt; await kv("SET", "fac:" + f.license, JSON.stringify(f));
    return res.status(200).json({ facility: f });
  }
  return res.status(400).json({ error: "Unknown action." });
}

/* renewal reminders: 14 days before a facility renews, once per renewal (called from the daily cron) */
export async function renewalReminders(today = new Date().toISOString().slice(0, 10)) {
  const sent = []; if (!mailReady()) return sent;
  for (const l of (await kv("SMEMBERS", "facs")) || []) {
    const f = await kvJSON("fac:" + l); if (!f || f.status !== "active" || !f.renews || f.remindedFor === f.renews) continue;
    const days = Math.round((Date.parse(f.renews) - Date.parse(today)) / 864e5); if (days > 14 || days < 0) continue;
    try {
      await sendMail(f.owner, `${f.name}: your Surveyday plan renews on ${f.renews}`, `Your plan for ${f.name} (AHCA license ${f.license}) renews automatically on ${f.renews} at ${dollars(f.price)} for another year.\n\nTo stop it, cancel from your account before then: ${SITE}/account/`,
        mailWrap(`<p style="font-size:17px;margin:0 0 12px"><b>${f.name} renews on ${f.renews}</b></p><p>Your plan for AHCA license ${f.license} renews automatically at ${dollars(f.price)} for another year. Nothing to do if you'd like to keep it.</p><p>To stop it, <a href="${SITE}/account/">cancel from your account</a> before ${f.renews}.</p>`));
      f.remindedFor = f.renews; await kv("SET", "fac:" + f.license, JSON.stringify(f)); sent.push(f.license);
    } catch (e) { }
  }
  return sent;
}
