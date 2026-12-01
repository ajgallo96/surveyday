// CEMP Builder: AI write-ups for the live website.
// Deploy on Vercel: put this file at api/cemp-ai.js next to index.html, then add
// ANTHROPIC_API_KEY (from console.anthropic.com) under Project Settings > Environment Variables.
// The page calls POST /api/cemp-ai automatically when it runs on your own domain.
// The key stays on the server; visitors never see it.

const MODEL = "claude-sonnet-5-5";
const hits = new Map(); // simple per-visitor limit: 30 write-ups per hour

const KEY = String(process.env.ANTHROPIC_API_KEY || "").trim().replace(/^["'](.*)["']$/, "$1").replace(/^ANTHROPIC_API_KEY\s*=\s*/, "").trim();
export default async function handler(req, res) {
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });

  const ip = String(req.headers["x-forwarded-for"] || "").split(",")[0] || "anon";
  const now = Date.now(), list = (hits.get(ip) || []).filter(t => now - t < 3600e3);
  if (list.length >= 30) return res.status(429).json({ error: "Too many requests; try again later." });
  hits.set(ip, [...list, now]);

  const prompt = String((req.body && req.body.prompt) || "").slice(0, 9000);
  if (!prompt) return res.status(400).json({ error: "Missing prompt" });

  try {
    const r = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        "x-api-key": KEY,
        "anthropic-version": "2023-06-01"
      },
      body: JSON.stringify({
        model: MODEL,
        max_tokens: 800,
        system: "You write precise, factual answers for Florida assisted living facility emergency plans (CEMPs). Plain text only. Never invent names, phone numbers, dates, vendors, quantities or agreements.",
        messages: [{ role: "user", content: prompt }]
      })
    });
    const j = await r.json();
    if (!r.ok) return res.status(502).json({ error: (j.error && j.error.message) || "AI error", keyShape: KEY.startsWith("sk-ant-api") ? "looks like an API key" : KEY.startsWith("sk-ant-admin") ? "this is an Admin key, not an API key" : KEY.startsWith("sk-ant-oat") ? "this is a Claude subscription sign-in token, not an API key" : "doesn't start with sk-ant-api", keyType: (KEY.match(/^[A-Za-z]{1,6}(?:[-_][A-Za-z]{1,6}){0,2}/) || [""])[0], keyLength: KEY.length });
    const text = (j.content || []).filter(c => c.type === "text").map(c => c.text).join("").trim();
    return res.status(200).json({ text });
  } catch (e) {
    return res.status(502).json({ error: "AI service unavailable" });
  }
}
