// CEMP Builder: daily reminder run (Vercel Cron, see vercel.json).
// Emails each subscriber about 30 days and again about 14 days before each due date,
// then moves the date forward a year once it has passed, since reviews repeat annually.
import { kv, sendMail, esc, fmtDate, mailWrap, SITE, KV_URL, KV_TOKEN } from "./remind.js";

const todayET = () => new Date().toLocaleDateString("en-CA", { timeZone: "America/New_York" });
const days = (a, b) => Math.round((Date.parse(a + "T12:00:00Z") - Date.parse(b + "T12:00:00Z")) / 864e5);
const addYear = iso => { const [y, m, d] = iso.split("-").map(Number); const last = new Date(Date.UTC(y + 1, m, 0)).getUTCDate(); return `${y + 1}-${String(m).padStart(2, "0")}-${String(Math.min(d, last)).padStart(2, "0")}`; };

export default async function handler(req, res) {
  const secret = String(process.env.CRON_SECRET || "").trim();
  if (!secret || req.headers.authorization !== `Bearer ${secret}`) return res.status(401).json({ error: "unauthorized" });
  if (!KV_URL || !KV_TOKEN || !process.env.RESEND_API_KEY) return res.status(200).json({ skipped: "not configured" });
  const today = todayET(), ids = (await kv("SMEMBERS", "rem:ids")) || [];
  let sent = 0, failed = 0;
  for (const id of ids) {
    const raw = await kv("GET", "rem:" + id);
    if (!raw) { await kv("SREM", "rem:ids", id); continue; }
    const o = JSON.parse(raw); let dirty = false;
    for (const it of o.items) {
      let n = days(it.due, today);
      if (n < -21) { it.due = addYear(it.due); it.sent = {}; dirty = true; n = days(it.due, today); }
      const mark = n <= 14 && n >= 0 ? "14" : n <= 30 && n > 14 ? "30" : null;
      if (!mark || (it.sent || {})[it.due + ":" + mark]) continue;
      const unsub = `${SITE}/api/remind?u=${o.id}`, when = n === 0 ? "today" : `in ${n} day${n === 1 ? "" : "s"}`;
      try {
        await sendMail(o.email, `${it.label} is due ${when}: ${o.facility}`,
          `${it.label} for ${o.facility} is due ${when}, on ${fmtDate(it.due)}.\n\nOpen the CEMP Builder to update and resubmit: ${SITE}/cemp/\n\nStop these reminders: ${unsub}`,
          mailWrap(`<p style="font-size:17px"><b>${esc(it.label)}</b> for ${esc(o.facility)} is due ${when}, on ${fmtDate(it.due)}.</p><p>Your saved answers are still in the CEMP Builder on the computer you used. Review what changed this year (staff, residents, contracts, generator, phone numbers), update the plan and resubmit it to ${esc(o.county ? o.county + " County" : "your county")} emergency management.</p><p><a href="${SITE}/cemp/" style="display:inline-block;background:#0a7c59;color:#fff;padding:10px 18px;border-radius:10px;text-decoration:none">Open the CEMP Builder</a></p>`, unsub));
        it.sent = { ...(it.sent || {}), [it.due + ":" + mark]: new Date().toISOString() }; dirty = true; sent++;
      } catch (e) { failed++; console.error("remind-cron send", e.message); }
    }
    if (dirty) await kv("SET", "rem:" + id, JSON.stringify(o));
  }
  console.log(`remind-cron ${today}: checked ${ids.length}, sent ${sent}, failed ${failed}`);
  return res.status(200).json({ checked: ids.length, sent, failed });
}
