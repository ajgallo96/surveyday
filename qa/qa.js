/* Surveyday QA tools: admin accounts only. The builder imports this file only after the server says the signed-in
   account is an admin, so customers never download it and nothing here runs for them.

   window.__qa
     getState()                  the saved plan (answers and attachments) as stored in this browser
     getReadiness()              the one readiness model: progress, needed and worth-fixing items, per-step counts
     runChecks(opts)             every invariant below; returns {ok, lines, text, perf, json}; also shown in the QA panel
     snapshot() / diff(a, b)     the saved state now, and what changed between two snapshots
     loadScenario(id)            a fresh TEST project filled through the app's own answer, upload and import functions
     useFixture(slot, name)      one fixture file through a slot's normal upload (and import or read) path
     fixtures(), scenarios()     the lists, from /qa/fixtures/index.json and /qa/scenarios/index.json
     ai                          {mode, set(mode), misses, recorded, download()}: Replay / Live / Record for test projects

   Test projects: TEST badge, never enrolled in reminders or emailed (the server refuses; the call is logged here),
   not counted toward project limits or the admin contact list. They open through exactly the same code as real ones;
   the only difference is that their AI calls go through Replay unless Live is chosen. */
(() => {
  if (window.__qa || window.frameElement || /[?&]qaframe=1/.test(location.search)) return;
  const A = () => window.APP, T = () => window.ATT, PM = () => window.ATT && window.ATT.PM, ACC = () => window.SDACCT;
  const KEY = "cemp-builder-v2", KA = KEY + "-att", NAVKEYS = ["_seen", "_reached", "_scroll", "_lastScr", "_ui", "_tips", "_open"];
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const until = async (fn, ms = 15000, step = 120) => { const t0 = Date.now(); for (; ;) { let v; try { v = fn() } catch (e) { v = false } if (v) return v; if (Date.now() - t0 > ms) return false; await sleep(step) } };
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const today = () => new Date().toISOString().slice(0, 10);
  const addDays = (iso, n) => { const t = new Date(iso + "T12:00:00"); t.setDate(t.getDate() + n); return t.toISOString().slice(0, 10) };
  const fd = iso => { if (!/^\d{4}-\d{2}-\d{2}/.test(String(iso || ""))) return String(iso || ""); const t = new Date(String(iso).slice(0, 10) + "T12:00:00"); return t.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }) };
  const has = v => v !== undefined && v !== null && String(v).trim() !== "";
  const isTest = () => !!(ACC() && ACC().isTest && ACC().isTest());
  const LOG = { mail: [], ai: [], load: null };
  const lsGet = k => { try { return localStorage.getItem(k) } catch (e) { return null } };

  /* ---------------------------------------------------------------- fixtures, scenarios, truth */
  const J = {};
  const getJSON = async p => { if (J[p]) return J[p]; const r = await fetch(p, { cache: "no-store" }); if (!r.ok) throw new Error(p + ": HTTP " + r.status); return (J[p] = await r.json()) };
  const fixtures = () => getJSON("/qa/fixtures/index.json");
  const scenarios = () => getJSON("/qa/scenarios/index.json");
  const truthOf = async name => { const t = JSON.parse(JSON.stringify(await getJSON("/qa/fixtures/" + name + ".truth.json"))); return tok(JSON.parse(JSON.stringify(t).replace(/\{SOON(_DT_)?\}/g, addDays(today(), 30)))) };
  let ACTIVE = { name: "", at: 0, truth: null };                     // the fixture being read right now (Replay answers from its truth)
  const UPLOADED = [];                                               // [{slot, name, at}] fixtures uploaded since this page opened

  /* ---------------------------------------------------------------- AI: Replay / Live / Record (test projects only) */
  /* Replay always, unless the admin chose a one-time live action ("This uses AI credits"): the next 3 minutes, or one
     scenario re-recording. Nothing keeps a test project on Live. */
  const ssGet = k => { try { return sessionStorage.getItem(k) } catch (e) { return null } }, ssSet = (k, v) => { try { v == null ? sessionStorage.removeItem(k) : sessionStorage.setItem(k, v) } catch (e) { } };
  const CI = () => lsGet("sd-qa-ci") === "1";
  const aiMode = () => CI() ? "replay" : ssGet("sd-qa-rec") ? "record" : (+ssGet("sd-qa-live-until") || 0) > Date.now() ? "live" : "replay";
  let CACHE = null; const REC = {}; const MISS = [];
  const loadCache = async () => {
    if (CACHE) return CACHE; CACHE = {};
    try { Object.assign(CACHE, (await getJSON("/qa/replay/cache.json")).entries || {}) } catch (e) { }
    try { const r = await fetch("/api/admin/?view=replay", { cache: "no-store" }); if (r.ok) Object.assign(CACHE, (await r.json()).entries || {}) } catch (e) { }
    return CACHE;
  };
  const hex = async s => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)))].map(b => b.toString(16).padStart(2, "0")).join("").slice(0, 40);
  /* the same question gives the same key: today's date is taken out, so a recorded answer still matches tomorrow */
  /* every date in the question becomes "<d±N>" (days from today), so a recorded answer still matches on later days:
     test plans keep their dates relative to the day they're loaded */
  const MONS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
  const rel = (y, m, d) => { const t0 = Date.parse(today() + "T12:00:00Z"), t = Date.UTC(+y, +m - 1, +d, 12); return isFinite(t) ? `<d${Math.round((t - t0) / 864e5) >= 0 ? "+" : ""}${Math.round((t - t0) / 864e5)}>` : "" };
  const relDates = s => String(s)
    .replace(/\b(\d{4})-(\d{2})-(\d{2})\b/g, (m, y, mo, d) => rel(y, mo, d) || m)
    .replace(/\b(\d{1,2})\/(\d{1,2})\/(\d{4})\b/g, (m, mo, d, y) => rel(y, mo, d) || m)
    .replace(/\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{1,2}),? (\d{4})\b/g, (m, mo, d, y) => rel(y, MONS.indexOf(mo.toLowerCase()) + 1, d) || m)
    .replace(/\b(19|20)\d{2}\b/g, "<yr>");
  /* the reviewer's answer is keyed by the section and its answers only: the surrounding context (which checks pass, which
     files are attached) can differ by a few milliseconds of loading between runs, and mustn't make a recording miss */
  const keyOf = async (task, bodyText) => { let t = bodyText; if (task === "review") { try { const b = JSON.parse(bodyText); t = JSON.stringify({ v: 2, section: b.section, items: b.items }) } catch (e) { } } return task + ":" + await hex(relDates(t)) };
  const seedFor = async (task, body) => {
    if (!ACTIVE.name || Date.now() - ACTIVE.at > 90000 || !ACTIVE.truth || !ACTIVE.truth.seed || !ACTIVE.truth.seed[task]) return null;
    let ans = JSON.parse(JSON.stringify(ACTIVE.truth.seed[task]));
    if (task === "planread") {                                       // truth rooms are in the original picture's pixels
      const F = PM().S().floors, f = F.find(x => x.id === PM().E.reading) || F[F.length - 1], c = (f && f.T && f.T.crop) || { x: 0, y: 0 };
      ans.json.rooms = ans.json.rooms.map(r => ({ name: r.name, x: (r.x - c.x) / f.iw, y: (r.y - c.y) / f.ih }));
    }
    return ans;
  };
  const AIPATH = /\/api\/(ai|floor-ai|outline)\/?(\?|$)/;
  const F0 = window.fetch;
  /* map services in test projects: the same answer every time (routing, geocoding, map data), so a test plan's text,
     and the reviewer's recorded answers about it, are identical in CI, in Replay and in a live recording */
  const NETLOG = [];
  const hsh = t => { let h = 2166136261; for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619) } return h >>> 0 };
  const json = (j, st = 200) => new Response(JSON.stringify(j), { status: st, headers: { "content-type": "application/json" } });
  /* map services in test projects: the same answers every run, but each address gets its own point and each
     destination its own roads, so a route to Boynton Beach never reads like one across town */
  const GEO = { "1200 seagrape way": [-80.0912, 26.7468, "Seagrape Way"], "4500 okeechobee blvd": [-80.1335, 26.7085, "Okeechobee Blvd"], "2240 w woolbright rd": [-80.0921, 26.5262, "Woolbright Rd"] };
  const ZIPC = { "33401": [-80.058, 26.713], "33403": [-80.073, 26.806], "33404": [-80.067, 26.782], "33405": [-80.058, 26.669], "33407": [-80.073, 26.749], "33409": [-80.094, 26.711], "33410": [-80.088, 26.84], "33411": [-80.2, 26.718], "33412": [-80.23, 26.81], "33413": [-80.16, 26.665], "33415": [-80.125, 26.66], "33417": [-80.124, 26.718], "33418": [-80.12, 26.85], "33426": [-80.09, 26.53], "33435": [-80.06, 26.52], "33436": [-80.105, 26.52], "33458": [-80.11, 26.93], "33460": [-80.06, 26.62], "33461": [-80.09, 26.62], "33463": [-80.125, 26.6], "33480": [-80.04, 26.7], "33483": [-80.07, 26.46], "33484": [-80.13, 26.46] };
  const STREET = new Map();
  function netReplay(url, o) {
    if (/findAddressCandidates/.test(url)) {
      if (!/[?&]SingleLine=/i.test(url)) return json({ candidates: [] });
      const q = decodeURIComponent((url.match(/[?&](?:SingleLine|singleLine)=([^&]*)/) || [, ""])[1]).replace(/\+/g, " "), zip = (q.match(/\b(\d{5})\b/) || [, "33409"])[1], city = ((q.split(",")[1] || "West Palm Beach").trim()), h = hsh(q.toLowerCase());
      const st0 = q.split(",")[0].trim(), known = GEO[st0.toLowerCase()], c = ZIPC[zip] || [-80.1, 26.7];
      const lon = known ? known[0] : +(c[0] + ((h % 200) - 100) / 10000).toFixed(5), lat = known ? known[1] : +(c[1] + (((h >> 8) % 200) - 100) / 10000).toFixed(5);
      STREET.set(lon.toFixed(4) + "," + lat.toFixed(4), known ? known[2] : st0.replace(/^\d+\s+/, ""));
      NETLOG.push("geocode " + q); return json({ candidates: [{ address: q, score: 100, location: { x: lon, y: lat }, attributes: { Postal: zip, City: city, StAddr: st0 } }] });
    }
    if (/router\.project-osrm\.org\/route/.test(url)) {
      const pts = (url.match(/driving\/([^?]+)/) || [, ""])[1].split(";").map(p => p.split(",").map(Number)), a = pts[0], b = pts[pts.length - 1];
      const nm = p => STREET.get(p[0].toFixed(4) + "," + p[1].toFixed(4)) || "the access road";
      const line = Math.hypot((b[0] - a[0]) * 69.17 * Math.cos(b[1] * Math.PI / 180), (b[1] - a[1]) * 69.05), south = b[1] < a[1], west = b[0] < a[0] - 0.02;
      const far = line > 8, main = far ? (south ? "I-95 S" : "I-95 N") : west ? "Okeechobee Blvd" : south ? "Dixie Hwy" : "Military Trail", other = far ? (south ? "Military Trail" : "Florida's Turnpike") : west ? "Belvedere Rd" : "Australian Ave";
      const mk = (k, via) => {
        const m = Math.max(1, line * k), steps = via.map((n2, i) => ({ name: n2, ref: "", distance: m * 1609.34 / via.length, duration: m * 90 / via.length, maneuver: { type: i ? "turn" : "depart", modifier: i ? (i % 2 ? "left" : "right") : "", bearing_after: 180 } }));
        steps.push({ name: "", ref: "", distance: 0, duration: 0, maneuver: { type: "arrive", modifier: "right" } });
        const off = k > 1.35 ? 0.02 : -0.006, mid = [(a[0] + b[0]) / 2 + off, (a[1] + b[1]) / 2];
        return { distance: m * 1609.34, duration: m * 90, geometry: { coordinates: [a, [a[0] + off / 2, a[1] + (b[1] - a[1]) * 0.25], mid, [b[0] + off / 2, a[1] + (b[1] - a[1]) * 0.75], b] }, legs: [{ steps }] };
      };
      NETLOG.push("route " + pts.length + " points"); return json({ code: "Ok", routes: [mk(1.3, [nm(a), main, nm(b)]), mk(1.5, [nm(a), other, nm(b)])] });
    }
    if (/overpass|interpreter/.test(url)) { NETLOG.push("map data"); return json({ elements: [] }) }
    /* the other public map services (FEMA flood, county layers, elevation): answered "unavailable" at once, as in CI, so a
       test project never waits on a slow public server and never has its typed answers replaced */
    if (/hazards\.fema\.gov|open-meteo\.com|arcgis\.com\/.*\/(FeatureServer|MapServer)\/\d+\/query|arcgis\/rest\/services\/.*\/query/.test(url)) { NETLOG.push("map service (unavailable in test projects)"); return Promise.resolve(new Response("{}", { status: 503, headers: { "content-type": "application/json" } })) }
    if (/\/api\/ahca\//.test(url)) { NETLOG.push("ahca"); return json({ found: false, results: [] }) }
    return null;
  }
  window.fetch = async function (u, o) {
    const url = String(u && u.url || u);
    if (isTest() && /arcgis\.com|router\.project-osrm\.org|overpass|\/interpreter|\/api\/ahca\/|hazards\.fema\.gov|open-meteo\.com/.test(url)) { const r = netReplay(url, o); if (r) return r }
    /* reminders from a test project: the server never enrolls or emails it; keep a record of what would have gone out */
    if (/\/api\/remind\/?/.test(url) && o && o.method === "POST" && isTest()) {
      const r = await F0.apply(this, arguments); try { const j = await r.clone().json(); let b = {}; try { b = JSON.parse(o.body) } catch (e) { } LOG.mail.push({ at: new Date().toISOString(), action: b.action || "", to: j.wouldSend || "", test: !!j.test }); paintSoon() } catch (e) { } return r;
    }
    /* "Simulate AI outage" (test projects only): every AI call fails the way a billing error does */
    if (AIPATH.test(url) && isTest() && sessionStorage.getItem("sd-qa-outage") === "1") { LOG.ai.push({ task: "outage", status: 502, ms: 0 }); return json({ error: "AI service error; try again.", kind: "billing", upstream: "400 invalid_request_error: (simulated) Your credit balance is too low to access the Anthropic API." }, 502) }
    if (!AIPATH.test(url) || !isTest() || !o || o.method !== "POST") return F0.apply(this, arguments);
    const mode = aiMode(), bodyText = String(o.body || ""); let task = url.match(AIPATH)[1]; try { const b = JSON.parse(bodyText); if (b.task) task = b.task } catch (e) { }
    const key = await keyOf(task, bodyText), t0 = Date.now();
    const answer = (status, j) => new Response(JSON.stringify(j), { status, headers: { "content-type": "application/json" } });
    if (mode === "replay") {
      await loadCache();
      const seed = await seedFor(task, bodyText);
      const hit = CACHE[key] || seed;
      LOG.ai.push({ task, key, mode, hit: !!hit, src: CACHE[key] ? "recorded" : seed ? "fixture truth" : "", fixture: seed ? ACTIVE.name : "", ms: 0 });
      if (hit) return answer(200, hit);
      MISS.push({ task, key }); return answer(404, { error: "Replay: this AI answer isn't recorded yet. Switch AI to Live (or Record) once to record it." });
    }
    const r = await F0.apply(this, arguments), ms = Date.now() - t0;
    LOG.ai.push({ task, key, mode, hit: r.ok, src: "live", ms, status: r.status });
    if (mode === "record" && r.ok) { try { REC[key] = await r.clone().json(); queuePush() } catch (e) { } }
    return r;
  };
  let pushT = 0; const queuePush = () => { clearTimeout(pushT); pushT = setTimeout(async () => { const E = { ...REC }; try { await F0("/api/admin/", { method: "POST", headers: { "content-type": "application/json", "x-surveyday": "1" }, body: JSON.stringify({ action: "replay-put", entries: E }) }) } catch (e) { } }, 1500) };
  const downloadCache = async () => {
    await loadCache(); const all = { ...CACHE, ...REC };
    const blob = new Blob([JSON.stringify({ note: "Recorded AI answers for test projects. Commit as qa/replay/cache.json.", recorded: new Date().toISOString(), entries: all }, null, 1)], { type: "application/json" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "cache.json"; a.click();
  };

  /* ---------------------------------------------------------------- uploads through the normal inputs */
  /* a date printed as {SOON_DT_} becomes 30 days from today (same length, so the PDF stays valid) */
  /* dates printed as 10-character tokens: {SOON_DT_} = 30 days ahead, {DM120___} = 120 days ago, {DP045___} = 45 days ahead */
  const soonFill = async b => { const u = new Uint8Array(await b.arrayBuffer()), mmdd = iso => { const t = new Date(iso + "T12:00:00"); return `${String(t.getMonth() + 1).padStart(2, "0")}/${String(t.getDate()).padStart(2, "0")}/${t.getFullYear()}` };
    let hit = false; for (let i = 0; i <= u.length - 10; i++) { if (u[i] !== 123 || u[i + 9] !== 125) continue; const tk = String.fromCharCode(...u.slice(i, i + 10)); let iso = "";
      if (tk === "{SOON_DT_}") iso = addDays(today(), 30); else { const m = tk.match(/^\{D([MP])(\d{3})_+\}$/); if (m) iso = addDays(today(), (m[1] === "M" ? -1 : 1) * +m[2]) }
      if (iso) { u.set(new TextEncoder().encode(mmdd(iso)), i); hit = true } } return hit ? new Blob([u], { type: b.type }) : b };
  const fileOf = async name => { const r = await F0("/qa/fixtures/" + name, { cache: "no-store" }); if (!r.ok) throw new Error("No fixture " + name); const b = await soonFill(await r.blob()); return new File([b], name, { type: /\.pdf$/i.test(name) ? "application/pdf" : /\.png$/i.test(name) ? "image/png" : /\.jpe?g$/i.test(name) ? "image/jpeg" : b.type || "application/octet-stream" }) };
  const putFiles = (input, files) => { const dt = new DataTransfer(); files.forEach(f => dt.items.add(f)); input.files = dt.files; input.dispatchEvent(new Event("change", { bubbles: true })) };
  const inputFor = async slot => {
    if (slot === "renewal") { A().go("start"); await sleep(300); return document.querySelector("#impFile2") || document.querySelector("#renFile") }
    if (slot === "floor") { A().go("floor"); await sleep(400); return document.querySelector('#v-floor input[data-pmfile="plan"]:not([capture])') }
    A().go("submit"); await sleep(500);
    /* the fire plan and EECP cards ask "upload or type" first: choose upload, as a person would */
    const pk = /^fire/.test(slot) ? "fire" : /^eecp/.test(slot) ? "eecp" : ""; if (pk && !document.querySelector(`input[data-myfile="x_${pk}"]`)) { const b = document.querySelector(`[data-ppath="${pk}|upload"]`); if (b) { b.click(); await sleep(500) } }
    return document.querySelector(`input[data-myfile="${slot}"]`) || [...document.querySelectorAll("input[data-myfile]")].find(i => CANON(i.dataset.myfile) === slot) || null;
  };
  async function useFixture(slot, name, input) {
    const truth = await truthOf(name).catch(() => null);
    ACTIVE = { name, at: Date.now(), truth }; UPLOADED.push({ slot, name, at: Date.now() });
    await until(() => !document.querySelector(".spin,.pcbusy,.pmbusy"), 30000, 150);
    let el = input || await inputFor(slot); if (!el) throw new Error(`No upload box for “${slot}” on this screen.`);
    const n0 = slot === "floor" ? PM().S().floors.length : 0, file = await fileOf(name), mf = el.dataset.myfile;
    /* the page may have redrawn the box since it was found: use the one that's on the page now */
    if (mf && !el.isConnected) el = document.querySelector(`input[data-myfile="${mf}"]`) || el;
    putFiles(el, [file]);
    if (mf) { if (!await until(() => ((A().d.myFiles || {})[mf] || []).some(x => x.name === name), 4000, 100)) { const e2 = document.querySelector(`input[data-myfile="${mf}"]`); if (e2) putFiles(e2, [file]); await until(() => ((A().d.myFiles || {})[mf] || []).some(x => x.name === name), 6000, 100) } }
    if (slot === "renewal") {
      await until(() => document.querySelector('#v-start [data-imp="apply"]'), 60000);
      const b = document.querySelector('#v-start [data-imp="apply"]'); if (b) { b.click(); await sleep(1500) }
      return { ok: !!b, why: b ? "" : ((document.querySelector("#v-start") || {}).innerText || "").slice(0, 200) };
    }
    if (slot === "floor") {
      await until(() => PM().S().floors.length > n0 && !document.querySelector("#v-floor .pmbusy"), 60000);
      const f = PM().S().floors[PM().S().floors.length - 1];
      await until(() => (f.rooms || []).length > 0 || !PM().E.reading, 15000); await sleep(400);
      return { ok: true, floor: PM().S().floors.length - 1 };
    }
    await until(() => !document.querySelector(".pcbusy,.rdbusy,[aria-busy=true]"), 20000); await sleep(800);
    return { ok: true };
  }

  /* extraction accuracy: what the plan holds now against a fixture's truth */
  const vendBy = role => (A().d.vend || []).find(v => new RegExp(role, "i").test(v.role || ""));
  const valueOf = k => {
    const d = A().d, m = k.match(/^(pharmacy|fuel|food|generator|oxygen)(Signed|Exp)$/);
    if (m) { const v = vendBy({ pharmacy: "pharmacy", fuel: "fuel", food: "food", generator: "generator", oxygen: "oxygen" }[m[1]]); return v ? (m[2] === "Signed" ? v.date : v.exp) || "" : "" }
    if (k === "transDate" || k === "transExp" || k === "transName") { const v = d[k]; if (v) return v; const t = vendBy("transport"); return t ? (k === "transDate" ? t.date : k === "transExp" ? t.exp : t.org) || "" : "" }
    return d[k] ?? "";
  };
  async function accuracy(names) {
    const out = [];
    for (const n of names || [...new Set(UPLOADED.map(u => u.name))]) {
      const t = await truthOf(n).catch(() => null); if (!t || !t.expect) continue;
      for (const [k, want] of Object.entries(t.expect)) { const got = valueOf(k); const ok = String(got).trim().toLowerCase() === String(want).trim().toLowerCase(); out.push({ fixture: n, k, label: (t.labels || {})[k] || k, want: String(want), got: String(got ?? ""), ok }) }
    }
    return out;
  }

  /* ---------------------------------------------------------------- floor plan marking through the plan's own taps */
  const tapPlan = async (x, y) => {
    const sv = document.querySelector("#pmSvg"); if (!sv) return false; sv.scrollIntoView({ block: "center" }); await sleep(60);
    const q = new DOMPoint(x, y).matrixTransform(sv.getScreenCTM()), opt = { bubbles: true, cancelable: true, clientX: q.x, clientY: q.y, button: 0, pointerId: 1, pointerType: "mouse", isPrimary: true };
    const tgt = document.elementFromPoint(q.x, q.y); const el = tgt && sv.contains(tgt) ? tgt : sv;
    el.dispatchEvent(new PointerEvent("pointerdown", opt)); window.dispatchEvent(new PointerEvent("pointerup", opt)); el.dispatchEvent(new MouseEvent("click", opt)); await sleep(160); return true;
  };
  const clickSel = async (sel, ms = 400) => { const b = document.querySelector(sel); if (!b) return false; b.click(); await sleep(ms); return true };
  async function markFloor(fi, spec) {
    const truth = await truthOf(spec.fixture); const P = truth.plan; if (!P) return { ok: false, why: "no plan truth" };
    if (location.hash !== "#markup") { A().go("markup"); await until(() => document.querySelector("#pmSvg"), 5000, 100); await sleep(200) }
    await clickSel(`[data-pmfloor="${fi}"]`, 350);
    const f = PM().S().floors[fi], c = (f.T && f.T.crop) || { x: 0, y: 0 };
    if (spec.exits === "truth") { await clickSel('[data-pmtool="exits"]', 300); for (const e of P.exits) await tapPlan(e.x - c.x, e.y - c.y) }
    if (spec.routes === "auto") {
      await sleep(600); await clickSel('[data-pmtool="routes"]', 400);
      if (await clickSel('[data-pmk="autor"]', 200)) { await until(() => document.querySelector('[data-pmk="autook"]'), 6000, 150); await clickSel('[data-pmk="autook"]', 400) }
    }
    return { ok: true, exits: (f.exits || []).length, routes: (f.routes || []).length, zones: (f.zones || []).length };
  }

  /* ---------------------------------------------------------------- scenarios */
  async function loadScenario(id) {
    const s = await getJSON(`/qa/scenarios/${id}.json`);
    if (!ACC() || !ACC().admin) throw new Error("Admins only.");
    sessionStorage.setItem("sd-qa-t0", String(Date.now()));
    const r = await ACC().newTest(`${id} · ${s.title}`.slice(0, 80), id, { scenario: id });
    if (r && r.error) throw new Error(r.error);
    return { started: id };                                          // the page reloads into the new test project
  }
  /* "{d-80}" in a scenario is a date 80 days before the day it loads (so agreements stay current) */
  const tok = v => typeof v === "string" ? v.replace(/\{d([+-]\d+)\}/g, (m, n) => addDays(today(), +n)) : Array.isArray(v) ? v.map(tok) : v && typeof v === "object" ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, tok(x)])) : v;
  async function fillScenario(id) {
    const s = tok(JSON.parse(JSON.stringify(await getJSON(`/qa/scenarios/${id}.json`)))), t0 = +sessionStorage.getItem("sd-qa-t0") || Date.now(), steps = [];
    const step = (what, x) => { steps.push({ what, ms: Date.now() - t0, ...(x || {}) }); say(`${id}: ${what}…`) };
    await until(() => A() && A().d && T() && PM(), 20000);
    if (s.builtin) {
      step("built-in sample"); window.SDTEST.load(s.builtin);
      await until(() => !A().looking, 20000); await sleep(1500);
    } else {
      const base = s.base ? tok((await getJSON(`/qa/scenarios/${s.base}.json`)).answers) : {};
      const ans = { ...base, ...(s.answers || {}) }; for (const k of Object.keys(ans)) if (ans[k] === null) delete ans[k];
      const ROWS = new Set(["team", "vend", "tveh", "ll", "ex", "dev", "changes"]);
      const first = ["mode", "started", "ack", "introSeen"];
      for (const k of first) if (k in ans || k === "introSeen") A().answer(k, k === "introSeen" ? true : ans[k]);
      if (s.renewal) { step("bringing in last year's plan", { fixture: s.renewal }); const r = await useFixture("renewal", s.renewal); steps[steps.length - 1].ok = r.ok }
      step("answers");
      const blank = k => { const v = A().d[k]; return v === undefined || v === null || v === "" || (Array.isArray(v) && !v.filter(x => x && Object.values(x).some(Boolean)).length) };
      for (const [k, v] of Object.entries(ans)) {
        if (first.includes(k)) continue; if (s.fillBlanksOnly && !blank(k)) continue;
        if (s.fillExclude && s.fillExclude.some(re => new RegExp(re).test(k))) continue;
        if (ROWS.has(k) || Array.isArray(v)) A().rows(k, v); else if (v && typeof v === "object") { A().d[k] = JSON.parse(JSON.stringify(v)); A().save() } else A().answer(k, typeof v === "number" ? String(v) : v);
      }
      for (const [k, v] of Object.entries(s.rows || {})) { if (s.fillExclude && s.fillExclude.some(re => new RegExp(re).test(k))) continue; if (s.fillBlanksOnly && !blank(k)) continue; A().rows(k, v) }
      for (const k of Object.keys(s.answers || {})) if (s.answers[k] === null && A().d[k] !== undefined) A().answer(k, "");
      for (const u of s.uploads || []) { step("upload " + u.fixture); await useFixture(u.slot, u.fixture) }
      /* "*": every file slot that got no upload is marked "I'll attach it in the county portal" (the person's own choice in the app) */
      for (const sl of s.attachLater || []) { const dd = A().d; dd.upSkip = dd.upSkip || {}; if (sl === "*") { const MF = dd.myFiles || {}, not = (s.attachLater || []).filter(x => x[0] === "!").map(x => x.slice(1)); for (const [id] of A().myUploads()) if (!(MF[id] || []).length && !not.includes(id)) dd.upSkip[id] = 1 } else if (sl[0] !== "!") dd.upSkip[sl] = 1; A().save() }
      if (s.routes) { step("routes to the receiving facilities"); await T().buildRoutes() }
      if (s.locmap) { step("location map pins"); await T().placePins() }
      if (s.floors === "skip") {
        step("floor plan: Skip for now");
        const L = A().qa.screens(), fi = L.findIndex(x => x.k === "floor"); if (fi >= 0) { window.guideGo(L[fi].gi); await sleep(300); A().go("floor"); await sleep(500) }
        await clickSel('#gbar [data-skip="1"]', 700);
      } else if (Array.isArray(s.floors)) {
        PM().E.noAuto = 0;
        for (let i = 0; i < s.floors.length; i++) { step("floor plan " + (i + 1), { fixture: s.floors[i].fixture }); await useFixture("floor", s.floors[i].fixture) }
        for (let i = 0; i < s.floors.length; i++) { step("marking floor " + (i + 1)); const r = await markFloor(i, s.floors[i]); Object.assign(steps[steps.length - 1], r) }
      }
    }
    step("waiting for documents to finish reading");
    let last = "", same = 0; await until(() => { const k = JSON.stringify(A().checks().filter(c => !c.ok && !c.na).map(c => c.k)) + window.planProgress().pct; if (k === last && !document.querySelector(".pcbusy,.pmbusy") && !A().looking) same++; else { same = 0; last = k } return same >= 5 }, 45000, 300);
    A().go("home"); await sleep(400); A().save();
    await until(() => { const st = ACC().status(); return !st.syncing }, 15000);
    LOG.load = { id, ms: Date.now() - t0, steps, at: new Date().toISOString(), mode: aiMode() };
    try { sessionStorage.setItem("sd-qa-last", JSON.stringify(LOG.load)) } catch (e) { }
    say(`${id} loaded in ${(LOG.load.ms / 1000).toFixed(1)} s. Running checks…`);
    const rep = await runChecks({ scenario: id });
    if (ssGet("sd-qa-rec")) { ssSet("sd-qa-rec", null); say(`${id} recorded: ${Object.keys(REC).length} answers kept for Replay. Download the replay file to commit it.`) }
    return { load: LOG.load, report: rep };
  }

  /* ---------------------------------------------------------------- state */
  const getState = () => { let main = null, att = null; try { main = JSON.parse(lsGet(KEY) || "null") } catch (e) { } try { att = JSON.parse(lsGet(KA) || "null") } catch (e) { } return { main, att } };
  const flat = (o, p = "", out = {}) => { if (o && typeof o === "object") { const ks = Array.isArray(o) ? o.map((_, i) => i) : Object.keys(o); if (!ks.length) out[p] = Array.isArray(o) ? "[]" : "{}"; for (const k of ks) flat(o[k], p + (Array.isArray(o) ? `[${k}]` : "." + k), out) } else out[p] = o; return out };
  const snapshot = () => { const s = getState(); if (s.main && s.main.d) for (const k of NAVKEYS) delete s.main.d[k]; return flat(s) };
  const diff = (a, b) => { const out = []; for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) if (JSON.stringify(a[k]) !== JSON.stringify(b[k])) out.push({ path: k, a: a[k], b: b[k] }); return out };

  /* ---------------------------------------------------------------- the readiness model, from the app itself */
  const open = () => A().checks().filter(c => !c.ok && !c.na);
  function getReadiness() {
    /* ONE COUNT: the same list Review & send shows (plan items, documents, files and the reviewer's needed findings) */
    const P = window.planProgress(), C = open(), SM = A().sendModel ? A().sendModel() : null, needed = C.filter(c => c.lvl === "stop"), worth = C.filter(c => c.lvl === "fix");
    const scr = A().qa.screens(), steps = {};
    scr.forEach((s, i) => { if (A().qa.skip(i)) return; (steps[s.gi] = steps[s.gi] || { screens: 0, done: 0 }).screens++; if (window.screenDone(i)) steps[s.gi].done++ });
    const byStep = {}; for (const c of needed) { const g = A().stepOfKey(c.k); (byStep[g] = byStep[g] || []).push(c.t) }
    const NL = SM ? SM.needList : needed.map(c => ({ go: c.k, t: c.t, id: c.cite, cls: c.cls })), WL = SM ? SM.worthList : worth.map(c => ({ go: c.k, t: c.t }));
    const key = x => x.go || (x.open ? "doc:" + x.open : "");
    return { pct: P.pct, parts: P.parts, needed: NL.length, worth: WL.length, neededItems: NL.map(x => ({ k: key(x), t: x.t, step: A().stepOfKey(key(x)), cite: x.id || "", cls: x.cls || "" })), worthItems: WL.map(x => ({ k: key(x), t: x.t, cite: x.cite || "" })), steps, neededByStep: byStep, planNeeded: needed.length };
  }

  /* ---------------------------------------------------------------- Run checks */
  const planText = () => {
    const out = []; const ids = (T().docIds && T().docIds()) || [];
    const txt = h => { const b = document.createElement("div"); b.innerHTML = String(h || "").replace(/<\/?([a-z0-9]+)\b[^>]*>/gi, (m, t) => /^(b|i|em|strong|a|u|sup|sub)$/i.test(t) ? m : /^(br|p|div|li|h\d|tr|ul|ol|table|section|header|footer|figure|figcaption)$/i.test(t) ? m + "\n" : m + " "); return (b.textContent || "").replace(/[ \t]+/g, " ").replace(/\n\s*\n+/g, "\n").trim() };
    for (const id of ids) { const h = T().docHTML ? T().docHTML(id) : ""; const t = h ? txt(h) : T().docText(id); if (t) out.push({ src: "document " + id, text: t, html: h }) }
    /* the county portal answers: only the answers are ours (the questions are the county's wording) */
    try { const a = A().answers(); const L = (Array.isArray(a) ? a : Object.values(a || {})).flatMap(x => Array.isArray(x) && Array.isArray(x[1]) ? x[1] : [x]); out.push({ src: "Answers for the county portal", text: L.map(x => Array.isArray(x) ? (x.length >= 3 ? String(x[2]) : String(x[x.length - 1])) : typeof x === "object" ? String(x.a || "") : String(x)).join("\n"), list: L }) } catch (e) { }
    return out;
  };
  const ACR = /^(EXIT|EXITS|AHCA|ALF|CEMP|EECP|HFRS|FEMA|NOAA|FPL|EOC|ESF|AED|CPR|ADA|USA|FL|LLC|INC|PBC|EMS|CMS|ECC|LNS|LMH|II|III|IV|PDF|SOP|SOPS|ID|RN|LPN|CNA|ICS|NIMS|HVAC|GPS|TV|AM|FM|ZIP|NE|NW|SE|SW|US|SR|CR|ER|EMSYSTEMS|SAMPLE|TEST|DATA|ATS|LP|KW)$/;
  function textScan(add, done) {
    const T0 = planText(), hits = {};
    const PAT = [["[needs", /\[needs/i], ["[add", /\[add\b/i], ["None within", /None within/], ["standalone None/NA/TBD", /(^|[:\n]\s*)(None|NA|N\/A|TBD)\.?\s*($|\n)/], ["undefined", /\bundefined\b/], ["null", /\bnull\b/], ["NaN", /\bNaN\b/], ["Invalid Date", /Invalid Date/], ["“..”", /[^.]\.\.(?!\.)/], ["“(s)”", /\w\(s\)/], ["“a 8 / a 11 / a 18”", /\ba (8|11|18|80|8\d)\b/]];
    const ansItems = T0.find(x => x.list) ? T0.find(x => x.list).list.filter(x => Array.isArray(x) && x.length >= 3) : [];
    for (const [name, re] of PAT) {
      let where = T0.filter(x => !x.list && re.test(x.text)).map(x => { const m = x.text.match(re), i = m.index; return x.src + ": “…" + x.text.slice(Math.max(0, i - 40), i + 40).replace(/\s+/g, " ") + "…”" });
      /* the portal answers one by one: "None" is a real answer to a few questions (specialty license, changes) */
      where = where.concat(ansItems.filter(x => re.test(String(x[2])) && !(name.startsWith("standalone") && /specialty|special|modification|change|other|additional/i.test(String(x[1])))).map(x => `${x[0]} ${String(x[1]).slice(0, 40)}: “${String(x[2]).slice(0, 70).replace(/\s+/g, " ")}”`));
      const placeholder = /^\[(needs|add)/.test(name);
      add("Plan text", !where.length, `no ${name}${placeholder && !done ? " (placeholders are expected while items are still needed)" : ""}`, where.slice(0, 4).join(" | "), where.length && placeholder && !done ? "info" : undefined)
    }
    /* a list that names the same item twice (bullets in the documents, sentences in an answer) */
    const rep = []; for (const x of T0) {
      if (x.html) { const b = document.createElement("div"); b.innerHTML = x.html; for (const ul of b.querySelectorAll("ul,ol")) { const it = [...ul.children].map(li => li.textContent.replace(/\s+/g, " ").trim()).filter(Boolean); it.forEach((t, i) => { if (it.indexOf(t) !== i) rep.push(x.src + ": “" + t.slice(0, 60) + "”") }) } }
      else for (const ln of x.text.split("\n")) { const S2 = ln.split(/(?<=[.;])\s+/).map(s => s.trim()).filter(s => s.length > 25); S2.forEach((t, i) => { if (S2.indexOf(t) !== i) rep.push(x.src + ": “" + t.slice(0, 60) + "”") }) } }
    add("Plan text", !rep.length, "no repeated list items", rep.slice(0, 4).join(" | "));
    const ansL = (T0.find(x => x.list) || {}).list || [], nums = ansL.map(x => Array.isArray(x) ? x[0] : x && x.n).filter(n => /^\d+(\.\d+)*$/.test(String(n || ""))), dup = nums.filter((n, i) => nums.indexOf(n) !== i);
    add("Plan text", !dup.length, "no duplicate section numbers", [...new Set(dup)].join(", "));
    const camel = []; for (const x of T0) { const m = x.text.match(/\b[a-z]+[A-Z][A-Za-z]*\b/g) || []; for (const w of m) if (!/^(iPad|iPhone|eMail|pH|mL|kW|kWh|mph|mAh|eCEMP|ePortal|myFlorida|mySurveyday|ecPortal|e911|eSign)$/i.test(w)) camel.push(x.src + ": " + w) }
    add("Plan text", !camel.length, "no internal field names (camelCase) showing", [...new Set(camel)].slice(0, 6).join(" | "));
    /* names in capitals inside ordinary sentences (a heading line in capitals is a style, not a name) */
    const caps = []; for (const x of T0) for (const line of x.text.split("\n")) { if (!/[a-z]/.test(line)) continue; const m = line.replace(/^[\s\d.]*[A-Z][A-Z &]+(?=[:(\s]*[A-Z]?[a-z(:])/, "").match(/\b[A-Z]{3,}(?:\s+[A-Z&]{2,}){1,}\b/g) || []; for (const w of m) if (!w.split(/\s+/).every(t => ACR.test(t))) caps.push(x.src + ": " + w) }
    add("Plan text", !caps.length, "no ALL-CAPS names", [...new Set(caps)].slice(0, 6).join(" | "));
    return T0;
  }
  const num = v => { const n = parseFloat(String(v ?? "").replace(/[^\d.]/g, "")); return isFinite(n) ? n : 0 };
  const flagged = re => open().filter(c => re.test(c.t));
  function rules(add, T0) {
    const d = A().d, beds = num(d.beds), recv = d.receive === "Yes" ? num(d.receiveN) : 0, all = T0.map(x => x.text).join("\n");
    const fuel = String(d.fuel || ""), piped = /^Piped/.test(fuel);
    if (fuel && !piped) {
      const need = beds <= 16 ? 48 : 72, has = num(d.fuelHrs), meets = has >= need, f = flagged(/fuel|hours of fuel|generator.*hours/i);
      add("Rules", meets ? !f.some(c => /hour/i.test(c.t)) : f.some(c => /hour/i.test(c.t)), `fuel: ${has} h of ${fuel.toLowerCase()} for ${beds} beds (needs ${need} h) ${meets ? "is not flagged" : "is flagged"}`, f.map(c => c.t).join(" | "));
    } else add("Rules", !flagged(/hours of fuel/i).length, `fuel: ${piped ? "piped natural gas, no on-site hours needed" : "no fuel chosen yet"}`);
    if (beds) {
      const need = 20 * Math.ceil(0.8 * beds), c = String(d.cooled || ""), whole = /entire/i.test(c) || d.genCover === "Entire facility", has = num(c), meets = whole || has >= need, f = flagged(/cool/i);
      add("Rules", meets ? !f.some(c2 => /sq|square|cool/i.test(c2.t) && c2.lvl === "stop") : f.length > 0, `cooled area: ${whole ? "entire facility" : has + " sq ft"} for ${beds} beds (20 net sq ft × 80% of beds = ${need}, Rule 59A-36.025(1)(a)) ${meets ? "is not flagged" : "is flagged"}`, f.map(c2 => c2.t).join(" | "));
    }
    add("Rules", /81\s*°?\s*F/.test(all) && /96 hours/.test(all), "the plan states 81°F and 96 hours");
    if (d.receive === "No") {
      const EV = /evacuees? from (other|another)|additional residents|receive (up to )?\d+ (extra|additional)|receiv\w* (their|the other facility's|each other's) residents/i;
      const NEG = /(not|n't|never|no longer)\s+(\w+\s+){0,2}(receive|accept|take|shelter)\w*\s+$/i, hits = [];
      for (const x of T0) { const re = new RegExp(EV.source, "gi"); let m; while ((m = re.exec(x.text))) { if (NEG.test(x.text.slice(Math.max(0, m.index - 50), m.index))) continue; hits.push(x.src + ": “…" + x.text.slice(Math.max(0, m.index - 30), m.index + 60).replace(/\s+/g, " ") + "…”") } }
      const ev = hits;
      add("Rules", !ev.length, "receiving No: no evacuee wording", ev.join(" | "));
      let areas = []; try { areas = PM().S().floors.flatMap(f => (f.areas || []).map(a => a.kind || a.t || a.name)).filter(a => /additional|extra|evacuee/i.test(String(a))) } catch (e) { }
      add("Rules", !areas.length && !document.querySelector('[data-pmmap="additional"]'), "receiving No: no additional-residents area or map", areas.join(", "));
    }
    const V = (d.tveh || []).filter(v => v && (v.vm || v.seats));
    if (V.length) {
      /* seats from every card; evacuees aren't in the facility's own move; fewer seats than beds asks for trips and time,
         never blocks on the seat count itself (Form 3180-5006, 3.5.3.1 and 3.5.4.1) */
      const seats = V.reduce((t, v) => t + num(v.seats), 0), f = flagged(/trips|per trip/i), done2 = num(d.trips) > 0 && num(d.evacHrs) > 0 && num(d.trips) * seats >= beds;
      add("Rules", seats >= beds || done2 ? !f.length : f.length > 0, `vehicles: ${seats} seats for ${beds} beds${seats < beds ? (done2 ? `, ${num(d.trips)} trips and ${num(d.evacHrs)} hours entered: nothing asked` : ": trips and evacuation time are asked for") : ": no trips needed"}`, f.map(c => c.t).join(" | "));
      add("Rules", !flagged(/^Your vehicles carry|seats? than|not enough seats/i).length, "no item blocks on the seat count alone");
      const VKq = v => /staff|personal/i.test(v.src || "") ? "staff" : /owned by us|facility/i.test(v.src || "") ? "fac" : /contract/i.test(v.src || "") ? "co" : "";
      const SM = window.__sendModel || null, slots = [...document.querySelectorAll("input[data-myfile]")].map(i => i.dataset.myfile), tdoc = SM && SM.notReady.some(t => /transportation agreement/i.test(t)), tslot = slots.some(x => /trans/.test(x));
      const g = flagged(/transportation agreement|transport.*agreement|staff vehicle agreement/i);
      if (V.every(v => VKq(v) === "fac")) add("Rules", !g.length && !tdoc && !tslot, "facility-owned vehicles only: no agreement asked for anywhere (checks, Not ready yet, upload slots)", [g.map(c => c.t).join(" | "), tdoc ? "Not ready yet lists the transport agreement" : "", tslot ? "a transport upload slot" : ""].filter(Boolean).join(" · "));
      for (const v of V.filter(v => VKq(v) === "staff")) { const st = flagged(new RegExp("staff vehicle agreement for " + String(v.owner || "").replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "i")); add("Rules", has(v.sdate) ? !st.some(c => c.lvl === "stop" && /isn't signed|undated/i.test(c.t)) : st.some(c => c.lvl === "stop"), `staff vehicle (${v.owner || "no driver"}): agreement ${has(v.sdate) ? "signed " + fd(v.sdate) + ", not asked for" : "not signed yet, so it's needed"}`, st.map(c => c.t).join(" | ")) }
    }
  }
  function citations(add) {
    const O = open(), noCite = O.filter(c => !c.cite), siteNeeded = O.filter(c => c.lvl === "stop" && c.cls !== "R" && c.cls !== "C");
    add("Citations", !noCite.length, `every open item cites its source (${O.length} open)`, noCite.map(c => c.t).slice(0, 5).join(" | "));
    add("Citations", !siteNeeded.length, "every needed item is a REGULATION or COUNTY requirement (no site recommendation is needed)", siteNeeded.map(c => `${c.t} [${c.cite}]`).slice(0, 5).join(" | "));
    const rec = O.filter(c => c.cls === "S" && !/^Recommended:/.test(c.t)); add("Citations", !rec.length, "site recommendations are worded “Recommended:”", rec.map(c => c.t).slice(0, 4).join(" | "));
    const R = A().d.aiReview, F2 = (R && R.findings || []).filter(f => !f.done && f.level === "stop" && !/^\d+(\.\d+)+$/.test(String(f.n || ""))); add("Citations", !F2.length, "every reviewer finding that's needed names its form item", F2.map(f => f.issue).slice(0, 3).join(" | "));
  }
  function dates(add) {
    /* the app's own rule (Palm Beach County: contracts can't expire within 60 days of the planned submission); an agreement
       with no expiration is taken to last a year from signing */
    const d = A().d, td = today(), sub = /^\d{4}-\d\d-\d\d$/.test(d.submit || "") ? d.submit : td, soon = addDays(sub, 60), L = [];
    const yr1 = s => s ? `${+s.slice(0, 4) + 1}${s.slice(4)}` : "";
    const put = (name, s, e) => { if (s || e) L.push({ name, s: s || "", e: e || "" }) };
    put("Receiving facility 1" + (d.host1 ? ` (${d.host1})` : ""), d.host1Date, d.host1Exp); put("Receiving facility 2" + (d.host2 ? ` (${d.host2})` : ""), d.host2Date, d.host2Exp);
    put("Transportation" + (d.transName ? ` (${d.transName})` : ""), d.transDate, d.transExp);
    for (const v of d.vend || []) if (v && v.org && !/^(electric|power|water|phone|gas) (utility|company)$/i.test(v.role || "")) put(`${v.role || "Vendor"} (${v.org})`, v.date, v.exp);
    for (const v of d.tveh || []) if (v && /staff|personal/i.test(v.src || "") && v.owner) put(`Staff vehicle (${v.owner})`, v.sdate, "");
    for (const x of L) if (!x.e && x.s) { x.e = yr1(x.s); x.assumed = 1 }
    const yr = x => +String(x).slice(0, 4), okY = x => !x || (yr(x) >= 2000 && yr(x) <= +td.slice(0, 4) + 10);
    for (const x of L) {
      const order = !(x.s && x.e) || x.s < x.e, yrs = okY(x.s) && okY(x.e);
      add("Dates", (order || open().some(c => /look reversed or mistyped/i.test(c.t))) && yrs, `${x.name}: ${x.s ? "signed " + fd(x.s) : "no signing date"}${x.e ? ", expires " + fd(x.e) : ""}${order ? "" : " (signed after it expires)"}${yrs ? "" : " (implausible year)"}`);
      if (x.s && x.e && x.e < x.s) { const f = open().filter(c => c.lvl === "stop" && /look reversed or mistyped/i.test(c.t) && c.t.toLowerCase().includes((x.name.match(/\(([^)]+)\)/) || [, ""])[1].toLowerCase().slice(0, 12))); add("Dates", f.length > 0, `${x.name}: signed after it expires, so it's flagged as reversed or mistyped (not "ran out")`, f.map(c => c.t).join(" | ") || "no item found"); continue }
      if (x.e && x.e < td) { const f = open().filter(c => c.lvl === "stop" && /ran out|expired/i.test(c.t) && c.t.toLowerCase().includes((x.name.match(/\(([^)]+)\)/) || [, ""])[1].toLowerCase().slice(0, 12))); add("Dates", f.length > 0 && f.every(c => /ran out on/i.test(c.t)), `${x.name}: ran out ${fd(x.e)}, so it's needed and in the past tense`, f.map(c => c.t).join(" | ") || "no needed item found") }
      else if (x.e && x.e <= soon) { const pbc = /palm beach/i.test(d.county || "Palm Beach"), f = open().filter(c => (pbc ? c.lvl === "stop" && c.cite === "PBC-60" : c.lvl === "fix") && c.t.toLowerCase().includes((x.name.match(/\(([^)]+)\)/) || [, ""])[1].toLowerCase().slice(0, 12))); add("Dates", f.length > 0, `${x.name}: ${x.assumed ? "assumed to expire" : "expires"} ${fd(x.e)}, within 60 days of the planned submission (${fd(sub)}), so it's ${pbc ? "needed, citing the county's 60-day rule" : "recommended"}`, f.map(c => `${c.lvl} ${c.cite}: ${c.t}`).join(" | ") || "no matching item found") }
    }
    /* shared dates are only suspicious when an import may have copied them between rows: dates typed by a person (or the
       sample), or each read from its own line of the document, are what the source says */
    const vsrc = {}; for (const v of d.vend || []) if (v && v.org) vsrc[`${v.role || "Vendor"} (${v.org})`] = v.dsrc || "";
    const fromDoc = x => { const t = vsrc[x.name]; return !!(t && t !== "read by AI") };
    const both = L.filter(x => x.s && x.e), pairs = both.map(x => x.s + "|" + x.e), dupI = both.filter((x, i) => pairs.indexOf(pairs[i]) !== i || pairs.lastIndexOf(pairs[i]) !== i);
    const susp = d.importSum ? dupI.filter(x => !fromDoc(x)) : [];
    add("Dates", !susp.length, "no two agreements share the same signed and expiration dates unless the source says so", [...new Set(susp.map(x => x.name + " " + x.s + "|" + x.e))].join(", "), "warn");
  }
  async function floorChecks(add, sc) {
    let F = []; try { F = PM().S().floors } catch (e) { }
    if (!F.length) { add("Floor plan", true, "no floor plan uploaded (nothing to check)"); return }
    for (let i = 0; i < F.length; i++) {
      const f = F[i], nm = f.name || "Floor " + (i + 1), ex = f.exits || [], Z = f.zones || [], R = f.routes || [];
      add("Floor plan", !ex.some(e => e.inside && !e.stair), `${nm}: exits are on outside walls or stair doors`, ex.filter(e => e.inside && !e.stair).map(e => e.id).join(", "));
      const zx = sc && sc.expected && (sc.expected.zones || []).find(z => z.floor === i);
      if (zx) add("Floor plan", (zx.exact == null || Z.length === zx.exact) && (zx.max == null || Z.length <= zx.max) && Z.length > 0, `${nm}: ${Z.length} zone${Z.length === 1 ? "" : "s"} (expected ${zx.exact != null ? zx.exact : "at most " + zx.max})`, Z.map(z => z.name).join(", "));
      else add("Floor plan", true, `${nm}: ${Z.length} zone${Z.length === 1 ? "" : "s"}`);
      for (const z of Z) {
        const rn = new Set([z.name, ...(z.rooms || []).map(id => ((f.rooms || []).find(r => r.id === id) || {}).name).filter(Boolean)]);
        const rz = R.filter(r => rn.has(r.area) || r.zone === z.id), pri = rz.filter(r => r.kind === "primary" && !r.branch), sec = rz.filter(r => r.kind === "secondary"), reach = (z.exits || []).length;
        add("Floor plan", pri.length > 0, `${nm} · ${z.name}: has a primary route`);
        if (reach >= 2) add("Floor plan", sec.length > 0 && sec.every(s => !pri.some(p => p.exit === s.exit)), `${nm} · ${z.name}: has a secondary route to a different exit`, sec.map(s => s.exit).join(",") + " vs " + pri.map(p => p.exit).join(","));
      }
      const Tp = (() => { try { const k0 = PM().topoKey(f), K = Object.keys(PM()._topo || {}).find(k => k.startsWith(k0)); return K ? PM()._topo[K] : null } catch (e) { return null } })();
      /* a route ends at its exit; when that exit is a stair door in a wall, the last step into the doorway isn't "through" the wall */
      /* the wall map closes doorways to find rooms, so the last stretch into the exit's own doorway (about two feet) isn't counted */
      const trimEnd = P2 => { let left = PM().u(f) * 2.5, Q = P2.slice(); while (Q.length >= 2 && left > 0) { const a = Q[Q.length - 2], b = Q[Q.length - 1], L = Math.hypot(b[0] - a[0], b[1] - a[1]); if (L <= left) { Q.pop(); left -= L; continue } Q[Q.length - 1] = [b[0] - (b[0] - a[0]) / L * left, b[1] - (b[1] - a[1]) / L * left]; left = 0 } return Q };
      try { if (Tp && PM().crosses) { const bad = R.filter(r => { const P2 = trimEnd(r.pts || []); return P2.slice(1).some((q, j) => PM().crosses(Tp, P2[j], q)) }); add("Floor plan", !bad.length, `${nm}: no route goes through a wall`, bad.map(r => r.area + " " + r.kind).join(", ")) } } catch (e) { }
      /* every hall in a zone is on one of the zone's routes, so every room off it is reached (a T-shaped corridor has two) */
      try {
        const RM = new Map((f.rooms || []).map(r => [r.id, r])), u = PM().u(f), regOf = p => Tp && PM().regAt ? PM().regAt(Tp, p, true) : null;
        for (const z of Z) {
          const halls = (z.rooms || []).map(id => RM.get(id)).filter(r => r && /hall|corridor|hallway/i.test(r.name)); if (halls.length < 2) continue;
          const rz = R.filter(r => r.zone === z.id || halls.some(h => h.name === r.area) || r.area === z.name), seen = new Set(), pts = [];
          for (const r of rz) { const P2 = r.pts || []; for (let j = 1; j < P2.length; j++) { const a = P2[j - 1], b = P2[j], L = Math.hypot(b[0] - a[0], b[1] - a[1]); for (let t = 0; t <= L; t += Math.max(2, u / 2)) { const q = [a[0] + (b[0] - a[0]) * t / (L || 1), a[1] + (b[1] - a[1]) * t / (L || 1)]; pts.push(q); const g = regOf(q); if (g != null && g >= 0) seen.add(g) } } }
          const miss = halls.filter(h => { const g = regOf([h.x, h.y]); return g != null && g >= 0 ? !seen.has(g) : !pts.some(q => Math.hypot(q[0] - h.x, q[1] - h.y) < u * 2.5) });
          add("Floor plan", !miss.length, `${nm} · ${z.name}: every hall in the zone is on one of its routes (${halls.length} halls)`, miss.map(h => h.name).join(", ") + (miss.length ? " has no route, so the rooms off it aren't reached" : ""));
        }
      } catch (e) { }
      const meet = (f.pins || []).filter(p => /meet/i.test(p.t));
      if (meet.length) add("Floor plan", i === 0, `${nm}: meeting point is on the ground floor only`);
    }
    try { const n = PM().MAPS_ON().length * F.filter(f => f.img).length, lab = [...document.querySelectorAll("button,a")].map(b => b.textContent).find(t => /Download all/i.test(t)); if (lab) { const m = lab.match(/(\d+)/); add("Floor plan", !m || +m[1] === n, `"Download all" says ${m ? m[1] : "?"} maps; there are ${n}`) } } catch (e) { }
    const outs = PM().outsideExits ? PM().outsideExits() : F.reduce((t, f) => t + (f.exits || []).filter(e => !e.stair && !e.inside).length, 0), fx = num(A().d.fireExits);
    if (A().d.fireExits) add("Floor plan", fx === outs, `fire safety plan exits (${fx}) match the outside exits on the ground floor of the maps (${outs})`, "", fx === outs ? "pass" : "warn");
  }
  function routeChecks(add) {
    const d = A().d, pairs = [["route1", "route2", 1], ["route3", "route4", 2]];
    const len = t => { const m = String(t || "").match(/\((\d+(?:\.\d+)?)\s*mi/); return m ? +m[1] : 0 };
    const roads = t => String(t || "").replace(/\(.*?\)/g, "").split(/→|->|,|\bthen\b|\bto\b/i).map(x => x.replace(/^(north|south|east|west|head|continue|turn left|turn right|left|right)\s+(on|onto)?\s*/i, "").trim()).filter(Boolean);
    for (const [a, b, h] of pairs) {
      if (!d[a] || !d[b]) continue; const ra = roads(d[a]), rb = roads(d[b]); const mid = x => x.slice(1, -1);
      const shared = mid(ra).filter(x => mid(rb).some(y => y.toLowerCase() === x.toLowerCase()));
      add("Routes", !shared.length, `host ${h}: the alternate shares no main road with the primary (start and end streets aside)`, shared.join(", "));
      const la = len(d[a]), lb = len(d[b]); if (la && lb) add("Routes", lb <= 2 * la, `host ${h}: alternate ${lb} mi is no more than twice the primary ${la} mi`);
      const br = [d[a], d[b]].join(" ").match(/\b(bridge|causeway|A1A|Ocean Blvd|Blue Heron|Flagler Memorial|Southern Blvd Bridge)\b/gi);
      add("Routes", !br || open().some(c => /bridge|barrier|causeway|island/i.test(c.t)), `host ${h}: ${br ? "a bridge or barrier-island crossing (" + [...new Set(br)].join(", ") + ") is flagged" : "no bridge or barrier-island crossing"}`);
      const zp = d["host" + h + "Zip"], rt = d._rt || {}; const dest = rt["dest" + h] || rt[h] || null;
      if (zp && dest && dest.zip) add("Routes", dest.zip === zp, `host ${h}: route destination is inside ZIP ${zp}`, dest.zip);
    }
  }
  function lookupChecks(add) {
    const d = A().d, sq = num(d.sqft || d.living || d.livArea), fp = num(d.footprint), beds = num(d.beds), st = num(d.stories);
    if (sq && beds) add("Lookup", sq / beds >= 100 && sq / beds <= 2000, `${Math.round(sq / beds)} sq ft per bed is plausible`);
    if (st) add("Lookup", st >= 1 && st <= 6 && (!fp || !sq || fp * st >= sq * 0.6), `${st} stor${st === 1 ? "y" : "ies"} fits the footprint and living area`);
    if (d.lat && d._lkBlank) add("Lookup", !!d.flood, "flood zone filled after the lookup");
    const R = ["roadN", "roadS", "roadE", "roadW"].map(k => d[k]).filter(Boolean), dupR = R.filter((r, i) => R.indexOf(r) !== i);
    add("Lookup", !dupR.length, "no duplicate road distances", dupR.join(" | "));
    const blanks = ["parcel", "built", "constr", "flood", "zone"].filter(k => d.lat && !d[k]); add("Lookup", true, blanks.length ? "public-record blanks: " + blanks.join(", ") : "no public-record blanks", "", "info");
  }
  async function stability(add) {
    if (!lsGet(KEY)) { add("Stability", true, "nothing saved yet"); return }
    const a = snapshot(), ifr = document.createElement("iframe"); ifr.style.cssText = "position:fixed;left:-4000px;top:0;width:1200px;height:900px;visibility:hidden"; ifr.src = "/cemp/?qaframe=1";
    document.body.appendChild(ifr);
    await until(() => { try { return ifr.contentWindow.APP && ifr.contentWindow.ATT && ifr.contentWindow.document.readyState === "complete" } catch (e) { return false } }, 25000);
    await sleep(2500); try { ifr.contentWindow.APP.go("submit") } catch (e) { } await sleep(4000); const b = snapshot();
    const fr = (() => { try { return (ifr.contentWindow.__sdlog.req || []).filter(r => /\/api\/ai/.test(r.url)).length } catch (e) { return -1 } })(); ifr.remove();
    add("Stability", fr === 0, `opening the project and going to Review & send made ${fr} AI call${fr === 1 ? "" : "s"}`);
    const D = diff(a, b); add("Stability", !D.length, `opening the project again changed ${D.length} saved value${D.length === 1 ? "" : "s"} (aiReview included)`, D.slice(0, 8).map(x => x.path).join(", "));
    return D;
  }
  function network(add, perf) {
    const L = (window.__sdlog && window.__sdlog.req) || [], api = L.filter(r => /\/api\//.test(r.url)), by = {};
    for (const r of api) { const p = r.url.replace(location.origin, "").replace(/\?.*$/, ""); const k = p + " " + r.st; by[k] = (by[k] || 0) + 1 }
    add("Network", true, "API calls since this page opened: " + (Object.entries(by).map(([k, n]) => `${k} ×${n}`).join(", ") || "none"), "", "info");
    const red = api.filter(r => r.m === "POST" && (r.red || (r.st >= 300 && r.st < 400)));
    add("Network", !red.length, "no POST was redirected (3xx)", red.map(r => r.url).join(", "));
    const bad = api.filter(r => r.st >= 400 && !(isTest() && /\/api\/(ai|floor-ai|outline)/.test(r.url) && r.st === 404) && !(r.st === 401 && /\/api\/auth/.test(r.url)));
    add("Network", !bad.length, "no 4xx or 5xx answers", bad.slice(0, 6).map(r => `${r.m} ${r.url.replace(location.origin, "")} ${r.st}`).join(", "));
    const E = (window.__sdlog && window.__sdlog.err) || []; add("Console", !E.length, "no console or page errors", E.slice(0, 5).join(" | "));
    const commits = api.filter(r => /\/api\/projects/.test(r.url) && r.m === "POST").length;
    perf.autosavePosts = commits; perf.planWrites = WRITES.n; perf.autosavePerEdit = WRITES.n ? +(commits / WRITES.n).toFixed(2) : 0;
  }
  const WRITES = { n: 0 }; { const set = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) { if (this === localStorage && k === KEY && this.getItem(k) !== String(v)) WRITES.n++; return set.apply(this, arguments) } }

  async function readinessChecks(add, scn) {
    const R = getReadiness(), view0 = location.hash.slice(1) || "home";
    const pc = el => { const m = el && (el.innerText || el.textContent).match(/(\d+)%/); return m ? +m[1] : null };
    A().go("home"); await sleep(700); const head = document.querySelector("#tbReady"), ring = document.querySelector("#pct");
    /* a document still being read moves the number; read both again once before calling it a mismatch */
    if ((head && pc(head) !== window.planProgress().pct) || (ring && pc(ring) !== window.planProgress().pct)) { await sleep(2000); A().refresh(); await sleep(400) }
    R.pct = window.planProgress().pct;
    if (head && pc(head) != null) add("Readiness", pc(head) === R.pct, `header shows ${pc(head)}%, the model says ${R.pct}%`);
    if (ring && pc(ring) != null) add("Readiness", pc(ring) === R.pct, `progress ring shows ${pc(ring)}%, the model says ${R.pct}%`);
    const home = document.querySelector("#v-home"), txt = home ? home.innerText : "", nofm = [...txt.matchAll(/(\d+) of (\d+)/g)].map(m => m[0]);
    const want = Object.entries(R.steps).map(([g, s]) => `${s.done} of ${s.screens}`);
    if (nofm.length) add("Readiness", want.every(w => nofm.includes(w)), `Overview cards match each step's done screens (${want.join(", ")})`, nofm.join(", "));

    const gis = [...new Set(A().qa.screens().map(s => s.gi))].filter(g => g >= 0), bad = [], wrong = [];
    for (const gi0 of gis) {
      window.guideGo(gi0); await sleep(450); try { A().refresh() } catch (e) { } await sleep(250); const g = A().curGi(); if (g < 0) continue;
      const el = document.querySelector("#gaps .thisstep"), t = el ? el.textContent : "", m = t.match(/(\d+) needed/), shown = m ? +m[1] : /Nothing needed/.test(t) ? 0 : null;
      const lis = [...document.querySelectorAll("#gaps li.stop:not(.thisstep):not(.soon),#gaps li.fix:not(.thisstep):not(.soon)")], mS = t.match(/(\d+) needed/), mF = t.match(/(\d+) worth fixing/), cnt = (mS ? +mS[1] : 0) + (mF ? +mF[1] : 0);
      if (el && cnt !== lis.length) bad.push(`step ${g + 1} (${location.hash.slice(1)} screen): says ${cnt} but lists ${lis.length}`);
      const n = R.neededItems.filter(c => c.step === g).length; if (shown !== null && shown !== n) bad.push(`step ${g + 1} (${location.hash.slice(1)} screen): shows ${shown}, model ${n}`);
      const later = [...document.querySelectorAll("#gaps li:not(.soon):not(.thisstep)")].filter(li => { const b = li.querySelector("[data-go]"); return b && A().stepOfKey(b.dataset.go) > g }); if (later.length) wrong.push(`step ${g + 1} (${location.hash.slice(1)} screen): ${later.map(li => `“${li.textContent.trim().slice(0, 70)}” (step ${A().stepOfKey(li.querySelector("[data-go]").dataset.go) + 1})`).join(", ")}`);
    }
    add("Readiness", !bad.length, "each step's “This step” count equals its list and the model", bad.join("; "));
    add("Readiness", !wrong.length, "“This step” lists hold only that step's items (later ones are under Coming up)", wrong.join("; "));
    A().go("submit"); await sleep(600);
    const sub = (document.querySelector(".scheck") || {}).innerText || "", ms = sub.match(/(\d+) things? needed/), SM = A().sendModel ? A().sendModel() : (window.__sendModel || null);
    /* page matches model: the LIST on Review & send, not only its number; the step panels add up to it; the step bar agrees with the header */
    if (SM) {
      const pageL = [...document.querySelectorAll("#needList li")].map(li => (li.querySelector("span") || li).childNodes[0].textContent.trim()), modelL = SM.needList.map(x => x.t.trim());
      const miss = modelL.filter(t => !pageL.includes(t)), extra = pageL.filter(t => !modelL.includes(t));
      add("Readiness", pageL.length === modelL.length && !miss.length && !extra.length, `Review & send lists the same ${modelL.length} needed items as the model (page lists ${pageL.length})`, [...miss.map(t => "missing: " + t), ...extra.map(t => "extra: " + t)].slice(0, 6).join(" | "));
      const per = {}; for (const x of SM.needList) { const g = A().stepOfKey(x.go || (x.open ? "doc:" + x.open : "")); per[g] = (per[g] || 0) + 1 }
      const sum = Object.values(per).reduce((a, b) => a + b, 0); add("Readiness", sum === SM.need && Object.keys(per).every(g => +g >= 0 && +g <= 4), `the step panels add up to the needed count (${Object.entries(per).map(([g, n]) => `step ${+g + 1}: ${n}`).join(", ") || "none"} = ${SM.need})`);
      const ticks = A().qa.screens().map((x, i) => A().screenDone(i)), allTicked = ticks.every(Boolean);
      add("Readiness", (R.pct === 100) === allTicked, `the step bar agrees with the header (${R.pct}%, ${ticks.filter(Boolean).length} of ${ticks.length} screens ticked)`);
      const unc = SM.needList.filter(x => x.cls !== "AI" && !["R", "C"].includes(x.cls)); add("Readiness", !unc.length, "every needed item cites a regulation or the county", unc.map(x => `${x.id || "no id"}: ${x.t}`).slice(0, 4).join(" | "));
    }
    if (SM) { R.neededAll = SM.need; R.worthAll = SM.worth; R.sendList = SM.notReady; const aiOpen = SM.ai !== "ok"; /* FIX PASS 3: the AI check never decides readiness (it isn't a regulation) */ add("Readiness", (R.pct === 100) === (SM.need === 0), `100% ⇔ nothing needed (now ${R.pct}%, ${SM.need} needed: ${SM.rules} from answers, ${SM.reviewer} from the reviewer, ${SM.notReady.length} documents or maps${aiOpen ? "; the AI check hasn't run or couldn't run, which doesn't hold the plan back" : ""})`, SM.notReady.join(", "));
      /* the list on Review & send is the count: same items, each with its citation where it has one */
      if (SM.needList) add("Readiness", SM.needList.length === SM.need, `Review & send lists exactly the ${SM.need} needed items it counts (${SM.needList.length} listed)`, SM.needList.map(x => x.t).join(" | ")); add("Readiness", ms ? +ms[1] === SM.need : SM.need === 0, `Review & send shows ${ms ? ms[1] : 0} needed, the model ${SM.need}`) }
    const W = sub.match(/(\d+) (?:things? )?worth fixing/); if (W) { const mw = window.__sendModel ? window.__sendModel.worth : R.worth; add("Readiness", +W[1] === mw, `Review & send worth fixing ${W[1]} = model ${mw} (plan items and the reviewer's)`) }
    A().go(view0); await sleep(300);
    return R;
  }
  function expectedChecks(add, sc, R, T0, acc) {
    const E = (sc && sc.expected) || {}; if (!sc) return;
    if (E.pct != null) add("Scenario", R.pct === E.pct, `${sc.id}: progress ${R.pct}% (expected ${E.pct}%)`);
    if (E.pctMax != null) add("Scenario", R.pct <= E.pctMax, `${sc.id}: progress ${R.pct}% (expected at most ${E.pctMax}%)`);
    if (E.pctMin != null) add("Scenario", R.pct >= E.pctMin, `${sc.id}: progress ${R.pct}% (expected at least ${E.pctMin}%)`);
    if (E.neededAll != null) add("Scenario", R.neededAll === E.neededAll, `${sc.id}: ${R.neededAll} needed in all, as Review & send counts them (expected ${E.neededAll})`, [...R.neededItems.map(c => c.t), ...(R.sendList || [])].join(" | "));
    if (E.vehicles) { const VKq = v => /staff|personal/i.test(v.src || "") ? "staff" : /owned by us|facility/i.test(v.src || "") ? "fac" : /contract/i.test(v.src || "") ? "co" : "?"; const got = (A().d.tveh || []).filter(v => v && (v.vm || v.seats)).map(v => VKq(v) + ":" + (+v.seats || 0)).sort().join(","), want = E.vehicles.map(v => v.kind + ":" + v.seats).sort().join(",");
      add("Scenario", got === want, `${sc.id}: vehicle cards ${got || "none"} (expected ${want})`) }
    if (E.needed != null) add("Scenario", R.needed === E.needed, `${sc.id}: ${R.needed} needed (expected ${E.needed})`, R.neededItems.map(c => c.t).join(" | "));
    if (E.worth != null) add("Scenario", R.worth === E.worth, `${sc.id}: ${R.worth} worth fixing (expected ${E.worth})`, R.worthItems.map(c => c.t).join(" | "));
    const O = open().map(c => c.t);
    for (const re of E.mustFlag || []) add("Scenario", O.some(t => new RegExp(re, "i").test(t)), `${sc.id}: an open item matches /${re}/`, O.slice(0, 6).join(" | "));
    for (const re of E.mustNotFlag || []) { const m = O.filter(t => new RegExp(re, "i").test(t)); add("Scenario", !m.length, `${sc.id}: no open item matches /${re}/`, m.join(" | ")) }
    /* the item that matches is NEEDED and carries this citation id */
    for (const [re, id] of Object.entries(E.neededCited || {})) { const m = open().filter(c => new RegExp(re, "i").test(c.t)); add("Scenario", m.length && m.every(c => c.lvl === "stop" && c.cite === id), `${sc.id}: /${re}/ is needed and cites ${id}`, m.map(c => `${c.lvl} ${c.cite}: ${c.t}`).join(" | ") || "no open item matches") }
    const all = T0.map(x => x.text).join("\n");
    for (const re of (E.text || {}).must || []) add("Scenario", new RegExp(re).test(all), `${sc.id}: the plan text has /${re}/`);
    for (const re of (E.text || {}).mustNot || []) { const m = all.match(new RegExp(re, "i")); add("Scenario", !m, `${sc.id}: the plan text has no /${re}/`, m ? m[0] : "") }
    if (E.accuracy) { const bad = acc.filter(x => !x.ok); add("Scenario", acc.length > 0 && !bad.length, `${sc.id}: every value read from the test files matches its truth (${acc.length - bad.length}/${acc.length})`, bad.map(x => `${x.label}: expected ${x.want || "blank"}, got ${x.got || "blank"}`).join(" | ")) }
    if (E.reviewer) { const r = A().d.aiReview, c = r && r.cnt, unrec = MISS.filter(m => m.task === "review").length; add("Scenario", !unrec && !!c && (c.stop || 0) === E.reviewer.needed && (c.fix || 0) === E.reviewer.worth, `${sc.id}: AI reviewer ${unrec ? "answers not recorded for Replay" : c ? `${c.stop || 0} needed / ${c.fix || 0} worth fixing` : "hasn't run"} (expected ${E.reviewer.needed} / ${E.reviewer.worth})`, MISS.filter(m => m.task === "review").length ? `${MISS.filter(m => m.task === "review").length} reviewer answers aren't recorded for Replay` : "") }
  }
  async function probes(add, sc) {
    for (const p of (sc && sc.probes) || []) {
      const set1 = (k, v) => { const m = k.match(/^(\w+)\[(\d+)\]\.(\w+)$/); if (m) { const L = JSON.parse(JSON.stringify(A().d[m[1]] || [])); if (L[+m[2]]) L[+m[2]][m[3]] = v; A().rows(m[1], L) } else A().answer(k, v == null ? "" : String(v)) };
      const get1 = k => { const m = k.match(/^(\w+)\[(\d+)\]\.(\w+)$/); return m ? ((A().d[m[1]] || [])[+m[2]] || {})[m[3]] : A().d[k] };
      const keep = {}; for (const k of Object.keys(p.set)) keep[k] = get1(k);
      for (const [k, v] of Object.entries(tok(p.set))) set1(k, v); await sleep(250);
      const O = open().map(c => c.t), lab = Object.entries(p.set).map(([k, v]) => `${k}=${v}`).join(", ");
      for (const re of p.mustFlag || []) add("Scenario", O.some(t => new RegExp(re, "i").test(t)), `${sc.id}: with ${lab}, an open item matches /${re}/`);
      for (const re of p.mustNotFlag || []) add("Scenario", !O.some(t => new RegExp(re, "i").test(t)), `${sc.id}: with ${lab}, no open item matches /${re}/`, O.filter(t => new RegExp(re, "i").test(t)).join(" | "));
      if (p.needed != null) { const nd = open().filter(c => c.lvl === "stop").length; add("Scenario", nd === p.needed, `${sc.id}: with ${lab}, ${nd} needed from the answers (expected ${p.needed})`, open().filter(c => c.lvl === "stop").map(c => c.t).join(" | ")) }
      for (const [k, v] of Object.entries(keep)) set1(k, v); await sleep(250);
    }
  }

  let LAST = null, CHKT = [1e12, 1e12], REVW = [0, 0];
  async function runChecks(opts = {}) {
    const t0 = Date.now(), lines = [], perf = {}; CHKT = [performance.now(), 1e12]; REVW = [0, 0];
    /* every line carries a citation id and class: the plan item it's about, else the rule its wording names, else the
       group's own basis; checks of the QA tool itself (speed, network, replay) are class "QA" */
    const GROUPCITE = { Dates: ["PBC-60", "C"], Scenario: ["R019-1", "R"], Text: ["R019-1", "R"], Citations: ["R019-1", "R"], Readiness: ["R019-1", "R"], Maps: ["F-5.5.3", "R"], Floor: ["F-5.5.3", "R"], Routes: ["F-3.5.2.3", "R"], Lookup: ["F-2.2.5", "R"], Accuracy: ["SP-consistency", "S"], Vehicles: ["F-3.5.4.1", "R"], Rules: ["R019-1", "R"] };
    const OPEN0 = open(), citeOfLine = (g, t, dt) => { const h = (t + " " + (dt || "")).toLowerCase(); const c = OPEN0.find(c => c.t && h.includes(c.t.toLowerCase().slice(0, 40))); if (c) return { cite: c.cite || "", cls: c.cls || "" }; const w = A().citeText ? A().citeText(t) : null; if (w) return { cite: w.id, cls: w.cls }; const G0 = GROUPCITE[g]; return G0 ? { cite: G0[0], cls: G0[1] } : { cite: "QA-tool", cls: "QA" } };
    const add = (group, ok, text, detail, kind) => lines.push({ group, ok: !!ok, text, detail: detail || "", kind: kind || (ok ? "pass" : "fail"), ...citeOfLine(group, text, detail) });
    const scId = opts.scenario || (ACC() && ACC().scenario && ACC().scenario()) || ""; let sc = null;
    if (scId) try { sc = await getJSON(`/qa/scenarios/${scId}.json`) } catch (e) { }
    say("Running checks…");
    await probes(add, sc);
    if (opts.review || (sc && sc.expected && sc.expected.reviewer)) { const t1 = Date.now(); REVW = [performance.now(), 1e12]; try { A().rev.run(); await until(() => A().rev.state() !== "running", 120000, 300) } catch (e) { } REVW[1] = performance.now(); perf.reviewerMs = Date.now() - t1 }
    const R = await readinessChecks(add, sc);
    const T0 = textScan(add, (R.neededAll ?? R.needed) === 0); rules(add, T0); citations(add); dates(add); await floorChecks(add, sc); routeChecks(add); lookupChecks(add);
    const acc = await accuracy(); for (const x of acc) add("Extraction", x.ok, `${x.fixture} · ${x.label}: ${x.ok ? x.got : `expected ${fd(x.want) || "blank"}, got ${fd(x.got) || "blank"}`}`);
    expectedChecks(add, sc, R, T0, acc);
    if (opts.stability !== false) await stability(add);
    network(add, perf);
    const nav = performance.getEntriesByType("navigation")[0];
    perf.loadMs = nav ? Math.round(nav.loadEventEnd || nav.domComplete) : null;
    perf.requestsOnOpen = ((window.__sdlog && window.__sdlog.req) || []).filter(r => r.at < 8000).length + (performance.getEntriesByType("resource").filter(e => e.startTime < 8000).length);
    perf.savedBytes = (lsGet(KEY) || "").length + (lsGet(KA) || "").length;
    perf.scenarioLoadMs = LOG.load && LOG.load.id === scId ? LOG.load.ms : (() => { try { const l = JSON.parse(sessionStorage.getItem("sd-qa-last") || "null"); return l && l.id === scId ? l.ms : null } catch (e) { return null } })();
    perf.checksMs = Date.now() - t0; CHKT[1] = performance.now();
    /* main-thread blocks: after the page has opened, and while the reviewer runs; the QA checks' own work isn't counted,
       and the first paint is reported apart */
    const LTall = (window.__sdlog && window.__sdlog.long) || [], inRev = x => REVW[0] && x.at >= REVW[0] && x.at <= REVW[1], LT = LTall.filter(x => (x.at > 4000 && !(x.at >= CHKT[0] && x.at <= CHKT[1])) || inRev(x)), boot = LTall.filter(x => x.at <= 4000);
    perf.bootTaskMs = boot.length ? Math.round(Math.max(...boot.map(x => x.ms))) : 0; perf.longestTaskMs = LT.length ? Math.round(Math.max(...LT.map(x => x.ms))) : 0;
    add("Performance", perf.longestTaskMs <= 1000, `longest main-thread block ${perf.longestTaskMs} ms (limit 1000)`, LT.filter(x => x.ms > 1000).map(x => `${Math.round(x.ms)} ms at ${Math.round(x.at)} ms`).join(", "));
    if (perf.scenarioLoadMs != null) add("Performance", perf.scenarioLoadMs <= 20000, `scenario loaded in ${(perf.scenarioLoadMs / 1000).toFixed(1)} s (limit 20 s)`);
    const ai = { mode: aiMode(), calls: LOG.ai.length, misses: MISS.length, replayed: LOG.ai.filter(x => x.hit && x.mode === "replay").length };
    const live = LOG.ai.filter(x => x.mode !== "replay").length; ai.live = live;
    if (isTest()) { add("AI", !(CI() && live), `AI ${ai.mode}: ${ai.replayed} answers replayed, ${MISS.length} not recorded, ${live} live call${live === 1 ? "" : "s"}${CI() ? " (CI allows none)" : ""}`, [...new Set(MISS.map(m => m.task))].join(", "), CI() && live ? "fail" : MISS.length ? "warn" : "pass");
      const navAI = ((window.__sdlog && window.__sdlog.req) || []).filter(r => /\/api\/ai/.test(r.url) && r.nav).length; }
    const fails = lines.filter(l => !l.ok && l.kind === "fail"), warns = lines.filter(l => !l.ok && l.kind !== "fail");
    const head = `Surveyday QA report · ${new Date().toLocaleString("en-US")}\nProject: ${(ACC() && ACC().isTest() ? "TEST " : "") + (A().d.name || "(no name)")}${scId ? " · scenario " + scId : ""}\nResult: ${fails.length ? fails.length + " FAIL" : "all PASS"}${warns.length ? ", " + warns.length + " warning" + (warns.length === 1 ? "" : "s") : ""} · ${lines.length} checks · readiness ${R.pct}%, ${R.needed} needed, ${R.worth} worth fixing\n`;
    const body = [...new Set(lines.map(l => l.group))].map(g => `\n${g}\n` + lines.filter(l => l.group === g).map(l => `  ${l.ok ? "PASS" : l.kind === "fail" ? "FAIL" : l.kind === "info" ? "INFO" : "WARN"}  ${l.text}${l.detail && !l.ok ? `\n        ${l.detail}` : l.kind === "info" && l.detail ? `\n        ${l.detail}` : ""}`).join("\n")).join("\n");
    const pf = `\nPerformance\n  page load ${perf.loadMs ?? "?"} ms · ${perf.requestsOnOpen} requests on open · saved state ${(perf.savedBytes / 1024).toFixed(0)} KB · reviewer ${perf.reviewerMs != null ? (perf.reviewerMs / 1000).toFixed(1) + " s" : "not run"} · autosave ${perf.autosavePosts} posts for ${perf.planWrites} plan writes${perf.scenarioLoadMs != null ? ` · scenario load ${(perf.scenarioLoadMs / 1000).toFixed(1)} s` : ""}`;
    const text = head + body + "\n" + pf + "\n";
    FILLING = "";
    LAST = { ok: !fails.length, scenario: scId, lines, text, perf, readiness: R, accuracy: acc, ai, at: new Date().toISOString() };
    try { sessionStorage.setItem("sd-qa-report", JSON.stringify({ ok: LAST.ok, scenario: scId, text, perf, at: LAST.at })) } catch (e) { }
    paint(); return LAST;
  }

  /* ---------------------------------------------------------------- panel */
  const css = `#qaBtn{position:fixed;left:14px;bottom:86px;z-index:9998;font:600 12px/1 system-ui,sans-serif;background:#78350f;color:#fff;border:0;border-radius:18px;padding:9px 13px;box-shadow:0 2px 8px #0003;cursor:pointer}
#qaP{position:fixed;left:14px;bottom:130px;z-index:9999;width:min(560px,calc(100vw - 28px));max-height:72vh;overflow:auto;background:#fffdf7;border:1px solid #e7d9b8;border-radius:12px;box-shadow:0 8px 30px #0003;font:13.5px/1.45 system-ui,sans-serif;color:#1d1d1f}
#qaP header{position:sticky;top:0;background:#fffdf7;padding:12px 14px 8px;border-bottom:1px solid #eee3c8;display:flex;justify-content:space-between;align-items:center}#qaP header b{font-size:14px}
#qaP section{padding:10px 14px;border-bottom:1px solid #f1e8d2}#qaP h4{margin:0 0 6px;font-size:12.5px;color:#78350f}
#qaP button.q{font:inherit;font-size:12.5px;border:1px solid #d6c39a;background:#fff;border-radius:8px;padding:5px 9px;margin:2px 4px 2px 0;cursor:pointer}#qaP button.q.pri{background:#78350f;color:#fff;border-color:#78350f}
#qaP select{font:inherit;font-size:12.5px;padding:4px;border-radius:7px;border:1px solid #d6c39a;max-width:100%}
#qaP pre{white-space:pre-wrap;font:11.5px/1.45 ui-monospace,Menlo,monospace;background:#fff;border:1px solid #eee3c8;border-radius:8px;padding:8px;max-height:44vh;overflow:auto;margin:6px 0 0}
#qaP .m{color:#6e6e73;font-size:12px}#qaP .f{color:#b42318;font-weight:600}#qaP .p{color:#0a7c59;font-weight:600}#qaP .confirm{background:#fff4e5;border:1px solid #f0c27a;border-radius:8px;padding:8px;margin-top:6px}
.qa-pick{font:12px system-ui,sans-serif;margin:4px 0 0 6px;padding:3px;border-radius:6px;border:1px dashed #b98b2e;background:#fffaf0;color:#78350f;max-width:220px}`;
  let OPEN = false, MSG = "", CONF = null, CHG = null, CIRUN = null, FILLING = "";
  const say = m => { MSG = m; paintSoon() };
  let pT = 0; const paintSoon = () => { clearTimeout(pT); pT = setTimeout(paint, 60) };
  function paint() {
    let b = document.querySelector("#qaBtn"); if (!b) { const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st); b = document.createElement("button"); b.id = "qaBtn"; b.type = "button"; b.textContent = "QA"; b.title = "QA tools (admins only)"; document.body.appendChild(b) }
    const AL = alertNow(); b.textContent = (isTest() ? "QA · TEST" : "QA") + (FILLING ? ` · loading ${FILLING}…` : "") + (AL ? " · AI DOWN" : ""); b.style.background = AL ? "#b42318" : "";
    let p = document.querySelector("#qaP"); if (!OPEN) { if (p) p.remove(); return }
    if (!p) { p = document.createElement("div"); p.id = "qaP"; p.setAttribute("role", "dialog"); p.setAttribute("aria-label", "QA tools"); document.body.appendChild(p) }
    const L = LAST, mode = aiMode(), scs = J["/qa/scenarios/index.json"] || [];
    p.innerHTML = `<header><b>QA tools ${isTest() ? '<i class="qatag">TEST</i>' : ""}</b><button type="button" class="q" data-qa="close" aria-label="Close QA tools">Close</button></header>${AL ? `<section class="qaalert" role="alert" style="background:#fdecea;border-left:4px solid #b42318"><h4 style="color:#b42318">AI is failing on the site${AL.kind === "billing" ? ": AI provider credit or billing" : ""}</h4><div>${esc(AL.text || "")}</div><div class="m">Last seen ${new Date(AL.at).toLocaleString()}. ${AL.kind === "billing" ? "Top up credits in the Anthropic Console; it works again right away. " : ""}Plans can still be finished without AI. The admin is emailed once every 6 hours while it lasts.</div></section>` : ""}
<section><h4>Load scenario</h4><select id="qaScn" aria-label="Scenario">${scs.map(s => `<option value="${s.id}">${s.id} · ${esc(s.title)}</option>`).join("") || "<option>Loading…</option>"}</select> <button type="button" class="q pri" data-qa="load">Load</button>
<div class="m">Makes a new TEST project and fills it through the app's own answer, upload and import steps, then runs the checks.</div></section>
<section><h4>This project</h4><button type="button" class="q pri" data-qa="run">Run checks</button><button type="button" class="q" data-qa="copy" ${L ? "" : "disabled"}>Copy report</button><button type="button" class="q" data-qa="acc">Extraction report</button>
${MSG ? `<div class="m" role="status">${esc(MSG)}</div>` : ""}${L ? `<div>${L.ok ? '<span class="p">All checks pass</span>' : `<span class="f">${L.lines.filter(l => !l.ok && l.kind === "fail").length} failing</span>`} <span class="m">· ${L.lines.length} checks · ${esc(new Date(L.at).toLocaleTimeString())}</span></div><pre>${esc(L.text)}</pre>` : ""}</section>
<section><h4>AI in test projects</h4><div><b>${mode === "replay" ? "Replay" : mode === "live" ? "Live for this action" : "Recording this scenario"}</b> <span class="m">${mode === "replay" ? "Recorded answers: instant, the same every time, no AI credits." : "This uses AI credits."}</span></div>
<button type="button" class="q" data-qa="live1">Run the next action live · This uses AI credits</button><button type="button" class="q" data-qa="outage" ${isTest() ? "" : "disabled"}>${sessionStorage.getItem("sd-qa-outage") === "1" ? "Stop simulating the AI outage" : "Simulate AI outage"}</button>${COST ? `<div class="m" style="margin-top:6px">${COST}</div>` : ""}
<div class="m">${MISS.length ? `${MISS.length} AI answer(s) weren't recorded (${esc([...new Set(MISS.map(m => m.task))].join(", "))}); Replay answers those as “AI not available”.` : "Replay uses recorded answers, then the fixture files' truth."} ${Object.keys(REC).length ? Object.keys(REC).length + " answer(s) recorded this session." : ""}</div>
<button type="button" class="q" data-qa="rerec">Re-record this scenario · This uses AI credits</button><button type="button" class="q" data-qa="dl">Download replay file</button>${LIVEASK ? `<div class="confirm">${esc(LIVEASK.msg)}<br><button type="button" class="q pri" data-qa="liveyes">Yes, use AI credits</button><button type="button" class="q" data-qa="liveno">Cancel</button></div>` : ""}</section>
<section><h4>Test files</h4><div class="m">In TEST projects every upload box has a “Use test file” list. Uploaded this session: ${UPLOADED.length ? esc([...new Set(UPLOADED.map(u => u.name))].join(", ")) : "none"}.${LOG.mail.length ? `<br>Emails held back (test project): ${LOG.mail.map(m => esc(m.action + (m.to ? " → " + m.to : ""))).join(", ")}` : ""}</div></section>
<section><h4>Test projects</h4><button type="button" class="q" data-qa="dellist">Delete all test projects…</button>${CONF ? `<div class="confirm">${CONF.err ? esc(CONF.err) : CONF.list.length ? `Delete ${CONF.list.length} test project${CONF.list.length === 1 ? "" : "s"}? ${esc(CONF.list.map(x => x.name).join("; "))}<br><button type="button" class="q pri" data-qa="delyes">Delete ${CONF.list.length}</button><button type="button" class="q" data-qa="delno">Cancel</button>` : "There are no test projects."}</div>` : ""}<div class="m">Only projects made by these tools (marked TEST). Real projects can't be removed here.</div></section>
<section><h4>What changed</h4>${CHG ? CHG.slice(0, 4).map(c => `<div><b>${esc(c.date)}</b> ${esc(c.title || "")}<div class="m">${esc((c.areas || []).join(", "))}${c.tests ? " · tests: " + esc(c.tests) : ""}${c.known ? " · known issues: " + esc(c.known) : ""}</div></div>`).join("") : '<span class="m">Loading…</span>'}</section>
<section><h4>Last CI run</h4>${CIRUN ? CIRUN.err ? `<span class="m">${esc(CIRUN.err)}</span>` : `<div>${CIRUN.run ? `<a href="${esc(CIRUN.run.html_url)}" target="_blank" rel="noopener">${esc(CIRUN.run.name)} · ${esc(CIRUN.run.conclusion || CIRUN.run.status)}</a> <span class="m">${esc(new Date(CIRUN.run.updated_at).toLocaleString("en-US"))} · ${esc((CIRUN.run.head_sha || "").slice(0, 7))}</span>` : ""}</div>${CIRUN.sum ? `<div class="m">${esc(CIRUN.sum.passed)} passed, ${esc(CIRUN.sum.failed)} failed in ${esc(Math.round(CIRUN.sum.seconds || 0))} s · commit ${esc((CIRUN.sum.sha || "").slice(0, 7))}</div>${(CIRUN.sum.scenarios || []).filter(s => !s.ok).length ? `<div class="f">Failing scenarios: ${esc(CIRUN.sum.scenarios.filter(s => !s.ok).map(s => s.id).join(", "))}</div>` : ""}${(CIRUN.sum.failures || []).slice(0, 8).map(f => `<div class="m">✗ ${esc(f)}</div>`).join("")}` : ""}` : '<span class="m">Loading…</span>'}</section>`;
  }
  document.addEventListener("click", async e => {
    const t = e.target; if (t.id === "qaBtn") { OPEN = !OPEN; if (OPEN) { scenarios().then(paintSoon).catch(() => { }); loadSide() } return paint() }
    const a = t.dataset && t.dataset.qa; if (!a) return;
    if (a === "close") { OPEN = false; return paint() }
    if (a === "load") { const id = document.querySelector("#qaScn").value; say("Making a test project for " + id + "…"); try { await loadScenario(id) } catch (x) { say(x.message) } return }
    if (a === "run") { await runChecks(); return }
    if (a === "copy" && LAST) { try { await navigator.clipboard.writeText(LAST.text); say("Report copied.") } catch (x) { const ta = document.createElement("textarea"); ta.value = LAST.text; document.body.appendChild(ta); ta.select(); document.execCommand("copy"); ta.remove(); say("Report copied.") } return }
    if (a === "acc") { const r = await accuracy(); say(r.length ? r.filter(x => !x.ok).map(x => `${x.label}: expected ${fd(x.want)}, got ${fd(x.got) || "blank"}`).join(" · ") || `All ${r.length} values match the test files.` : "No test files uploaded in this session."); return }
    if (a === "rerec") { const id = ACC().scenario(); if (!id) { say("Open a scenario's test project first."); return } LIVEASK = { kind: "rec", id, msg: `Load ${id} again with live AI and keep every answer for Replay? This uses AI credits (today's test budget applies).` }; return paint() }
    if (a === "outage") { if (!isTest()) return; const on = sessionStorage.getItem("sd-qa-outage") !== "1"; if (on) { sessionStorage.setItem("sd-qa-outage", "1"); try { await F0("/api/admin/", { method: "POST", headers: { "content-type": "application/json", "x-surveyday": "1" }, body: JSON.stringify({ action: "simulate-ai-alert" }) }) } catch (x) { } window.__aiAlert = { text: "(simulated) Your credit balance is too low to access the Anthropic API.", at: Date.now() }; say("Simulating an AI outage in this tab: every AI call fails like a billing error. Try Check my plan or an import.") } else { sessionStorage.removeItem("sd-qa-outage"); window.__aiAlert = null; say("AI outage simulation off.") } loadSide(); return paint() }
    if (a === "live1") { LIVEASK = { kind: "live", msg: "Use live AI for the next 3 minutes (one action, such as Check my plan or one upload)? This uses AI credits." }; return paint() }
    if (a === "liveno") { LIVEASK = null; return paint() }
    if (a === "liveyes" && LIVEASK) { const L = LIVEASK; LIVEASK = null; if (L.kind === "live") { ssSet("sd-qa-live-until", String(Date.now() + 180000)); say("Live AI for the next 3 minutes. This uses AI credits.") } else { ssSet("sd-qa-rec", L.id); say("Recording: loading " + L.id + " again with live AI…"); await loadScenario(L.id) } return }
    if (a === "dl") return downloadCache();
    if (a === "dellist") { try { const r = await F0("/api/admin/?view=tests", { cache: "no-store" }), j = await r.json(); CONF = r.ok ? { list: j.projects || [] } : { err: j.error || "Couldn't list test projects.", list: [] } } catch (x) { CONF = { err: "Couldn't reach the server.", list: [] } } paint(); /* the Delete / Cancel choice is in view, not below the fold */ const cf = document.querySelector("#qaP .confirm"); if (cf) cf.scrollIntoView({ block: "nearest" }); return }
    if (a === "delno") { CONF = null; return paint() }
    if (a === "delyes" && CONF) { const ids = CONF.list.map(x => x.id), cur = ACC().projId(); const r = await F0("/api/admin/", { method: "POST", headers: { "content-type": "application/json", "x-surveyday": "1" }, body: JSON.stringify({ action: "delete-tests", ids }) }), j = await r.json().catch(() => ({}));
      CONF = null; say(r.ok ? `Deleted ${j.deleted} test project${j.deleted === 1 ? "" : "s"}.` : j.error || "Couldn't delete them."); if (r.ok && ids.includes(cur) && ACC().forgetLocal) return ACC().forgetLocal(); return }
  });
  let LIVEASK = null, COST = "", ALERT = null;
  /* a billing or account problem at the AI provider: the server keeps it (and emails the admin); this page also catches it live */
  const alertNow = () => { const w = window.__aiAlert; if (w && (!ALERT || w.at > ALERT.at)) return { kind: "billing", text: w.text, at: w.at }; return ALERT && Date.now() - ALERT.at < 48 * 3600e3 ? ALERT : null };
  window.addEventListener("sd-ai-alert", () => paintSoon());
  async function loadSide() {
    /* each part paints as soon as it arrives, and nothing waits forever */
    const TO = (p, ms) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error("timeout")), ms))]);
    try { CHG = await TO(getJSON("/qa/changes.json"), 8000) } catch (e) { CHG = [] } paintSoon();
    try { const r = await F0("/api/admin/?view=aiusage", { cache: "no-store" }); if (r.ok) { const j = await r.json(); ALERT = j.alert || null; const D = j.days || [], t = D[0] || {}, wk = D.reduce((a, x) => ({ calls: a.calls + (x.calls || 0), cost: a.cost + (x.cost || 0) }), { calls: 0, cost: 0 }), pid = ACC().projId(), pp = pid && t.byProj && t.byProj[pid];
      COST = `AI today: ${t.calls || 0} calls, about $${(t.cost || 0).toFixed(2)} · this week: ${wk.calls} calls, about $${wk.cost.toFixed(2)} · test projects today: $${((t.test || {}).cost || 0).toFixed(2)} of the $${(+j.budget || 2).toFixed(2)} daily live budget${pp ? ` · this project today: ${pp.calls} calls, about $${pp.cost.toFixed(2)}` : ""}` } } catch (e) { }
    try {
      const [runs, sum] = await TO(Promise.all([F0("https://api.github.com/repos/ajgallo96/surveyday/actions/runs?branch=main&per_page=1").then(r => r.ok ? r.json() : null).catch(() => null), F0("https://raw.githubusercontent.com/ajgallo96/surveyday/qa-results/summary.json", { cache: "no-store" }).then(r => r.ok ? r.json() : null).catch(() => null)]), 10000);
      CIRUN = { run: runs && runs.workflow_runs && runs.workflow_runs[0], sum }; if (!CIRUN.run && !CIRUN.sum) CIRUN = { err: "No CI results yet." };
    } catch (e) { CIRUN = { err: e && e.message === "timeout" ? "GitHub didn't answer in 10 s." : "Couldn't reach GitHub." } }
    paintSoon();
  }

  /* "Use test file" next to every upload box, in test projects only */
  let FIX = null;
  /* the upload boxes use their own ids (x_lic, x_sg_host1, x_sg_vend_<name>…); fixtures name the kind of document */
  const CANON = id => { id = String(id || ""); return /^x_fire/.test(id) ? "fire_letter" : /^x_eecp/.test(id) ? "eecp_letter" : /^x_hfrs/.test(id) ? "hfrs" : /^x_lic|^license$/.test(id) ? "license" : /host/.test(id) ? "host" : /trans/.test(id) ? "transport" : /_vend_|^vendor$/.test(id) ? "vendor" : /eecp_?let|eecpl/.test(id) ? "eecp_letter" : /fire_?let|firel/.test(id) ? "fire_letter" : id.replace(/^x_/, "") };
  const SLOTOF0 = inp => inp.id === "impFile2" || inp.id === "renFile" || inp.id === "impFile" ? "renewal" : inp.dataset.pmfile === "plan" ? "floor" : inp.dataset.myfile || (inp.id === "agrFile" ? "agreement" : "");
  const SLOTOF = inp => { const v = SLOTOF0(inp); return v && inp.dataset.myfile ? CANON(v) : v };
  async function pickers() {
    if (!isTest()) return; if (!FIX) { try { FIX = await fixtures() } catch (e) { FIX = [] } }
    for (const inp of document.querySelectorAll('input[type=file]')) {
      if (inp.dataset.qapick || inp.hasAttribute("capture")) continue; const slot = SLOTOF(inp); if (!slot) continue; inp.dataset.qapick = 1;
      const host = inp.closest("label") || inp; const s = document.createElement("select"); s.className = "qa-pick"; s.dataset.slot = slot; s.setAttribute("aria-label", "Use test file");
      const fit = FIX.filter(f => f.slot === slot || (slot === "renewal" && f.kind === "prior_cemp") || (slot === "agreement" && /transport|host/.test(f.kind))), rest = FIX.filter(f => !fit.includes(f));
      s.innerHTML = `<option value="">Use test file ▾</option>${fit.map(f => `<option value="${esc(f.name)}">${esc(f.name)}</option>`).join("")}${rest.length ? `<optgroup label="Other test files">${rest.map(f => `<option value="${esc(f.name)}">${esc(f.name)}</option>`).join("")}</optgroup>` : ""}`;
      s.addEventListener("click", e => e.stopPropagation()); s.addEventListener("change", async () => { const n = s.value; s.value = ""; if (!n) return; say("Uploading " + n + "…"); try { await useFixture(slot, n, inp); const r = await accuracy([n]); say(r.length ? (r.filter(x => !x.ok).map(x => `${x.label}: expected ${fd(x.want)}, got ${fd(x.got) || "blank"}`).join(" · ") || `${n}: all ${r.length} values match its truth.`) : n + " uploaded.") } catch (x) { say(x.message) } });
      host.insertAdjacentElement("afterend", s);
    }
  }
  new MutationObserver(() => { clearTimeout(pickers.t); pickers.t = setTimeout(pickers, 250) }).observe(document.body, { childList: true, subtree: true });

  window.__qa = { getState, getReadiness, runChecks, snapshot, diff, loadScenario, useFixture, fixtures, scenarios, accuracy, fill: fillScenario, last: () => LAST, log: LOG,
    net: NETLOG, ai: { get mode() { return aiMode() }, get misses() { return MISS.slice() }, get recorded() { return { ...REC } }, download: downloadCache } };
  paint(); pickers(); loadSide();
  /* a scenario's new test project has just opened: fill it */
  (async () => {
    let after = null; try { after = JSON.parse(sessionStorage.getItem("sd-qa-after") || "null"); sessionStorage.removeItem("sd-qa-after") } catch (e) { }
    if (after && after.scenario && isTest()) { FILLING = after.scenario; paint(); const tm = setTimeout(() => { FILLING = ""; paint() }, 180000); try { await fillScenario(after.scenario) } catch (e) { say("Loading the scenario stopped: " + e.message) } finally { clearTimeout(tm); FILLING = ""; paint(); setTimeout(paint, 500) } }
  })();
})();
