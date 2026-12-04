// The CEMP Builder, served only to accounts that may use it: an admin, or an account with an active paid facility.
// The builder's page is not a public file: the build step moves it out of the static output (see vercel.json), and
// /cemp/ is rewritten here. Anyone else is sent to sign in, or to add a facility.
import fs from "node:fs"; import path from "node:path";
import { sessionEmail, storeReady } from "./_lib/core.js";
import { entitled } from "./_lib/billing.js";

let HTML = null;
const load = () => { if (HTML) return HTML; for (const p of [path.join(process.cwd(), "api/_app/cemp.html"), path.join(process.cwd(), "cemp/index.html")]) { try { HTML = fs.readFileSync(p, "utf8"); return HTML } catch (e) { } } return null };

export default async function handler(req, res) {
  res.setHeader("cache-control", "private, no-store");
  const q = new URLSearchParams(req.query || {}); q.delete("path"); const qs = q.toString(), back = "/cemp/" + (qs ? "?" + qs : "");
  const email = storeReady() ? await sessionEmail(req) : "";
  if (!email) { res.statusCode = 302; res.setHeader("location", "/account/?next=" + encodeURIComponent(back)); return res.end() }
  if (!(await entitled(email))) { res.statusCode = 302; res.setHeader("location", "/account/?need=plan&next=" + encodeURIComponent(back)); return res.end() }
  const h = load(); if (!h) { res.statusCode = 500; return res.end("The builder is missing from this deployment.") }
  res.setHeader("content-type", "text/html; charset=utf-8"); res.statusCode = 200; return res.end(h);
}
