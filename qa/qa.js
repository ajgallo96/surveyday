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
  const isTest = () => !!(ACC() && ACC().isTest && ACC().isTest());
  const LOG = { mail: [], ai: [], load: null };
  const lsGet = k => { try { return localStorage.getItem(k) } catch (e) { return null } };

  /* ---------------------------------------------------------------- fixtures, scenarios, truth */
  const J = {};
  const getJSON = async p => { if (J[p]) return J[p]; const r = await fetch(p, { cache: "no-store" }); if (!r.ok) throw new Error(p + ": HTTP " + r.status); return (J[p] = await r.json()) };
  const fixtures = () => getJSON("/qa/fixtures/index.json");
  const scenarios = () => getJSON("/qa/scenarios/index.json");
  const truthOf = async name => { const t = JSON.parse(JSON.stringify(await getJSON("/qa/fixtures/" + name + ".truth.json"))); return JSON.parse(JSON.stringify(t).replace(/\{SOON\}/g, addDays(today(), 30))) };
  let ACTIVE = { name: "", at: 0, truth: null };                     // the fixture being read right now (Replay answers from its truth)
  const UPLOADED = [];                                               // [{slot, name, at}] fixtures uploaded since this page opened

  /* ---------------------------------------------------------------- AI: Replay / Live / Record (test projects only) */
  const AIKEY = "sd-qa-ai";
  const aiMode = () => lsGet(AIKEY) || "replay";
  let CACHE = null; const REC = {}; const MISS = [];
  const loadCache = async () => {
    if (CACHE) return CACHE; CACHE = {};
    try { Object.assign(CACHE, (await getJSON("/qa/replay/cache.json")).entries || {}) } catch (e) { }
    try { const r = await fetch("/api/admin/?view=replay", { cache: "no-store" }); if (r.ok) Object.assign(CACHE, (await r.json()).entries || {}) } catch (e) { }
    return CACHE;
  };
  const hex = async s => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)))].map(b => b.toString(16).padStart(2, "0")).join("").slice(0, 40);
  /* the same question gives the same key: today's date is taken out, so a recorded answer still matches tomorrow */
  const keyOf = async (task, bodyText) => {
    const t = today(), long = new Date().toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });
    return task + ":" + await hex(String(bodyText).split(t).join("<today>").split(long).join("<today>"));
  };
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
  window.fetch = async function (u, o) {
    const url = String(u && u.url || u);
    /* reminders from a test project: the server never enrolls or emails it; keep a record of what would have gone out */
    if (/\/api\/remind\/?/.test(url) && o && o.method === "POST" && isTest()) {
      const r = await F0.apply(this, arguments); try { const j = await r.clone().json(); let b = {}; try { b = JSON.parse(o.body) } catch (e) { } LOG.mail.push({ at: new Date().toISOString(), action: b.action || "", to: j.wouldSend || "", test: !!j.test }); paintSoon() } catch (e) { } return r;
    }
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
  const fileOf = async name => { const r = await F0("/qa/fixtures/" + name, { cache: "no-store" }); if (!r.ok) throw new Error("No fixture " + name); const b = await r.blob(); return new File([b], name, { type: b.type || (/\.pdf$/.test(name) ? "application/pdf" : /\.png$/.test(name) ? "image/png" : "image/jpeg") }) };
  const putFiles = (input, files) => { const dt = new DataTransfer(); files.forEach(f => dt.items.add(f)); input.files = dt.files; input.dispatchEvent(new Event("change", { bubbles: true })) };
  const inputFor = async slot => {
    if (slot === "renewal") { A().go("start"); await sleep(300); return document.querySelector("#impFile2") || document.querySelector("#renFile") }
    if (slot === "floor") { A().go("floor"); await sleep(400); return document.querySelector('#v-floor input[data-pmfile="plan"]:not([capture])') }
    A().go("submit"); await sleep(500);
    return document.querySelector(`input[data-myfile="${slot}"]`) || [...document.querySelectorAll("input[data-myfile]")].find(i => CANON(i.dataset.myfile) === slot) || null;
  };
  async function useFixture(slot, name, input) {
    const truth = await truthOf(name).catch(() => null);
    ACTIVE = { name, at: Date.now(), truth }; UPLOADED.push({ slot, name, at: Date.now() });
    const el = input || await inputFor(slot); if (!el) throw new Error(`No upload box for “${slot}” on this screen.`);
    const n0 = slot === "floor" ? PM().S().floors.length : 0;
    putFiles(el, [await fileOf(name)]);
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
  async function fillScenario(id) {
    const s = await getJSON(`/qa/scenarios/${id}.json`), t0 = +sessionStorage.getItem("sd-qa-t0") || Date.now(), steps = [];
    const step = (what, x) => { steps.push({ what, ms: Date.now() - t0, ...(x || {}) }); say(`${id}: ${what}…`) };
    await until(() => A() && A().d && T() && PM(), 20000);
    if (s.builtin) {
      step("built-in sample"); window.SDTEST.load(s.builtin);
      await until(() => !A().looking, 20000); await sleep(1500);
    } else {
      const base = s.base ? (await getJSON(`/qa/scenarios/${s.base}.json`)).answers : {};
      const ans = { ...base, ...(s.answers || {}) }; for (const k of Object.keys(ans)) if (ans[k] === null) delete ans[k];
      const ROWS = new Set(["team", "vend", "tveh", "ll", "ex", "dev", "changes"]);
      const first = ["mode", "started", "ack", "introSeen"];
      for (const k of first) if (k in ans || k === "introSeen") A().answer(k, k === "introSeen" ? true : ans[k]);
      if (s.renewal) { step("bringing in last year's plan", { fixture: s.renewal }); const r = await useFixture("renewal", s.renewal); steps[steps.length - 1].ok = r.ok }
      step("answers");
      const blank = k => { const v = A().d[k]; return v === undefined || v === null || v === "" || (Array.isArray(v) && !v.filter(x => x && Object.values(x).some(Boolean)).length) };
      for (const [k, v] of Object.entries(ans)) {
        if (first.includes(k)) continue; if (s.fillBlanksOnly && !blank(k) && !(s.answers && k in s.answers)) continue;
        if (s.fillExclude && s.fillExclude.some(re => new RegExp(re).test(k)) && !(s.answers && k in s.answers)) continue;
        if (ROWS.has(k) || Array.isArray(v)) A().rows(k, v); else if (v && typeof v === "object") { A().d[k] = JSON.parse(JSON.stringify(v)); A().save() } else A().answer(k, typeof v === "number" ? String(v) : v);
      }
      for (const [k, v] of Object.entries(s.rows || {})) A().rows(k, v);
      for (const k of Object.keys(s.answers || {})) if (s.answers[k] === null && A().d[k] !== undefined) A().answer(k, "");
      for (const u of s.uploads || []) { step("upload " + u.fixture); await useFixture(u.slot, u.fixture) }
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
    LOG.load = { id, ms: Date.now() - t0, steps, at: new Date().toISOString() };
    try { sessionStorage.setItem("sd-qa-last", JSON.stringify(LOG.load)) } catch (e) { }
    say(`${id} loaded in ${(LOG.load.ms / 1000).toFixed(1)} s. Running checks…`);
    const rep = await runChecks({ scenario: id });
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
    const P = window.planProgress(), C = open(), needed = C.filter(c => c.lvl === "stop"), worth = C.filter(c => c.lvl === "fix");
    const scr = A().qa.screens(), steps = {};
    scr.forEach((s, i) => { if (A().qa.skip(i)) return; (steps[s.gi] = steps[s.gi] || { screens: 0, done: 0 }).screens++; if (window.screenDone(i)) steps[s.gi].done++ });
    const byStep = {}; for (const c of needed) { const g = A().stepOfKey(c.k); (byStep[g] = byStep[g] || []).push(c.t) }
    return { pct: P.pct, parts: P.parts, needed: needed.length, worth: worth.length, neededItems: needed.map(c => ({ k: c.k, t: c.t, step: A().stepOfKey(c.k) })), worthItems: worth.map(c => ({ k: c.k, t: c.t })), steps, neededByStep: byStep };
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
      const need = 20 * Math.ceil(0.8 * (beds + recv)), c = String(d.cooled || ""), whole = /entire/i.test(c) || d.genCover === "Entire facility", has = num(c), meets = whole || has >= need, f = flagged(/cool/i);
      add("Rules", meets ? !f.some(c2 => /sq|square|cool/i.test(c2.t) && c2.lvl === "stop") : f.length > 0, `cooled area: ${whole ? "entire facility" : has + " sq ft"} for ${beds} beds${recv ? " + " + recv + " evacuees" : ""} (needs ${need}) ${meets ? "is not flagged" : "is flagged"}`, f.map(c2 => c2.t).join(" | "));
    }
    add("Rules", /81\s*°?\s*F/.test(all) && /96 hours/.test(all), "the plan states 81°F and 96 hours");
    if (d.receive === "No") {
      const EV = /evacuees? from (other|another)|additional residents|receive (up to )?\d+ (extra|additional)|receiv\w* (their|the other facility's|each other's) residents/i;
      const ev = T0.filter(x => EV.test(x.text)).map(x => { const m = x.text.match(EV); return x.src + ": “…" + x.text.slice(Math.max(0, m.index - 30), m.index + 60).replace(/\s+/g, " ") + "…”" });
      add("Rules", !ev.length, "receiving No: no evacuee wording", ev.join(" | "));
      let areas = []; try { areas = PM().S().floors.flatMap(f => (f.areas || []).map(a => a.kind || a.t || a.name)).filter(a => /additional|extra|evacuee/i.test(String(a))) } catch (e) { }
      add("Rules", !areas.length && !document.querySelector('[data-pmmap="additional"]'), "receiving No: no additional-residents area or map", areas.join(", "));
    }
    const V = (d.tveh || []).filter(v => v && (v.vm || v.seats));
    if (V.length) {
      const seats = V.reduce((t, v) => t + num(v.seats), 0), people = beds + recv, f = flagged(/seat|per trip|residents per/i);
      add("Rules", seats >= people ? !f.length : f.length > 0, `vehicles: ${seats} seats for ${people} people (${beds} beds${recv ? " + " + recv : ""}) ${seats >= people ? "is not flagged" : "is flagged"}`, f.map(c => c.t).join(" | "));
      if (V.every(v => v.src === "Owned by us")) { const g = flagged(/transportation agreement|transport.*agreement/i); add("Rules", !g.length, "owned vehicles only: no signed transport agreement asked for", g.map(c => c.t).join(" | ")) }
    }
  }
  function dates(add) {
    const d = A().d, td = today(), soon = addDays(td, 60), L = [];
    const put = (name, s, e) => { if (s || e) L.push({ name, s: s || "", e: e || "" }) };
    put("Receiving facility 1" + (d.host1 ? ` (${d.host1})` : ""), d.host1Date, d.host1Exp); put("Receiving facility 2" + (d.host2 ? ` (${d.host2})` : ""), d.host2Date, d.host2Exp);
    put("Transportation" + (d.transName ? ` (${d.transName})` : ""), d.transDate, d.transExp);
    for (const v of d.vend || []) if (v && v.org) put(`${v.role || "Vendor"} (${v.org})`, v.date, v.exp);
    const yr = x => +String(x).slice(0, 4), okY = x => !x || (yr(x) >= 2000 && yr(x) <= +td.slice(0, 4) + 10);
    for (const x of L) {
      const order = !(x.s && x.e) || x.s < x.e, yrs = okY(x.s) && okY(x.e);
      add("Dates", order && yrs, `${x.name}: ${x.s ? "signed " + fd(x.s) : "no signing date"}${x.e ? ", expires " + fd(x.e) : ""}${order ? "" : " (signed after it expires)"}${yrs ? "" : " (implausible year)"}`);
      if (x.e && x.e < td) { const f = open().filter(c => c.lvl === "stop" && /ran out|expired/i.test(c.t) && c.t.toLowerCase().includes((x.name.match(/\(([^)]+)\)/) || [, ""])[1].toLowerCase().slice(0, 12))); add("Dates", f.length > 0 && f.every(c => /ran out on/i.test(c.t)), `${x.name}: ran out ${fd(x.e)}, so it's needed and in the past tense`, f.map(c => c.t).join(" | ") || "no needed item found") }
      else if (x.e && x.e <= soon) { const f = open().filter(c => c.lvl === "stop" && c.t.toLowerCase().includes((x.name.match(/\(([^)]+)\)/) || [, ""])[1].toLowerCase().slice(0, 12))); add("Dates", f.length > 0, `${x.name}: expires ${fd(x.e)}, within 60 days, so it's needed`, f.map(c => c.t).join(" | ") || "no needed item found") }
    }
    const pairs = L.filter(x => x.s && x.e).map(x => x.s + "|" + x.e), dupP = pairs.filter((p, i) => pairs.indexOf(p) !== i);
    add("Dates", !dupP.length, "no two agreements share the same signed and expiration dates", [...new Set(dupP)].join(", "), "warn");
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
        const rz = R.filter(r => rn.has(r.area) || r.zone === z.id), pri = rz.filter(r => r.kind === "primary"), sec = rz.filter(r => r.kind === "secondary"), reach = (z.exits || []).length;
        add("Floor plan", pri.length > 0, `${nm} · ${z.name}: has a primary route`);
        if (reach >= 2) add("Floor plan", sec.length > 0 && sec.every(s => !pri.some(p => p.exit === s.exit)), `${nm} · ${z.name}: has a secondary route to a different exit`, sec.map(s => s.exit).join(",") + " vs " + pri.map(p => p.exit).join(","));
      }
      try { const Tp = PM()._topo && PM()._topo[PM().topoKey(f)]; if (Tp && PM().crosses) { const bad = R.filter(r => (r.pts || []).slice(1).some((q, j) => PM().crosses(Tp, r.pts[j], q))); add("Floor plan", !bad.length, `${nm}: no route goes through a wall`, bad.map(r => r.area + " " + r.kind).join(", ")) } } catch (e) { }
      const meet = (f.pins || []).filter(p => /meet/i.test(p.t));
      if (meet.length) add("Floor plan", i === 0, `${nm}: meeting point is on the ground floor only`);
    }
    try { const n = PM().MAPS_ON().length * F.filter(f => f.img).length, lab = [...document.querySelectorAll("button,a")].map(b => b.textContent).find(t => /Download all/i.test(t)); if (lab) { const m = lab.match(/(\d+)/); add("Floor plan", !m || +m[1] === n, `"Download all" says ${m ? m[1] : "?"} maps; there are ${n}`) } } catch (e) { }
    const outs = F.reduce((t, f) => t + (f.exits || []).filter(e => !e.stair && !e.inside).length, 0), fx = num(A().d.fireExits);
    if (A().d.fireExits) add("Floor plan", fx === outs, `fire safety plan exits (${fx}) match the outside exits on the maps (${outs})`);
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
    await sleep(6000); const b = snapshot(); ifr.remove();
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
      window.guideGo(gi0); await sleep(320); const g = A().curGi(); if (g < 0) continue;
      const el = document.querySelector("#gaps .thisstep"), t = el ? el.textContent : "", m = t.match(/(\d+) needed/), shown = m ? +m[1] : /Nothing needed/.test(t) ? 0 : null;
      const n = R.neededItems.filter(c => c.step === g).length; if (shown !== null && shown !== n) bad.push(`step ${g + 1} (${location.hash.slice(1)} screen): shows ${shown}, model ${n}`);
      const later = [...document.querySelectorAll("#gaps li:not(.soon):not(.thisstep)")].filter(li => { const b = li.querySelector("[data-go]"); return b && A().stepOfKey(b.dataset.go) > g }); if (later.length) wrong.push(`step ${g + 1} (${location.hash.slice(1)} screen): ${later.map(li => `“${li.textContent.trim().slice(0, 70)}” (step ${A().stepOfKey(li.querySelector("[data-go]").dataset.go) + 1})`).join(", ")}`);
    }
    add("Readiness", !bad.length, "each step's “This step: N needed” equals the model", bad.join("; "));
    add("Readiness", !wrong.length, "“This step” lists hold only that step's items (later ones are under Coming up)", wrong.join("; "));
    A().go("submit"); await sleep(600);
    const sub = (document.querySelector(".scheck") || {}).innerText || "", ms = sub.match(/(\d+) things? needed/), SM = window.__sendModel || null;
    if (SM) { R.neededAll = SM.need; R.worthAll = SM.worth; R.sendList = SM.notReady; const aiOpen = SM.ai !== "ok"; add("Readiness", (R.pct === 100) === (SM.need === 0 && !aiOpen), `100% ⇔ nothing needed (now ${R.pct}%, ${SM.need} needed: ${SM.rules} from answers, ${SM.reviewer} from the reviewer, ${SM.notReady.length} documents or maps${aiOpen ? "; reviewer check not finished" : ""})`, SM.notReady.join(", ")); add("Readiness", ms ? +ms[1] === SM.need : SM.need === 0, `Review & send shows ${ms ? ms[1] : 0} needed, the model ${SM.need}`) }
    const W = sub.match(/(\d+) (?:things? )?worth fixing/); if (W) add("Readiness", +W[1] === R.worth, `Review & send worth fixing ${W[1]} = model ${R.worth}`);
    A().go(view0); await sleep(300);
    return R;
  }
  function expectedChecks(add, sc, R, T0, acc) {
    const E = (sc && sc.expected) || {}; if (!sc) return;
    if (E.pct != null) add("Scenario", R.pct === E.pct, `${sc.id}: progress ${R.pct}% (expected ${E.pct}%)`);
    if (E.pctMax != null) add("Scenario", R.pct <= E.pctMax, `${sc.id}: progress ${R.pct}% (expected at most ${E.pctMax}%)`);
    if (E.pctMin != null) add("Scenario", R.pct >= E.pctMin, `${sc.id}: progress ${R.pct}% (expected at least ${E.pctMin}%)`);
    if (E.needed != null) add("Scenario", R.needed === E.needed, `${sc.id}: ${R.needed} needed (expected ${E.needed})`, R.neededItems.map(c => c.t).join(" | "));
    if (E.worth != null) add("Scenario", R.worth === E.worth, `${sc.id}: ${R.worth} worth fixing (expected ${E.worth})`, R.worthItems.map(c => c.t).join(" | "));
    const O = open().map(c => c.t);
    for (const re of E.mustFlag || []) add("Scenario", O.some(t => new RegExp(re, "i").test(t)), `${sc.id}: an open item matches /${re}/`, O.slice(0, 6).join(" | "));
    for (const re of E.mustNotFlag || []) { const m = O.filter(t => new RegExp(re, "i").test(t)); add("Scenario", !m.length, `${sc.id}: no open item matches /${re}/`, m.join(" | ")) }
    const all = T0.map(x => x.text).join("\n");
    for (const re of (E.text || {}).must || []) add("Scenario", new RegExp(re).test(all), `${sc.id}: the plan text has /${re}/`);
    for (const re of (E.text || {}).mustNot || []) { const m = all.match(new RegExp(re, "i")); add("Scenario", !m, `${sc.id}: the plan text has no /${re}/`, m ? m[0] : "") }
    if (E.accuracy) { const bad = acc.filter(x => !x.ok); add("Scenario", acc.length > 0 && !bad.length, `${sc.id}: every value read from the test files matches its truth (${acc.length - bad.length}/${acc.length})`, bad.map(x => `${x.label}: expected ${x.want || "blank"}, got ${x.got || "blank"}`).join(" | ")) }
    if (E.reviewer) { const r = A().d.aiReview, c = r && r.cnt, unrec = MISS.filter(m => m.task === "review").length; add("Scenario", !unrec && !!c && (c.stop || 0) === E.reviewer.needed && (c.fix || 0) === E.reviewer.worth, `${sc.id}: AI reviewer ${unrec ? "answers not recorded for Replay" : c ? `${c.stop || 0} needed / ${c.fix || 0} worth fixing` : "hasn't run"} (expected ${E.reviewer.needed} / ${E.reviewer.worth})`, MISS.filter(m => m.task === "review").length ? `${MISS.filter(m => m.task === "review").length} reviewer answers aren't recorded for Replay` : "") }
  }
  async function probes(add, sc) {
    for (const p of (sc && sc.probes) || []) {
      const keep = {}; for (const k of Object.keys(p.set)) keep[k] = A().d[k];
      for (const [k, v] of Object.entries(p.set)) A().answer(k, String(v)); await sleep(200);
      const O = open().map(c => c.t), lab = Object.entries(p.set).map(([k, v]) => `${k}=${v}`).join(", ");
      for (const re of p.mustFlag || []) add("Scenario", O.some(t => new RegExp(re, "i").test(t)), `${sc.id}: with ${lab}, an open item matches /${re}/`);
      for (const re of p.mustNotFlag || []) add("Scenario", !O.some(t => new RegExp(re, "i").test(t)), `${sc.id}: with ${lab}, no open item matches /${re}/`);
      for (const [k, v] of Object.entries(keep)) A().answer(k, v == null ? "" : v); await sleep(200);
    }
  }

  let LAST = null;
  async function runChecks(opts = {}) {
    const t0 = Date.now(), lines = [], perf = {};
    const add = (group, ok, text, detail, kind) => lines.push({ group, ok: !!ok, text, detail: detail || "", kind: kind || (ok ? "pass" : "fail") });
    const scId = opts.scenario || (ACC() && ACC().scenario && ACC().scenario()) || ""; let sc = null;
    if (scId) try { sc = await getJSON(`/qa/scenarios/${scId}.json`) } catch (e) { }
    say("Running checks…");
    await probes(add, sc);
    if (opts.review || (sc && sc.expected && sc.expected.reviewer)) { const t1 = Date.now(); try { A().rev.run(); await until(() => A().rev.state() !== "running", 120000, 300) } catch (e) { } perf.reviewerMs = Date.now() - t1 }
    const R = await readinessChecks(add, sc);
    const T0 = textScan(add, (R.neededAll ?? R.needed) === 0); rules(add, T0); dates(add); await floorChecks(add, sc); routeChecks(add); lookupChecks(add);
    const acc = await accuracy(); for (const x of acc) add("Extraction", x.ok, `${x.fixture} · ${x.label}: ${x.ok ? x.got : `expected ${fd(x.want) || "blank"}, got ${fd(x.got) || "blank"}`}`);
    expectedChecks(add, sc, R, T0, acc);
    if (opts.stability !== false) await stability(add);
    network(add, perf);
    const nav = performance.getEntriesByType("navigation")[0];
    perf.loadMs = nav ? Math.round(nav.loadEventEnd || nav.domComplete) : null;
    perf.requestsOnOpen = ((window.__sdlog && window.__sdlog.req) || []).filter(r => r.at < 8000).length + (performance.getEntriesByType("resource").filter(e => e.startTime < 8000).length);
    perf.savedBytes = (lsGet(KEY) || "").length + (lsGet(KA) || "").length;
    perf.scenarioLoadMs = LOG.load && LOG.load.id === scId ? LOG.load.ms : (() => { try { const l = JSON.parse(sessionStorage.getItem("sd-qa-last") || "null"); return l && l.id === scId ? l.ms : null } catch (e) { return null } })();
    perf.checksMs = Date.now() - t0;
    if (perf.scenarioLoadMs != null) add("Performance", perf.scenarioLoadMs <= 20000, `scenario loaded in ${(perf.scenarioLoadMs / 1000).toFixed(1)} s (limit 20 s)`);
    const ai = { mode: aiMode(), calls: LOG.ai.length, misses: MISS.length, replayed: LOG.ai.filter(x => x.hit && x.mode === "replay").length };
    if (isTest()) add("AI", ai.mode !== "replay" || !MISS.length, `AI ${ai.mode}: ${ai.replayed} answers replayed, ${MISS.length} not recorded`, [...new Set(MISS.map(m => m.task))].join(", "), MISS.length ? "warn" : "pass");
    const fails = lines.filter(l => !l.ok && l.kind === "fail"), warns = lines.filter(l => !l.ok && l.kind !== "fail");
    const head = `Surveyday QA report · ${new Date().toLocaleString("en-US")}\nProject: ${(ACC() && ACC().isTest() ? "TEST " : "") + (A().d.name || "(no name)")}${scId ? " · scenario " + scId : ""}\nResult: ${fails.length ? fails.length + " FAIL" : "all PASS"}${warns.length ? ", " + warns.length + " warning" + (warns.length === 1 ? "" : "s") : ""} · ${lines.length} checks · readiness ${R.pct}%, ${R.needed} needed, ${R.worth} worth fixing\n`;
    const body = [...new Set(lines.map(l => l.group))].map(g => `\n${g}\n` + lines.filter(l => l.group === g).map(l => `  ${l.ok ? "PASS" : l.kind === "fail" ? "FAIL" : l.kind === "info" ? "INFO" : "WARN"}  ${l.text}${l.detail && !l.ok ? `\n        ${l.detail}` : l.kind === "info" && l.detail ? `\n        ${l.detail}` : ""}`).join("\n")).join("\n");
    const pf = `\nPerformance\n  page load ${perf.loadMs ?? "?"} ms · ${perf.requestsOnOpen} requests on open · saved state ${(perf.savedBytes / 1024).toFixed(0)} KB · reviewer ${perf.reviewerMs != null ? (perf.reviewerMs / 1000).toFixed(1) + " s" : "not run"} · autosave ${perf.autosavePosts} posts for ${perf.planWrites} plan writes${perf.scenarioLoadMs != null ? ` · scenario load ${(perf.scenarioLoadMs / 1000).toFixed(1)} s` : ""}`;
    const text = head + body + "\n" + pf + "\n";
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
  let OPEN = false, MSG = "", CONF = null, CHG = null, CI = null;
  const say = m => { MSG = m; paintSoon() };
  let pT = 0; const paintSoon = () => { clearTimeout(pT); pT = setTimeout(paint, 60) };
  function paint() {
    let b = document.querySelector("#qaBtn"); if (!b) { const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st); b = document.createElement("button"); b.id = "qaBtn"; b.type = "button"; b.textContent = "QA"; b.title = "QA tools (admins only)"; document.body.appendChild(b) }
    b.textContent = isTest() ? "QA · TEST" : "QA";
    let p = document.querySelector("#qaP"); if (!OPEN) { if (p) p.remove(); return }
    if (!p) { p = document.createElement("div"); p.id = "qaP"; p.setAttribute("role", "dialog"); p.setAttribute("aria-label", "QA tools"); document.body.appendChild(p) }
    const L = LAST, mode = aiMode(), scs = J["/qa/scenarios/index.json"] || [];
    p.innerHTML = `<header><b>QA tools ${isTest() ? '<i class="qatag">TEST</i>' : ""}</b><button type="button" class="q" data-qa="close" aria-label="Close QA tools">Close</button></header>
<section><h4>Load scenario</h4><select id="qaScn" aria-label="Scenario">${scs.map(s => `<option value="${s.id}">${s.id} · ${esc(s.title)}</option>`).join("") || "<option>Loading…</option>"}</select> <button type="button" class="q pri" data-qa="load">Load</button>
<div class="m">Makes a new TEST project and fills it through the app's own answer, upload and import steps, then runs the checks.</div></section>
<section><h4>This project</h4><button type="button" class="q pri" data-qa="run">Run checks</button><button type="button" class="q" data-qa="copy" ${L ? "" : "disabled"}>Copy report</button><button type="button" class="q" data-qa="acc">Extraction report</button>
${MSG ? `<div class="m" role="status">${esc(MSG)}</div>` : ""}${L ? `<div>${L.ok ? '<span class="p">All checks pass</span>' : `<span class="f">${L.lines.filter(l => !l.ok && l.kind === "fail").length} failing</span>`} <span class="m">· ${L.lines.length} checks · ${esc(new Date(L.at).toLocaleTimeString())}</span></div><pre>${esc(L.text)}</pre>` : ""}</section>
<section><h4>AI in test projects</h4>${["replay", "live", "record"].map(m => `<label style="margin-right:10px"><input type="radio" name="qaai" value="${m}" ${mode === m ? "checked" : ""}> ${m === "replay" ? "Replay (instant, the same every time)" : m === "live" ? "Live" : "Record (live, and keep the answers)"}</label>`).join("")}
<div class="m">${MISS.length ? `${MISS.length} AI answer(s) weren't recorded (${esc([...new Set(MISS.map(m => m.task))].join(", "))}); Replay answers those as “AI not available”.` : "Replay uses recorded answers, then the fixture files' truth."} ${Object.keys(REC).length ? Object.keys(REC).length + " answer(s) recorded this session." : ""}</div>
<button type="button" class="q" data-qa="rerec">Re-record this scenario</button><button type="button" class="q" data-qa="dl">Download replay file</button></section>
<section><h4>Test files</h4><div class="m">In TEST projects every upload box has a “Use test file” list. Uploaded this session: ${UPLOADED.length ? esc([...new Set(UPLOADED.map(u => u.name))].join(", ")) : "none"}.${LOG.mail.length ? `<br>Emails held back (test project): ${LOG.mail.map(m => esc(m.action + (m.to ? " → " + m.to : ""))).join(", ")}` : ""}</div></section>
<section><h4>Test projects</h4><button type="button" class="q" data-qa="dellist">Delete all test projects…</button>${CONF ? `<div class="confirm">${CONF.err ? esc(CONF.err) : CONF.list.length ? `Delete ${CONF.list.length} test project${CONF.list.length === 1 ? "" : "s"}? ${esc(CONF.list.map(x => x.name).join("; "))}<br><button type="button" class="q pri" data-qa="delyes">Delete ${CONF.list.length}</button><button type="button" class="q" data-qa="delno">Cancel</button>` : "There are no test projects."}</div>` : ""}<div class="m">Only projects made by these tools (marked TEST). Real projects can't be removed here.</div></section>
<section><h4>What changed</h4>${CHG ? CHG.slice(0, 4).map(c => `<div><b>${esc(c.date)}</b> ${esc(c.title || "")}<div class="m">${esc((c.areas || []).join(", "))}${c.tests ? " · tests: " + esc(c.tests) : ""}${c.known ? " · known issues: " + esc(c.known) : ""}</div></div>`).join("") : '<span class="m">Loading…</span>'}</section>
<section><h4>Last CI run</h4>${CI ? CI.err ? `<span class="m">${esc(CI.err)}</span>` : `<div>${CI.run ? `<a href="${esc(CI.run.html_url)}" target="_blank" rel="noopener">${esc(CI.run.name)} · ${esc(CI.run.conclusion || CI.run.status)}</a> <span class="m">${esc(new Date(CI.run.updated_at).toLocaleString("en-US"))} · ${esc((CI.run.head_sha || "").slice(0, 7))}</span>` : ""}</div>${CI.sum ? `<div class="m">${esc(CI.sum.passed)} passed, ${esc(CI.sum.failed)} failed in ${esc(Math.round(CI.sum.seconds || 0))} s · commit ${esc((CI.sum.sha || "").slice(0, 7))}</div>${(CI.sum.scenarios || []).filter(s => !s.ok).length ? `<div class="f">Failing scenarios: ${esc(CI.sum.scenarios.filter(s => !s.ok).map(s => s.id).join(", "))}</div>` : ""}${(CI.sum.failures || []).slice(0, 8).map(f => `<div class="m">✗ ${esc(f)}</div>`).join("")}` : ""}` : '<span class="m">Loading…</span>'}</section>`;
  }
  document.addEventListener("click", async e => {
    const t = e.target; if (t.id === "qaBtn") { OPEN = !OPEN; if (OPEN) { scenarios().then(paintSoon).catch(() => { }); loadSide() } return paint() }
    const a = t.dataset && t.dataset.qa; if (!a) return;
    if (a === "close") { OPEN = false; return paint() }
    if (a === "load") { const id = document.querySelector("#qaScn").value; say("Making a test project for " + id + "…"); try { await loadScenario(id) } catch (x) { say(x.message) } return }
    if (a === "run") { await runChecks(); return }
    if (a === "copy" && LAST) { try { await navigator.clipboard.writeText(LAST.text); say("Report copied.") } catch (x) { const ta = document.createElement("textarea"); ta.value = LAST.text; document.body.appendChild(ta); ta.select(); document.execCommand("copy"); ta.remove(); say("Report copied.") } return }
    if (a === "acc") { const r = await accuracy(); say(r.length ? r.filter(x => !x.ok).map(x => `${x.label}: expected ${fd(x.want)}, got ${fd(x.got) || "blank"}`).join(" · ") || `All ${r.length} values match the test files.` : "No test files uploaded in this session."); return }
    if (a === "rerec") { localStorage.setItem(AIKEY, "record"); const id = ACC().scenario(); say(id ? "Recording: loading " + id + " again with live AI…" : "Recording is on for this project."); if (id) await loadScenario(id); return }
    if (a === "dl") return downloadCache();
    if (a === "dellist") { try { const r = await F0("/api/admin/?view=tests", { cache: "no-store" }), j = await r.json(); CONF = r.ok ? { list: j.projects || [] } : { err: j.error || "Couldn't list test projects.", list: [] } } catch (x) { CONF = { err: "Couldn't reach the server.", list: [] } } return paint() }
    if (a === "delno") { CONF = null; return paint() }
    if (a === "delyes" && CONF) { const ids = CONF.list.map(x => x.id), cur = ACC().projId(); const r = await F0("/api/admin/", { method: "POST", headers: { "content-type": "application/json", "x-surveyday": "1" }, body: JSON.stringify({ action: "delete-tests", ids }) }), j = await r.json().catch(() => ({}));
      CONF = null; say(r.ok ? `Deleted ${j.deleted} test project${j.deleted === 1 ? "" : "s"}.` : j.error || "Couldn't delete them."); if (r.ok && ids.includes(cur) && ACC().forgetLocal) return ACC().forgetLocal(); return }
  });
  document.addEventListener("change", e => { if (e.target.name === "qaai") { localStorage.setItem(AIKEY, e.target.value); say("AI: " + e.target.value) } });
  async function loadSide() {
    try { CHG = await getJSON("/qa/changes.json") } catch (e) { CHG = [] }
    try {
      const [runs, sum] = await Promise.all([F0("https://api.github.com/repos/ajgallo96/surveyday/actions/runs?branch=main&per_page=1").then(r => r.ok ? r.json() : null).catch(() => null), F0("https://raw.githubusercontent.com/ajgallo96/surveyday/qa-results/summary.json", { cache: "no-store" }).then(r => r.ok ? r.json() : null).catch(() => null)]);
      CI = { run: runs && runs.workflow_runs && runs.workflow_runs[0], sum }; if (!CI.run && !CI.sum) CI = { err: "No CI results yet." };
    } catch (e) { CI = { err: "Couldn't reach GitHub." } }
    paintSoon();
  }

  /* "Use test file" next to every upload box, in test projects only */
  let FIX = null;
  /* the upload boxes use their own ids (x_lic, x_sg_host1, x_sg_vend_<name>…); fixtures name the kind of document */
  const CANON = id => { id = String(id || ""); return /^x_lic|^license$/.test(id) ? "license" : /host/.test(id) ? "host" : /trans/.test(id) ? "transport" : /_vend_|^vendor$/.test(id) ? "vendor" : /eecp_?let|eecpl/.test(id) ? "eecp_letter" : /fire_?let|firel/.test(id) ? "fire_letter" : id.replace(/^x_/, "") };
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
    ai: { get mode() { return aiMode() }, set: m => localStorage.setItem(AIKEY, m), get misses() { return MISS.slice() }, get recorded() { return { ...REC } }, download: downloadCache } };
  paint(); pickers();
  /* a scenario's new test project has just opened: fill it */
  (async () => {
    let after = null; try { after = JSON.parse(sessionStorage.getItem("sd-qa-after") || "null"); sessionStorage.removeItem("sd-qa-after") } catch (e) { }
    if (after && after.scenario && isTest()) { OPEN = true; paint(); try { await fillScenario(after.scenario) } catch (e) { say("Loading the scenario stopped: " + e.message) } }
  })();
})();
