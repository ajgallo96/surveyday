// CEMP Builder: read room names and exterior doors from an uploaded floor plan picture.
// POST /api/floor-ai  { image: "data:image/jpeg;base64,..." }
// Returns { rooms: [{ name, x, y }], exits: [{ x, y }] } with x and y as fractions of the picture (0 to 1).
// Uses ANTHROPIC_API_KEY from the Vercel project settings; without it the builder names rooms on the device.

const MODEL = process.env.FLOOR_AI_MODEL || process.env.AI_MODEL_SMALL || "claude-haiku-5-5";
const hits = new Map();

const KEY = String(process.env.ANTHROPIC_API_KEY || "").trim().replace(/^["'](.*)["']$/, "$1").replace(/^ANTHROPIC_API_KEY\s*=\s*/, "").trim();
export const config = { api: { bodyParser: { sizeLimit: "6mb" } } };

export default async function handler(req, res) {
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });
  { const { sessionEmail } = await import("./_lib/core.js"), { entitled } = await import("./_lib/billing.js");
    const who = await sessionEmail(req).catch(() => ""); if (!(await entitled(who).catch(() => false))) return res.status(402).json({ error: "The AI helper is part of a paid facility plan. Sign in to the account that has the plan.", kind: "plan" }) }
  { const o = String(req.headers.origin || req.headers.referer || ""); if (o && !(/^https:\/\/([a-z0-9-]+\.)*(mysurveyday\.com|vercel\.app)(\/|$)/i.test(o) || /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?(\/|$)/.test(o))) return res.status(403).json({ error: "Not allowed" }); }
  if (!KEY) return res.status(501).json({ error: "AI is not set up on this site" });

  const ip = String(req.headers["x-forwarded-for"] || "").split(",")[0] || "anon";
  const now = Date.now(), list = (hits.get(ip) || []).filter(t => now - t < 3600e3);
  if (list.length >= 20) return res.status(429).json({ error: "Too many requests; try again later." });
  hits.set(ip, [...list, now]);

  const m = String((req.body && req.body.image) || "").match(/^data:(image\/(?:jpeg|png|webp));base64,(.+)$/);
  if (!m) return res.status(400).json({ error: "Send a JPEG or PNG data URL" });
  if (m[2].length > 5.5e6) return res.status(413).json({ error: "Picture is too large" });

  const prompt = `This is a floor plan of a small assisted living facility (often a converted house).
List every room you can identify and every door to the outside.
For each room give its name as a short, standard label (Bedroom 1, Bedroom 2, Bathroom, Kitchen, Living room, Dining room, Family room, Laundry, Garage, Closet, Hallway, Office, Porch) and the position of a point inside the room, as x and y fractions of the picture's width and height (0,0 is the top-left corner).
Number bedrooms in reading order. Use the plan's own labels when they're readable (spell out abbreviations: BR, BDRM become Bedroom; BA becomes Bathroom; KIT becomes Kitchen; LIV becomes Living room; FAM becomes Family room).
For each door to the outside give its position the same way.
Reply with JSON only, no other text, in this shape:
{"rooms":[{"name":"Bedroom 1","x":0.21,"y":0.30}],"exits":[{"x":0.05,"y":0.52}]}`;

  try {
    const r = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: { "content-type": "application/json", "x-api-key": KEY, "anthropic-version": "2023-06-01" },
      body: JSON.stringify({
        model: MODEL,
        max_tokens: 1500,
        thinking: { type: "disabled" },
        messages: [{ role: "user", content: [
          { type: "image", source: { type: "base64", media_type: m[1], data: m[2] } },
          { type: "text", text: prompt }
        ] }]
      })
    });
    const j = await r.json();
    if (!r.ok) return res.status(502).json({ error: (j.error && j.error.message) || "AI error", ...(/x-api-key/i.test((j.error && j.error.message) || "") ? { keyType: (KEY.match(/^[A-Za-z]{1,6}(?:[-_][A-Za-z]{1,6}){0,2}/) || [""])[0], keyLength: KEY.length } : {}) });
    const text = (j.content || []).filter(c => c.type === "text").map(c => c.text).join("");
    const json = JSON.parse((text.match(/\{[\s\S]*\}/) || ["{}"])[0]);
    const ok = p => p && isFinite(p.x) && isFinite(p.y) && p.x >= 0 && p.x <= 1 && p.y >= 0 && p.y <= 1;
    return res.status(200).json({
      rooms: (json.rooms || []).filter(ok).slice(0, 60).map(q => ({ name: String(q.name || "").slice(0, 40), x: +q.x, y: +q.y })),
      exits: (json.exits || []).filter(ok).slice(0, 12).map(q => ({ x: +q.x, y: +q.y }))
    });
  } catch (e) {
    return res.status(502).json({ error: "Couldn't read the plan" });
  }
}
