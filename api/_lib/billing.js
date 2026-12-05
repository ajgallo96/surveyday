// Plans, prices and paid facilities. One paid facility = one verified AHCA license, billed yearly.
//
// Data model (Upstash Redis):
//   fac:<license>        {license, name, addr, city, zip, county, owner, plan:"founding"|"standard", base, price,
//                          multi, status:"active"|"canceling"|"canceled", started, renews, projId, mode:"test"|"live",
//                          stripeCustomer, stripeSub, remindedFor}
//   ufac:<email>         set of the licenses this account pays for
//   founding:lics        set of licenses ever given the founding price (the first FOUNDING_LIMIT paid facilities)
//   facs                 set of every paid license (for the renewal reminder run)
//   chk:<token>          a test-mode checkout waiting to be completed (1 hour)
//
// Prices are in cents. The founding price is locked for as long as that facility stays subscribed; three or more paid
// facilities on one account take 20% off each (founding or standard).
import { kv, kvJSON, env, ADMINS, normEmail, isPaid } from "./core.js";

export const PLAN = {
  founding: 19900, standard: 29900,
  foundingLimit: +env("FOUNDING_LIMIT") || 100,
  multiMin: 3, multiPct: 20
};
export const dollars = c => "$" + (c / 100).toFixed(c % 100 ? 2 : 0);
/* Stripe stays in test mode until the owner approves live billing (BILLING_LIVE=1 and a live key) */
export const stripeKey = () => { const k = env("STRIPE_SECRET_KEY"); if (!k) return ""; if (k.startsWith("sk_live_") && env("BILLING_LIVE") !== "1") return ""; return k };
export const billingMode = () => { const k = stripeKey(); return k ? (k.startsWith("sk_live_") ? "live" : "stripe-test") : "test" };

export const normLic = s => { const t = String(s || "").toUpperCase().replace(/[^A-Z0-9]/g, ""); const m = t.match(/^(?:AL)?0*(\d{3,8})$/); return m ? m[1] : "" };

export async function foundingLeft() { const n = (await kv("SCARD", "founding:lics")) || 0; return Math.max(0, PLAN.foundingLimit - n) }
export async function facilitiesOf(email) {
  const out = []; for (const l of (await kv("SMEMBERS", "ufac:" + normEmail(email))) || []) { const f = await kvJSON("fac:" + l); if (f) out.push(f) }
  return out.sort((a, b) => String(a.started).localeCompare(String(b.started)));
}
export const isActive = f => !!f && (f.status === "active" || f.status === "canceling") && (!f.renews || f.renews >= new Date().toISOString().slice(0, 10));
/* On the live site, checkout opens only with Stripe set up; until then only admins can run the test checkout,
   and their test purchases don't use up founding spots. Preview deployments and local tests keep the test checkout. */
export const isLive = () => env("VERCEL_ENV") === "production";
export const checkoutOpen = email => !!stripeKey() || !isLive() || (!!email && ADMINS().includes(normEmail(email)));

/* the account may use the builder, AI, sync and reminders: an admin, or anyone with an active paid facility */
export async function entitled(email) {
  if (!email) return false; if (ADMINS().includes(normEmail(email))) return true;
  /* a complimentary account the owner switched on (PAID_EMAILS or user.paid) */
  if (isPaid(email, await kvJSON("user:" + normEmail(email)))) return true;
  return (await facilitiesOf(email)).some(isActive);
}

/* what the next facility on this account would cost, and what each existing one costs after it */
export async function quote(email) {
  const left = await foundingLeft(), mine = email ? (await facilitiesOf(email)).filter(isActive) : [];
  const n = mine.length + 1, multi = n >= PLAN.multiMin, base = left > 0 ? PLAN.founding : PLAN.standard;
  const price = multi ? Math.round(base * (100 - PLAN.multiPct) / 100) : base;
  return { foundingLeft: left, foundingLimit: PLAN.foundingLimit, founding: PLAN.founding, standard: PLAN.standard, multiMin: PLAN.multiMin, multiPct: PLAN.multiPct,
    yours: mine.length, next: { plan: left > 0 ? "founding" : "standard", base, multi, price }, mode: billingMode(), open: checkoutOpen(email),
    site: isLive() ? "live" : env("VERCEL_ENV") === "preview" ? "test" : "dev", build: isLive() ? "" : String(env("VERCEL_GIT_COMMIT_SHA") || "local").slice(0, 7) };
}

/* after any change to an account's paid facilities, every facility's price follows the 20% rule */
export async function reprice(email) {
  const all = (await facilitiesOf(email)).filter(isActive), multi = all.length >= PLAN.multiMin, changed = [];
  for (const f of all) { const p = multi ? Math.round(f.base * (100 - PLAN.multiPct) / 100) : f.base; if (p !== f.price || f.multi !== multi) { f.price = p; f.multi = multi; await kv("SET", "fac:" + f.license, JSON.stringify(f)); changed.push(f) } }
  return changed;
}

/* a paid facility starts (or renews): one license, one facility, one account */
export async function activate({ email, lic, plan, base, mode, stripeCustomer, stripeSub }) {
  email = normEmail(email); const now = new Date(), cur = await kvJSON("fac:" + lic.license);
  if (cur && isActive(cur) && cur.owner !== email) throw new Error("This license already has a paid plan on another account.");
  if (plan === "founding" && !(mode === "test" && isLive())) await kv("SADD", "founding:lics", lic.license);
  const renews = new Date(now.getTime() + 365 * 864e5).toISOString().slice(0, 10);
  const f = { license: lic.license, name: lic.name, addr: lic.addr, city: lic.city, zip: lic.zip, county: lic.county || "", beds: lic.beds || null,
    owner: email, plan, base, price: base, multi: false, status: "active", started: (cur && cur.owner === email && cur.started) || now.toISOString(), renews,
    projId: (cur && cur.owner === email && cur.projId) || "", mode, stripeCustomer: stripeCustomer || "", stripeSub: stripeSub || "" };
  await kv("SET", "fac:" + f.license, JSON.stringify(f)); await kv("SADD", "ufac:" + email, f.license); await kv("SADD", "facs", f.license);
  await reprice(email);
  return kvJSON("fac:" + f.license);
}

/* the AHCA license, matched against the state's list of assisted living facilities */
export async function verifyLicense(raw, getList) {
  const n = normLic(raw); if (!n) return { error: "Enter your AHCA license number, like AL12345 or 12345." };
  const list = await getList(), f = list.find(x => normLic(x.lic) === n || normLic(x.file) === n);
  if (!f) return { error: "We couldn't find that license number in the state's list of assisted living facilities. Check it on your license certificate." };
  if (f.status && !/active|licensed|current/i.test(f.status)) return { error: `The state lists this license as “${f.status}”. Only an active license can be used.` };
  return { license: n, name: f.name, addr: f.addr, city: f.city, zip: f.zip, beds: f.beds, county: f.county || "", status: f.status || "" };
}
