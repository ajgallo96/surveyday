// Daily reminder run (Vercel Cron, see vercel.json). For each opted-in account: every confirmed date
// whose reminder stage falls due today (or was missed since) gets one email per stage, never twice:
// each send is recorded under r2:sent:<user>|<facility>|<item>|<due>|<stage> before the email goes out.
// Mondays also bring one weekly summary per account that asked for it.
import { pruneOrphans } from "./remind.js";
import { kv, kvJSON } from "./_lib/core.js";
import { TYPES, todayIn, daysBetween, reminderMail, summaryMail, deliver, allowed, pause } from "./_lib/reminders.js";
import { remStopUrl } from "./remind.js";
import { renewalReminders } from "./billing.js";
import { entitled } from "./_lib/billing.js";

export const config = { maxDuration: 60 };
export async function runReminders({ only, today } = {}) {

  const fixed = today;
  const users = only ? [only] : ((await kv("SMEMBERS", "r2:users")) || []);
  let sent = 0, failed = 0, skipped = 0;
  for (const email of users) {
    const r = await kvJSON("r2:u:" + email); if (!r) { skipped++; continue }
    /* facilities of deleted projects are dropped before anything is sent */
    if (await pruneOrphans(r, email)) await kv("SET", "r2:u:" + email, JSON.stringify(r));
    if (!r.on || r.bounced || !r.tok) { skipped++; continue }
    today = fixed || todayIn(r.tz); const monday = new Date(today + "T12:00:00Z").getUTCDay() === 1, week = today;
    const user = await kvJSON("user:" + email); if (!allowed(user)) { skipped++; continue }
    /* reminders are part of a facility plan: none once the account has no active plan */
    if (!(await entitled(email))) { skipped++; continue }
    const types = new Set(r.types || []), su = remStopUrl(r.tok);
    for (const f of Object.values(r.facilities || {}).filter(f => f && f.name && !/^\s*(your|the|my)\s+facility\s*$/i.test(f.name))) for (const it of f.items || []) {
      if (!types.has(it.type) || !TYPES[it.type]) continue;
      const left = daysBetween(it.due, today); if (left < 0) continue;
      const sn = (r.snooze || {})[f.key + "|" + it.id]; if (sn && sn >= today) continue;
      /* the latest stage that's due by today; earlier missed stages aren't sent on top of it */
      const stage = TYPES[it.type].stages.filter(s => left <= s).sort((a, b) => a - b)[0];
      if (stage === undefined) continue;
      const key = `r2:sent:${email}|${f.key}|${it.id}|${it.due}|${stage}`;
      const fresh = await kv("SET", key, today, "NX", "EX", 400 * 86400); if (!fresh) continue;
      try { await deliver(r.email, reminderMail(it, f.name, f.county, su, r.consent && r.consent.at, r.tz), { stopUrl: su, tag: it.type + "-" + stage, user: email }); sent++; await pause(550) }
      catch (e) { failed++; await kv("DEL", key); console.error("remind send", e.message) }
    }
    if (monday && types.has("summary")) {
      const key = `r2:sent:${email}|summary|${week}`;
      if (await kv("SET", key, today, "NX", "EX", 30 * 86400)) {
        const list = Object.values(r.facilities || {}).flatMap(f => (f.items || []).map(x => ({ ...x, fac: f.name }))).filter(x => { const n = daysBetween(x.due, today); return n >= 0 && n <= 90 }).sort((a, b) => a.due.localeCompare(b.due)).slice(0, 25);
        try { await deliver(r.email, summaryMail(list, su, r.consent && r.consent.at, r.tz), { stopUrl: su, tag: "summary", user: email }); sent++; await pause(550) } catch (e) { failed++; await kv("DEL", key) }
      }
    }
  }
  return { today: fixed || todayIn("America/New_York"), users: users.length, sent, failed, skipped };
}
export default async function handler(req, res) {
  const secret = String(process.env.CRON_SECRET || "").trim();
  if (!secret || req.headers.authorization !== `Bearer ${secret}`) return res.status(401).json({ error: "unauthorized" });
  const out = await runReminders();
  try { out.renewals = await renewalReminders() } catch (e) { out.renewalError = e.message }
  console.log("remind-cron", JSON.stringify(out));
  return res.status(200).json(out);
}
