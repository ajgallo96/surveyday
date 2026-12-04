# QA tools and automated tests

Everything here is for admins and for CI. Customers never download any of it: the builder loads `qa/qa.js` only
after the server says the signed-in account is an admin (`ADMIN_EMAILS`).

## A manual or AI test round (about 20 minutes)

1. Sign in with an admin account and press **QA** (bottom left).
2. **Last CI run** shows what the robots already found; **What changed** says what the last deploys touched. Start
   with the failing scenarios there.
3. **Load scenario** → pick one → it makes a new project marked **TEST**, fills it through the app's own answer,
   upload and import steps, then runs the checks. Each scenario loads in under 20 seconds.
4. Look around the plan as a customer would. Change things, upload with **Use test file ▾** (beside every upload
   box in a TEST project), then **Run checks** and **Copy report**: the plain-text report pastes straight into chat.
5. When done: **Delete all test projects** (asks first, lists them; real projects can't be removed there).

Test projects are never enrolled in reminders and never email anyone (the server refuses; the panel lists what
would have been sent). They don't count toward the project limit or the admin contact list. They open through
exactly the same code as real projects.

## What "Run checks" checks

Readiness (header, ring, Overview cards, each step's "This step" count and list, Review & send, 100% ⇔ nothing
needed), the generated plan text (placeholders, `undefined`/`NaN`/`Invalid Date`, `..`, `(s)`, `a 8`, repeated list
items, duplicate section numbers, field names, ALL-CAPS names), the rules (fuel hours by bed count, cooled area,
81°F/96 h, receiving No, seats vs people, owned vehicles), agreement dates, the floor plan (exits, zones, primary and
secondary routes, routes through walls, meeting point, map count, fire-plan exits), routes (shared roads, 2× length,
bridges), lookup sanity, stability (the project opened again in a hidden frame: zero saved changes), network and
console (API status counts, redirected POSTs, 4xx/5xx, errors) and performance (load time, requests on open, saved
size, reviewer time, autosaves per edit). In the browser console: `__qa.runChecks()`, `__qa.getReadiness()`,
`__qa.snapshot()`, `__qa.diff(a, b)`, `__qa.loadScenario("S05")`, `__qa.useFixture("license", "ahca-license.pdf")`.

## AI in test projects: Replay, Live, Record

- **Replay** (default): recorded answers from `qa/replay/cache.json` (and any recorded on the live site), then the
  fixture's truth file for documents and floor plans. An answer that isn't recorded is treated as "AI not available",
  the same every time, and the report counts it.
- **Live**: the real models, for one action at a time (3 minutes), after a confirm that says "This uses AI credits". CI always uses Replay and fails on any live call.
- **Record**: live, and every answer is kept. On mysurveyday.com: QA → Record → **Re-record this scenario**, then
  **Download replay file** and commit it as `qa/replay/cache.json`. Regressions then show up as diffs.

## Files

| Path | What |
|---|---|
| `qa/qa.js` | the QA panel, `window.__qa`, Run checks, Replay |
| `qa/scenarios/*.json` | S01–S13, each fully explicit (no sample data). Rebuild with `python3 qa/tools/make_scenarios.py` |
| `qa/fixtures/*` | test documents and floor plans, each with `<name>.truth.json`. Rebuild with `python3 qa/tools/make_fixtures.py` |
| `qa/regulations.json` | every citation id, its class (REGULATION / COUNTY / SITE POLICY) and source. Rebuild with `python3 qa/tools/make_regulations.py`; `tests/regulations.test.mjs` checks the app matches |
| `qa/changes.json` | "What changed" in the panel: add an entry with every deploy |
| `qa/replay/cache.json` | recorded AI answers |
| `tests/e2e/*.py` | the end-to-end suites; `scenarios.py` runs S01–S13, `qa_tools.py` the tools themselves |
| `tests/run_all.sh` | everything, in parallel (about 5 minutes); results in `qa-out/summary.md` |
| `.github/workflows/qa.yml` | CI on every push and pull request; the summary goes to the `qa-results` branch for the panel |

## Rules

- **Every bug fix ships with a test that fails before the fix and passes after.** Put it in the suite for that area
  (or `qa_tools.py` → `regress`). CI fails on any failing scenario check; there is no allow-list.
- Keep `qa/changes.json` current: date, areas touched, tests added or changed, known issues.
- To make a failing CI block production: Vercel → Project → Settings → Deployment Checks → add the GitHub check
  **QA / all tests**.

## Regression tests for bugs already fixed

| Bug | Test |
|---|---|
| One primary button per screen | `overhaul.py` nav |
| Navigation order forward and back | `overhaul.py` nav; `scenarios.py` (Continue then Back on every scenario) |
| A new project copied the open one during a pending save | `integrity.py` create |
| Opening a project changed saved data | `integrity.py` reopen; `scenarios.py` (two reloads, zero diff) |
| Reminders: opt-in, a removal sticks, deleting a project removes its enrollment | `trust.py` reminders |
| "Email me Surveyday news" started checked | `trust.py` news; `polish.py` small; `overhaul.py` also |
| Room names drawn twice on plans with printed names | `polish.py` labels |
| Exits accepted on inside walls | `trust.py` plan |
| The county's "no sketch available" picture accepted as a plan | `launch.py` sketch |
| Clean-up removed outer walls | `trust.py` walls |
| C-8 waited to call 911; C-9 told staff to lock rooms | `qa_tools.py` regress |
| 3.6 text when receiving = No | `trust.py` text; `launch.py` maps |
| Floor plan Skip → Location map | `trust.py` plan; `overhaul.py` mark |
| Deleting a project landed on another project instead of the list | `launch.py` delete |
