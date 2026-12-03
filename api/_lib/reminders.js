// Expiration reminders: the reminder types, their schedules, and every email we send.
// Informational only: these emails go to the account holder who opted in, never to anyone else.
import { env, esc, SITE, kv } from "./core.js";

export const CONSENT_VER = "2026-12-02";
export const CONSENT_TEXT = "Email me reminders about the deadlines I've confirmed in Surveyday, for the types I checked. Reminders are a convenience. I'm responsible for my deadlines. I can stop them at any time.";
export const TYPES = {
  agreements: { label: "Agreements (receiving facility, transportation, vendors)", stages: [90] },
  fire: { label: "Fire safety plan approval letter", stages: [60, 30] },
  eecp: { label: "EECP approval check", stages: [30] },
  license: { label: "AHCA license", stages: [60, 30] },
  cemp: { label: "CEMP annual renewal", stages: [75, 30, 14] },
  drills: { label: "Drills and staff training", stages: [0] },
  summary: { label: "Weekly summary of what's coming up (all facilities)", stages: [] }
};
export const TYPE_KEYS = Object.keys(TYPES);
export const POSTAL = () => env("SD_POSTAL_ADDRESS");
export const REPLY_TO = () => env("REMIND_REPLY_TO") || "andrewjgallo96@gmail.com";
export const FROM = () => env("REMIND_FROM") || "Surveyday <reminders@mysurveyday.com>";
export const TEST_TO = () => env("REMIND_TEST_TO") || "andrewjgallo96@gmail.com";
export const TEST_MODE = () => env("REMIND_TEST_MODE") === "1";
/* plans: free during beta; paid plans can be required later without code changes */
export const BETA = () => env("REMIND_BETA") !== "0";
export const allowed = user => BETA() || !!(user && (user.plan === "paid" || user.paid));

