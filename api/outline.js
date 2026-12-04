// CEMP Builder: trace one building's outline from an aerial photo of its lot.
// POST /api/outline { image: "data:image/jpeg;base64,...", ftPerPx, lot, attached }
// The picture is north-up. A yellow line marks the lot; a dashed cyan line marks the
// outline from public building records (it can include an attached neighbor).
// Returns { points: [[x,y],...] in picture pixels, confidence, note }. The builder only uses
// the result when it agrees with the lot line and the building records.

const MODEL = process.env.OUTLINE_AI_MODEL || process.env.AI_MODEL || "claude-sonnet-5-5";
const KEY = String(process.env.ANTHROPIC_API_KEY || "").trim().replace(/^["'](.*)["']$/, "$1").replace(/^ANTHROPIC_API_KEY\s*=\s*/, "").trim();
const hits = new Map();
export const config = { api: { bodyParser: { sizeLimit: "6mb" } } };

export default async function handler(req, res) {
  res.setHeader("cache-control", "no-store");
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });
  { const { sessionEmail } = await import("./_lib/core.js"), { entitled } = await import("./_lib/billing.js");
    const who = await sessionEmail(req).catch(() => ""); if (!(await entitled(who).catch(() => false))) return res.status(402).json({ error: "The AI helper is part of a paid facility plan. Sign in to the account that has the plan.", kind: "plan" }) }
  { const o = String(req.headers.origin || req.headers.referer || ""); if (o && !(/^https:\/\/([a-z0-9-]+\.)*(mysurveyday\.com|vercel\.app)(\/|$)/i.test(o) || /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?(\/|$)/.test(o))) return res.status(403).json({ error: "Not allowed" }); }
  if (!KEY) return res.status(501).json({ error: "AI is not set up on this site" });
  const ip = String(req.headers["x-forwarded-for"] || "").split(",")[0] || "anon", now = Date.now(), list = (hits.get(ip) || []).filter(t => now - t < 3600e3);
  if (list.length >= 15) return res.status(429).json({ error: "Too many requests; try again later." });
  hits.set(ip, [...list, now]);
  const b = typeof req.body === "string" ? JSON.parse(req.body || "{}") : (req.body || {});
  const m = String(b.image || "").match(/^data:(image\/(?:jpeg|png));base64,(.+)$/);
  if (!m || m[2].length > 5.5e6) return res.status(400).json({ error: "Send a JPEG or PNG data URL" });
  const ft = Math.max(.02, Math.min(2, +b.ftPerPx || .25));

  const prompt = `This is a straight-down aerial photo, about ${ft.toFixed(2)} feet per pixel.${b.rotated ? " It has been turned so the building's walls run straight across and straight up and down." : " North is at the top."}
${b.lot ? "The solid yellow line is the property line of the lot we care about." : "There is no lot line; the building of interest is the one under the dashed cyan line."}
The dashed cyan line is a rough building outline from a national dataset. It can be offset, simplified, or ${b.attached ? "it may include an attached neighbor (a duplex, townhouse or zero-lot-line home that shares a wall). " : ""}include parts that aren't this building.

Trace the outer edge of the roof of the one main building on this lot, as seen in the photo.
- If the building shares a wall with a neighbor, stop at the shared wall. The shared wall usually sits on or very near the lot line.
- Include attached garages and covered porches that are under the same roof. Leave out pools, pool cages, sheds, driveways, trees and the neighbor's house.
- Follow the real corners: give one point per corner, in order around the building.${b.rotated ? " Every wall should be exactly horizontal or exactly vertical in this picture, so consecutive points share an x or a y value." : " Most walls are straight and meet at right angles."}
- Trace the edge of the roof itself, not its shadow.
- Give coordinates in pixels of this picture (0,0 is the top-left corner). Thin white grid lines are drawn every 50 pixels and labeled along the top and left edges; use them to read positions accurately.
- List each corner once and don't retrace an edge. The outline must not cross itself.
- If the building is hidden by trees or you can't tell where it is, say so with a low confidence.

Reply with JSON only, no other text:
{"points":[[x,y],[x,y],...],"confidence":0.0-1.0,"note":"one short sentence about anything unusual"}`;

  try {
    const r = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: { "content-type": "application/json", "x-api-key": KEY, "anthropic-version": "2023-06-01" },
      body: JSON.stringify({ model: MODEL, max_tokens: 1200, messages: [{ role: "user", content: [
        { type: "image", source: { type: "base64", media_type: m[1], data: m[2] } },
        { type: "text", text: prompt }] }] })
    });
    const j = await r.json();
    if (!r.ok) return res.status(502).json({ error: (j.error && j.error.message) || "AI error" });
    const text = (j.content || []).filter(c => c.type === "text").map(c => c.text).join("");
    const o = JSON.parse((text.match(/\{[\s\S]*\}/) || ["{}"])[0]);
    const pts = (Array.isArray(o.points) ? o.points : []).filter(p => Array.isArray(p) && isFinite(p[0]) && isFinite(p[1])).slice(0, 60).map(p => [+p[0], +p[1]]);
    return res.status(200).json({ points: pts, confidence: Math.max(0, Math.min(1, +o.confidence || 0)), note: String(o.note || "").slice(0, 200) });
  } catch (e) { return res.status(502).json({ error: "Couldn't trace the photo" }); }
}