export const fmt = iso => new Date(iso + "T12:00:00Z").toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" });
export const fmtShort = iso => new Date(iso + "T12:00:00Z").toLocaleDateString("en-US", { month: "long", day: "numeric", timeZone: "UTC" });
export const monthOf = iso => new Date(iso + "T12:00:00Z").toLocaleDateString("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
/* dates are the account holder's local dates (their browser's time zone), defaulting to Eastern */
export const okTZ = tz => { try { return tz && Intl.DateTimeFormat("en-US", { timeZone: tz }) && String(tz).slice(0, 60) } catch (e) { return "" } };
export const dayIn = (ts, tz) => new Date(ts).toLocaleDateString("en-CA", { timeZone: okTZ(tz) || "America/New_York" });
export const dayET = ts => dayIn(ts, "America/New_York");
export const todayIn = tz => dayIn(Date.now(), tz);
export const todayET = () => todayIn("America/New_York");
export const daysBetween = (a, b) => Math.round((Date.parse(a + "T12:00:00Z") - Date.parse(b + "T12:00:00Z")) / 864e5);
export const addDays = (iso, n) => new Date(Date.parse(iso + "T12:00:00Z") + n * 864e5).toISOString().slice(0, 10);
export const okDate = s => /^\d{4}-\d{2}-\d{2}$/.test(String(s)) && !isNaN(Date.parse(s + "T12:00:00Z"));

/* subjects carry the year whenever the date isn't in the current year */
const fmtSubj = iso => iso.slice(0, 4) === todayET().slice(0, 4) ? fmtShort(iso) : fmt(iso);
/* what each reminder tells the person to do */
export function action(it, fac, county) {
  const d = fmt(it.due), F = fac || "your facility";
  switch (it.type) {
    case "agreements": { const v = /s$/i.test(String(it.label).trim()) ? "end" : "ends"; return { subj: `${it.label} for ${F} ${v} ${fmtSubj(it.due)}`, line: `The ${it.label} for ${F} ${v} ${d}.`, short: `${it.label} ${v} ${d}`, todo: "Start the renewal now. County reviewers send back plans with agreements that expire within 60 days of submission." } }
    case "fire": return { short: `Fire safety plan approval expires ${d}`, subj: `Fire plan approval for ${F} expires ${fmtSubj(it.due)}`, line: `The fire safety plan approval letter for ${F} expires ${d}. Approvals last one year.`, todo: "Contact your fire authority now to schedule the review and inspection; re-inspection can take several weeks." };
    case "eecp": return { short: `EECP check due ${d} (a year since its approval)`, subj: `Check the EECP for ${F} by ${fmtSubj(it.due)}`, line: `It's been close to a year since the EECP for ${F} was approved (${fmt(addDays(it.due, -365))}).`, todo: "Check whether anything changed: generator, fuel, cooled area or beds. If something changed, the EECP needs a new approval before your CEMP renewal." };
    case "license": return { short: `AHCA license expires ${d}`, subj: `AHCA license for ${F} expires ${fmtSubj(it.due)}`, line: `The AHCA license for ${F} expires ${d}.`, todo: "Start the license renewal with AHCA now, and attach the new license to your CEMP when it arrives." };
    case "cemp": if (/^(notify|ahcaproof)$/.test(String(it.id || ""))) return { short: `${it.label} by ${d}`, subj: `${it.label} for ${F} by ${fmtSubj(it.due)}`, line: `${it.label} for ${F} by ${d}.`, todo: it.id === "notify" ? "Rule 59A-36.025: written notice to residents and their representatives within 5 business days of submitting the plan." : "Rule 59A-36.025: send AHCA proof of the county's approval within 30 days." };
      return { short: `CEMP annual renewal due ${d}`, subj: `CEMP renewal for ${F} is due ${fmtSubj(it.due)}`, line: `The annual CEMP review for ${F} is due ${d}.`, todo: `Update the plan and resubmit it to ${county ? county + " County" : "your county"} emergency management. Bring in last year's plan to start from what you already have.` };
    case "drills": return { short: `${it.label}: ${monthOf(it.due)}`, subj: `${it.label} for ${F}: ${monthOf(it.due)}`, line: `${it.label} for ${F} is scheduled for ${monthOf(it.due)}.`, todo: "Pick the date, run it, and record who attended. Reviewers ask for the records." };
    default: return { short: `${it.label}: ${d}`, subj: `${it.label} for ${F}: ${fmtSubj(it.due)}`, line: `${it.label} for ${F}: ${d}.`, todo: "" };
  }
}

const btn = (href, t) => `<p style="margin:22px 0"><a href="${href}" style="display:inline-block;background:#0a7c59;color:#fff;padding:11px 18px;border-radius:10px;text-decoration:none;font-weight:600">${esc(t)}</a></p>`;
/* the footer every reminder carries: who we are, why they get it, how to stop, where we are */
/* readable for everyone: 16px dark body text, footer and unsubscribe at 14px in dark gray (7:1 on the page) */
export function frame(inner, { stopUrl, why }) {
  const postal = POSTAL();
  return `<!doctype html><html><body style="margin:0;background:#f5f5f7"><div style="max-width:600px;margin:0 auto;padding:28px 20px;font:16px/1.6 -apple-system,Segoe UI,Arial,sans-serif;color:#1d1d1f">
<p style="margin:0 0 18px;font-weight:700;font-size:18px;color:#075e44">Surveyday</p>
<div style="background:#fff;border-radius:14px;padding:24px 22px;font-size:16px;color:#1d1d1f">${inner}</div>
<p style="color:#3a3a40;font-size:14px;line-height:1.6;margin:20px 4px 0">${esc(why)} Reminders are a convenience. You're responsible for your deadlines.</p>
<p style="font-size:14px;margin:10px 4px 0"><a href="${stopUrl}" style="color:#1d1d1f;text-decoration:underline;font-weight:600">Stop these reminders</a> &nbsp;·&nbsp; <a href="${SITE}/cemp/#reminders" style="color:#1d1d1f;text-decoration:underline">Manage reminder settings</a></p>
<p style="color:#3a3a40;font-size:14px;margin:10px 4px 0">Surveyday${postal ? " · " + esc(postal) : ""}</p></div></body></html>`;
}
/* one heading per facility, then its dates; every line has its date */
const groupRows = (list, t) => { const by = new Map(); for (const x of list) { const k = x.fac || "Your facility"; if (!by.has(k)) by.set(k, []); by.get(k).push(x) }
  return [...by.entries()].map(([fac, L]) => `<tr><td colspan="2" style="padding:16px 0 6px;font-size:17px;font-weight:700;color:#1d1d1f;border-bottom:2px solid #0a7c59">${esc(fac)}</td></tr>` + L.map(it => { const a = action(it, fac, it.county), n = daysBetween(it.due, t);
    return `<tr><td style="padding:10px 0;border-bottom:1px solid #e3e3e8;font-size:16px;color:#1d1d1f">${esc(a.short)}</td><td style="padding:10px 0 10px 12px;border-bottom:1px solid #e3e3e8;text-align:right;white-space:nowrap;font-size:15px;color:#3a3a40">${n > 0 ? n + " day" + (n === 1 ? "" : "s") + " left" : n === 0 ? "today" : "passed"}</td></tr>` }).join("")).join("") };
const groupText = list => { const by = new Map(); for (const x of list) { const k = x.fac || "Your facility"; if (!by.has(k)) by.set(k, []); by.get(k).push(x) } return [...by.entries()].map(([fac, L]) => `${fac}\n${L.map(it => "- " + action(it, fac, it.county).short).join("\n")}`).join("\n\n") };
const footText = (why, stopUrl) => `\n\n${why} Reminders are a convenience. You're responsible for your deadlines.\nStop these reminders: ${stopUrl}\nManage reminder settings: ${SITE}/cemp/#reminders\nSurveyday${POSTAL() ? " · " + POSTAL() : ""}`;

export function reminderMail(it, fac, county, stopUrl, consentAt, tz) {
  const a = action(it, fac, county), link = `${SITE}/cemp/#dates`;
  const why = `You're getting this because you turned on Surveyday deadline reminders${consentAt ? " on " + fmt(dayIn(consentAt, tz)) : ""} for ${fac || "your facility"}.`;
  const days = daysBetween(it.due, todayIn(tz));
  const when = it.type === "drills" ? "" : days > 0 ? `<p style="margin:0 0 6px;color:#3a3a40;font-size:16px">${days} day${days === 1 ? "" : "s"} left</p>` : "";
  const html = frame(`<p style="margin:0 0 4px;font-size:16px;font-weight:700;color:#075e44">${esc(fac || "Your facility")}</p>${when}<p style="font-size:19px;margin:0 0 12px"><b>${esc(a.line)}</b></p><p style="margin:0;font-size:16px">${esc(a.todo)}</p>${btn(link, "Open it in Surveyday")}<p style="margin:0;color:#3a3a40;font-size:14px">Surveyday doesn't contact anyone or submit anything for you.</p>`, { stopUrl, why });
  return { subject: a.subj, html, text: `${a.line}\n\n${a.todo}\n\nOpen it in Surveyday: ${link}${footText(why, stopUrl)}` };
}
export function summaryMail(list, stopUrl, consentAt, tz) {
  const why = `You're getting this weekly summary because you turned it on in Surveyday${consentAt ? " on " + fmt(dayIn(consentAt, tz)) : ""}.`;
  const rows = list.length ? groupRows(list, todayIn(tz)) : `<tr><td style="padding:8px 0;font-size:16px">Nothing due in the next 90 days.</td></tr>`;
  const html = frame(`<p style="font-size:19px;margin:0 0 8px"><b>Coming up in the next 90 days</b></p><table style="width:100%;border-collapse:collapse">${rows}</table>${btn(`${SITE}/cemp/#dates`, "Open your dates")}`, { stopUrl, why });
  return { subject: list.length ? `This week: ${list.length} deadline${list.length === 1 ? "" : "s"} in the next 90 days` : "This week: nothing due in the next 90 days", html, text: `Coming up in the next 90 days:\n\n${groupText(list) || "Nothing due."}\n\n${SITE}/cemp/#dates${footText(why, stopUrl)}` };
}
export function testMail(f, stopUrl, consentAt, tz) {
  const t = todayIn(tz), list = (f.items || []).slice().sort((a, b) => a.due.localeCompare(b.due));
  const why = `This is a test you asked for in Surveyday. Real reminders come one at a time, weeks before each date.`;
  const L = list.map(it => ({ ...it, fac: f.name, county: f.county })), rows = groupRows(L, t);
  const html = frame(`<p style="margin:0 0 6px;color:#3a3a40;font-size:15px">Test</p><p style="font-size:19px;margin:0 0 8px"><b>Your reminders</b></p><p style="margin:0 0 6px;font-size:16px">${list.length} date${list.length === 1 ? "" : "s"} will get reminders. Each one is emailed on its own schedule, weeks ahead; here they are together:</p><table style="width:100%;border-collapse:collapse">${rows || `<tr><td style="font-size:16px">No dates yet.</td></tr>`}</table>${btn(`${SITE}/cemp/#dates`, "Open your dates")}`, { stopUrl, why });
  return { subject: `[Test] ${list.length} reminder${list.length === 1 ? "" : "s"} for ${f.name}`, html, text: `Test: your reminders\n\n${groupText(L) || "No dates yet."}\n\n${SITE}/cemp/#dates${footText(why, stopUrl)}` };
}
export function confirmMail(link, wasEmail) {
  const html = frame(`<p style="font-size:18px;margin:0 0 12px"><b>Confirm this address for Surveyday reminders</b></p><p style="margin:0">Someone signed in as ${esc(wasEmail)} asked to send deadline reminders to this address. Nothing is sent here until you confirm.</p>${btn(link, "Confirm this address")}<p style="margin:0;color:#6e6e73;font-size:13px">Didn't ask for this? Ignore this email.</p>`, { stopUrl: `${SITE}/cemp/#reminders`, why: "You're getting this one-time email because this address was entered for Surveyday reminders." });
  return { subject: "Confirm your address for Surveyday reminders", html, text: `Confirm this address for Surveyday deadline reminders: ${link}\nIf you didn't ask for this, ignore this email.` };
}
export function onMail(types, facs, stopUrl, consentAt, tz) {
  const why = `You're getting this because you turned on Surveyday deadline reminders on ${fmt(dayIn(consentAt, tz))}.`;
  const html = frame(`<p style="font-size:18px;margin:0 0 12px"><b>Reminders are on</b></p><p style="margin:0 0 10px">We'll email you before these deadlines:</p><ul style="margin:0;padding-left:20px">${types.map(t => `<li>${esc(TYPES[t].label)}</li>`).join("")}</ul><p style="margin:14px 0 0">For: ${esc(facs.join(", ") || "your facility")}. Only dates you've confirmed are used.</p>${btn(`${SITE}/cemp/#reminders`, "Reminder settings")}`, { stopUrl, why });
  return { subject: "Surveyday reminders are on", html, text: `Reminders are on for: ${types.map(t => TYPES[t].label).join("; ")}.\nOnly dates you've confirmed are used.\nSettings: ${SITE}/cemp/#reminders${footText(why, stopUrl)}` };
}

/* every send goes through here: test mode, one-click unsubscribe headers, reply-to, a log line */
export const pause = ms => new Promise(ok => setTimeout(ok, ms));
export async function deliver(to, m, { stopUrl, tag, user }) {
  const real = to, dest = TEST_MODE() ? TEST_TO() : to;
  const headers = stopUrl ? { "List-Unsubscribe": `<${stopUrl}>`, "List-Unsubscribe-Post": "List-Unsubscribe=One-Click" } : {};
  const send = () => fetch("https://api.resend.com/emails", {
    method: "POST", headers: { authorization: `Bearer ${env("RESEND_API_KEY")}`, "content-type": "application/json" },
    body: JSON.stringify({ from: FROM(), to: [dest], reply_to: REPLY_TO(), subject: (TEST_MODE() && dest !== real ? `[TEST for ${real}] ` : "") + m.subject, html: m.html, text: m.text, headers, tags: tag ? [{ name: "kind", value: String(tag).replace(/[^\w-]/g, "_").slice(0, 60) }] : undefined })
  });
  let r = await send();
  for (let i = 0; r.status === 429 && i < 3; i++) { await new Promise(ok => setTimeout(ok, 700 * (i + 1))); r = await send() }
  const body = await r.text(); let id = ""; try { id = JSON.parse(body).id || "" } catch (e) {}
  const line = { at: new Date().toISOString(), user: user || real, to: dest, tag: tag || "", subject: m.subject.slice(0, 140), id, status: r.ok ? "sent" : "failed:" + r.status };
  try { await kv("LPUSH", "r2:log", JSON.stringify(line)); await kv("LTRIM", "r2:log", 0, 4999) } catch (e) {}
  if (!r.ok) throw new Error("email: HTTP " + r.status + " " + body.slice(0, 200));
  return id;
}
