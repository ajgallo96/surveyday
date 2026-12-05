# Overnight build: CEMP Builder quality and flow overhaul

Each entry: what changed, why, and how it was verified.

## Fix pass 4 (Dec 4, 2026): one count, transport template, location map, renewal prompt, citations
- One count: every document that isn't ready and every file the plan still needs is a NEEDED item with its reason and citation, on the same list as the answers and the reviewer's needed findings. Review & send, the step panels (now including the reviewer's findings), the header, ring, step bar and getReadiness() all read it; 100% exactly when it's empty, and a complete plan ticks every step. A document whose only gap is already a needed item (a host not named, a staff driver's signature) isn't counted twice. The evacuation log's destination is written in during the event, so it never holds the log back.
- QA: "page matches model" compares the Review & send LIST with the model's, checks the step panels add up to it, the step bar agrees with the header, and every needed item cites a regulation or the county. Every runChecks line carries a citation id and class.
- Transport agreement is filled from the vehicle cards (company, address, dispatch phone, seats, vehicles): no "Still blank".
- Location map is ready once the street map shows the facility; entrance, access road and parking are recommended; opening it never changes the count; it only says markers were placed for you when they were.
- Renewal: lessons learned are needed until an event is edited this year or "Reviewed for this year (no new events)" is confirmed (dated).
- AI outage: a failed check reads "The AI check couldn't run right now. Your plan is still complete. Try the check later." QA panel "Simulate AI outage" (test projects): AI calls fail like a billing error, the admin alert fires (badge, server alert, one email).
- Citations: alternate administrator → Form 1.7; plan developer → Form 1.9; fire plan file → Form 5.6 with PBC Fire Rescue's procedure as the county citation; EECP file → Form 5.7; staff vehicle agreement labelled county reviewer practice (no published document), still needed.
- Small: Review & send sections use the full width again (a stray closing tag had pushed Print & sign into a 44 px column); map counts follow the plan; site policy never says "must"; imported dates show their whole source line; the QA badge clears after a scenario loads; the shared-dates warning only fires when an import may have copied dates.
- Tests: tests/e2e/pass4.py (onecount, locmap, lessons, transport, citations, small); qa_tools "Simulate AI outage"; scenario expectations for S02–S05, S08 (no transport or location map gaps) and S09 (lessons learned probe).

## Fix pass 3 (Dec 4, 2026): AI outages, county corrections, routes, polish
- Check your plan: the needed and worth-fixing items are listed under the count (same model, same order); "Review them" and every "Go there" highlight the item they name (route findings highlight that host's route line; upload items their row).
- AI outage never blocks a plan (site policy: the reviewer isn't a regulation): 0 needed reaches 100% whether the check ran, failed or is out of credit; "The AI check couldn't run right now. Your plan is still complete. Try the check later." Document and room reading fall back to typing with a clear message. Billing/credit errors are recognised on the server, kept for the admin (QA button turns "AI DOWN", banner with the provider's text) and emailed once every 6 hours.
- County (PBC OEM Online CEMP Portal New User Guide, "Palm Beach County Expectations", and the Healthcare CEMP page): contracts can't expire within 60 days of the planned submission (NEEDED, PBC-60) for host, transport, vendor and staff vehicle agreements and the fire plan approval; an agreement with no expiration is assumed to last a year from signing and Dates shows that date; two receiving facilities of the same license type (PBC-mutual); primary and alternate routes to each host (PBC-routes); lessons learned reviewed each renewal (PBC-lessons); each signed agreement or approval needs its file or "I'll attach it in the county portal" (PBC-uploads); a clear vertical succession (PBC-chain). Reclassified as site policy: "works at the facility", "names this facility and address", county food/water amounts above the 3-day minimum (Form 3.3.2 stays a regulation), location map markers.
- Routes: each host's routes are built to its own geocode and checked: they must end within 0.2 mi of it, and the primary can't run over 1.6× the straight-line distance unless the person says why. "The alternates avoid the primary's roads" only appears when that check passes. Test projects' map-service replay gives each address its own point and each destination its own roads.
- 2.2.5: every entry reads "[name], n.n miles [direction]"; railroad directions are kept from the lookup; a typed entry without a direction asks for it. The sample's and scenarios' road distances are geometrically consistent.
- Maps: the drawn maps never hold Continue back unless the plan receives evacuees and nothing shows where they'll stay; Continue says "Optional" instead. The location map is needed for the building on the street map; entrance, road and parking markers are recommended. "Download all N" counts every page.
- Print & sign names the actual signers (each host, the transport contractor, each staff driver; none for facility-owned vehicles). The staff vehicle agreement says exactly what's left (signing and its date) instead of a generic "Still needed".
- QA tools: readiness lines and items carry citation id and class; the Dates check uses the app's county 60-day rule against the planned submission; imported dates show their source line on hover; the panel doesn't reopen after a scenario loads (the button shows progress); What changed and Last CI run load with timeouts; the Delete / Cancel choice scrolls into view; slow public map services answer "unavailable" at once in test projects.
- Tests: tests/e2e/pass3.py (boxes, outage, county, text225, maps, print, routes), plus updated launch, polish, trust and overhaul expectations for the new policies.

## Fix pass 2 (Dec 4, 2026): regulatory accuracy, vehicle types, AI cost
Every change traces to Rule 59A-36.019 / Form 3180-5006, Rule 59A-36.025, Palm Beach County OEM / Fire Rescue, or is labelled site policy.
- Citations: `qa/regulations.json` (generated by `qa/tools/make_regulations.py`) is embedded as `REGS`. Every check, report line and reviewer finding carries an id and a class. SITE items can't be NEEDED and read "Recommended:". The reviewer may say "stop" only with a rule, form or county basis.
- Renewal import: a deterministic date reader (no AI) per vendor row with the source line kept; reversed dates are flagged, not called expired; "Added N" matches "Add N".
- Vehicles: contracted company / staff-owned / facility-owned. Agreement only for contracted; a signed staff agreement per staff driver; none for facility-owned. Seats < residents asks for trips and an evacuation-time estimate (never blocks on seats alone).
- Readiness: NEEDED maps are location, routes and (when receiving) evacuee area; "This step" lists only that step and its count matches; one shared model for Review & send.
- Routes: branch routes cover every hall in a zone; stair-door route ends aren't counted as wall crossings.
- HFRS: the screenshot (or "I'll attach it in the county portal") is NEEDED; "Registered: Yes" alone isn't enough.
- Text: 2.2.2 FEMA data, real miles in 2.1/2.2.5/3.5.2.2, 6-hour report and 24/7 contact, 48-hour Field Office report and log, 30-day training and modifications, EECP 81°F/96 h, 20 sq ft at 80% of beds, 48/72/96 h fuel, natural gas, resupply, CO alarm. County named "Palm Beach County Office of Emergency Management (OEM)". Resident notice only for new plans or changes; proof of approval to AHCA within 30 days.
- Performance: the reviewer yields between sections (fixed a race this introduced when two workers emptied the queue); Overpass uses 3 mirrors and shows "Couldn't reach the map service · Try again".
- AI cost: no reviewer on open or navigation; re-check only on "Check my plan" or once on Review & send if changed, at most every 10 min; extraction cached by hash; per-task model via env; usage logged per day; test projects default to Replay, Live is a per-action confirm "This uses AI credits", $2/day test budget; CI fails on any live call.
- QA tools: S01–S13 fully explicit (no sample data), S07 facility-owned, S13 staff-owned; known-failures list removed so CI can't pass while a scenario fails.
- Tests: `tests/regulations.test.mjs` (citations table, SITE never NEEDED, date reader, Added N, AI-cost rules, map retry); scenarios.py checks zero AI calls on open, navigation and reload.

## Testability pass (Dec 3, 2026)
- Admin QA tools (`qa/qa.js`), loaded only for admin accounts. They add a QA panel with: Load scenario (S01–S12), Run checks, Copy report, Use test file, Delete all test projects, What changed, Last CI run and AI Replay/Live/Record. They also expose `window.__qa`.
- Test projects carry a TEST flag. They are never enrolled in reminders and never emailed (refused by the server, logged in the panel), and they don't count toward limits or contacts. Real projects can't be bulk-deleted.
- A fixture library (`qa/fixtures`, generated, with truth files) and an extraction accuracy report.
- Run checks, the invariant engine: readiness, plan text, rules, dates, floor plan, routes, lookup, stability, network, console and performance.
- Tests: `scenarios.py` (S01–S12: load ≤ 20 s, known-failure gate, Continue and Back, 2 reloads with zero diff, identical second report) and `qa_tools.py` (the tools, isolation, C-8/C-9).
- `tests/run_all.sh` and `.github/workflows/qa.yml` run everything in parallel. Results are published to the `qa-results` branch for the panel.
- App changes: none visible to customers. The form's answer handler became one shared function. There is a passive request/error log, plus a read-only `?qaframe=1` copy for the stability check.

## Integrity pass (Dec 3, 2026)
- Switching or creating a project waits for pending saves, cancels reviewer and lookup jobs, freezes writes, and starts from an empty plan.
- Opening a plan no longer recomputes routes, re-runs the public-records lookup, migrates answers or recomputes floor-plan zones. Routes are found with "Find routes" or when their inputs change.
- Public records never replace a typed or imported value. A disagreement is shown with "Use the public record" / "Keep mine".
- The importer needs the document's own words for any Yes/No answer and never sets "No" against a stated count.
- Agreements keep the signing date and the expiration separately. Expired agreements are NEEDED, worded in the past tense. A future signing date is rejected. The vendor-list date counts for transportation.
- Routes: geocoding must land in the host's ZIP or city. The overlap check ignores about 700 m at each end. The alternate is capped at 2× the primary. Barrier-island crossings are flagged. "Go there" opens the route editor. Floor-plan corridors merge into one zone, empty zones are removed, and a secondary route to the primary's exit is rejected.
- Generated text rewritten: C-1 to C-11, 3.2.1, 3.4.7, 3.5.4.1, 3.7.4, 4.3, 4.6, 2.1 hazard ratings, 2.2.5 profile. The reviewer receives the rule results and the whole plan.
- Readiness: "This step: N needed" and "Coming up". Step completion counts only NEEDED items. A missing floor-plan map blocks "Nothing needed". An empty vendor list is NEEDED.
- Renewal import: vehicle cards, HFRS, "Last year's CEMP", no empty vendor rows, plain-sentence notes.
- Small fixes, plus /api/remind/status and /list now return 404 instead of 308.
- Tests: tests/e2e/integrity.py (18 checks).

## Phase 1: bugs

| # | Change | Why | Verified |
|---|---|---|---|
| 1 | After the address lookup finishes, every screen re-renders even if the address box still has focus (it used to skip the Overview while focused). The lookup shows each source ticking off: county and property records, FEMA flood zones, ground elevation, roads, fire/police/hospitals, building footprint. | Overview stayed on "Start with your address" until you navigated away. | Browser test with a mocked geocoder: heading and "Up next" changed with no navigation. |
| 2 | Picking an address from the suggestions starts the lookup in the Details look-up box too (Overview already did). | Extra "Look it up" click. | Same autocomplete handler now covers both boxes. |
| 3 | Exits snap to outside walls only (walls no other room or hallway shares); clicking an inside wall says "Exits must be on an outside wall." The plan check fails for any exit on an inside wall (Fix turns it into a plain door). Escape routes target only exits on outside walls. | The Living room route pointed into the Dining room. | Test facility: an "exit" placed on the hallway/living wall fails the plan check; routes still end at real exits. |
| 4 | The AI reviewer receives every uploaded document's file names and the facts read from it (with page), and is told these are verified facts. | It called an uploaded approval date "not in the facility's records". | Prompt and facts reviewed; AI itself can't be called from the test environment. |
| 5 | The "It differs from what you entered…" line is computed live each time the card draws. | It stayed after the user fixed the value. | Test: fixed the typed value; message for that field disappeared. |
| 6 | A value filled from public records gives way to the uploaded approved document automatically, marked "From your fire safety plan" with Undo (shows the old value). Only a value the person typed is kept and flagged. Date mismatches are flagged too, shown as dates. | Looked-up "West Palm Beach" was flagged against the real approval letter. | Test: looked-up value replaced with Undo, no flag; typed value kept and flagged; fixed → flag gone. |
| 7 | Nearby roads: each road appears once; the nearest direction keeps it, other directions take their next road (repeat only if nothing else within 6 miles). | "Military Trl" appeared twice. | Code review of the assignment (global nearest-first); live lookup sources can't be reached from the test environment. |
| 8 | The blank Overview row was Dates (no title or progress). It now reads "Dates and reminders · N of M dates set". | Blank row. | Test: no unlabeled rows. |
| 9 | Every Yes/No question lists Yes first (3 were No/Yes: wheelchairs, electrical equipment, interpreter). | Inconsistent. | grep: no `["No","Yes"]` remain. |
| 10 | EECP and fire plan headings follow the status: "From your EECP (pending approval)", and the card says "Submitted to …, pending approval". | Said "approved" while pending. | Visual check. |
| 11 | License uploads read the expiration with the same reader everywhere (Submit, Dates, import); when the printed text has no labeled date, a license-specific AI reader is used (expiration date only, never guessed). | Expiry stayed "Not entered yet". | Test: text license on Submit fills Dates; image license goes to AI (mocked). |

## Phase 2: flow and calm

| Area | Change | Why | Verified |
|---|---|---|---|
| Guided path | Five steps (Your facility · People & partners · Building & maps · Approvals & dates · Review & send), one question group per screen with Back / Continue, a stepper and "Jump to any section". Each screen titled "Step X of 5 · …". | One clear path instead of nine pages. | Walk through all 10 screens on desktop and phone (guided.py, walk.py). |
| Plan progress | One number ("Plan progress N%") from answers, floor plan, documents and dates; the same in the header, stepper, Overview and panel. Only reaches 100% when everything is complete. | Different screens showed different numbers. | guided.py `progress`: same value on every screen in all three modes; drops below 100% without a floor plan or a date. |
| Start screen | "Start with what you have": drop last year's plan, license, letters, agreements; summary of what was filled. Skip is secondary. | Get prior documents in first. | Walk screenshots. |
| Ask once | Host license #/administrator, vehicles, vendor address/account/quantity, license expiry each asked in one place; documents read them from there. Documents are review-only. Migration moves older projects' answers to the new places. | Facts were asked 2–3 times. | guided.py `once` (no field twice), `readonly` (0 inputs), `migrate` (same progress and documents). |
| Reviewer tone | Levels renamed "Needed before you send" / "Worth fixing" / "Tip"; each check has "Go there"; checks for sections you haven't reached yet are held back; an inline checkmark replaces pop-ups. | Red, alarming lists on a new project. | QA-NOTES pass 2/3. |
| AI review | Runs sections in parallel (4 at a time) with partial results. | Was slow. | Code + mocked run; real AI can't be called from the test environment. |
| Dates | Any entered date counts (no Confirm). One switch "Email me before anything expires"; date changes re-enroll automatically. Calm timeline. | Confirm clicks and several switches. | guided.py `dates`. |
| Location map | Building, access road and main entrance placed automatically from the lookup; map centered on the building. | User had to place everything. | Manual check with lookup data. |
| Floor plan | One-tap room split after a one-space import; exits snap to outside walls; photo or sketch upload with AI tracing; "Place standard equipment for me". | Less drawing. | guided.py `floor`, `exits`. |
| Vocabulary | "Documents ready: X of Y" everywhere; "Answers for the county portal"; intro matches the five steps. | Mixed counts and names. | grep + walk. |
| Account | Terms accepted once per account; news checkbox unchecked; privacy line says what is sent to the AI provider. | Repeated prompts; accuracy. | Walk. |
| Phone / accessibility | Stepper collapses to numbers; no sideways scrolling at 375 px; labels on all inputs; amber text 5.0:1. | Mobile layout broke. | guided.py `mobile`, `a11y`. |

## Phase 3: tests and tools

| Item | Notes |
|---|---|
| tests/e2e/guided.py | 14 suites, 40 checks: three modes, progress parity, lookup refresh, exits, document vs typed values, ask-once, Documents read-only, dates, test email 200/429, admin cleanup, room split, migration, phone, accessibility. |
| tests/ai-review.test.mjs | The review prompt treats "Documents on file" facts as verified. |
| tests/e2e/full_flow.py | Updated for the one reminder switch. |
| Admin › Clean up test data | Lists reminder enrollments and saved projects; "Select test data" ticks only rows that look like tests; removes in bulk after a confirmation. |
| QA-NOTES.md | Three passes; the last had no new notes. |

## Overhaul (Dec 3): one path, one Continue; floor plan becomes "bring your plan, we mark it up"

| Item | Change | Verified |
|---|---|---|
| One screen list | 12 guided screens (1a–5) drive the step bar, bottom bar, "Step X of 5 · screen", checkmarks, progress, Overview and Jump to any section. | overhaul.py `nav` |
| One Continue | Old in-page Back/Next buttons removed from guided screens; exactly one primary-styled button per screen. | `nav`, `phone` |
| Order | Continue/Back follow the list; a step click opens its first unfinished screen; browser Back/Forward use one entry per screen; scroll remembered per screen. | `nav` |
| Deep links | "Go there →" and "Review them" scroll to the field and highlight it; bottom bar offers "← Back to [origin]" at the same scroll position. Reviewer "Open" too. | `links` |
| Review & send | Renamed; plain headings; one "needed before you send" count (plan checks plus current reviewer findings). | `review` |
| Reviewer freshness | Findings hide when their section or any fact they mention changes; "Updating…" while re-checking. | `review` |
| 3a Your floor plan | Upload PDF (page picker, one page per floor), image or phone photo; four finished maps with tags; county sketch (PBC); hand-sketch tips. Automatic straighten, crop and black-on-white, with cleaned/original choice, rotate, crop, reset. Optional AI room names and possible exits. | `floor` |
| 3b Mark up the maps | Exits by tap; routes by 3–6 taps (primary solid / secondary dashed, different exit required, one-tap copy of both routes); brush/rectangle areas with cooled area on record; 10 equipment pins with suggestions that never overlap; checklist; live previews; undo/redo, zoom/pan, hide plan. | `mark` |
| Map output | Four titled sheets (title block, legend, rotatable north arrow, "Not to scale", Appendix E); one PDF plus four portal-named PDFs; one set per floor. | `mark` |
| 3c Location map | Normal guided screen with live status. | `nav`, manual |
| Drawing editor | Removed from the UI; old data still read for migration. | `floor` |
| Migration | Old drawn plans render to a base picture; exits, areas, equipment kept; routes dropped with a one-time note. | `migrate` |
| Also | Transport vehicles (incl. insurer) on 2b; news box unchecked; projects menu no longer closes when it redraws under a click. | `also` |

## Polish pass (Dec 3): routes per zone, found answers, lookup, labels

| Item | Change | Verified (tests/e2e/polish.py) |
|---|---|---|
| Routes per zone | The cleaned plan is read for wall lines, rooms and doorways; rooms are grouped into zones (each hallway with the rooms opening onto it, plus rooms with their own exit door; baths, closets, kitchens and hallways are covered). One-tap "Move a room to another zone". Each zone needs a primary and a secondary to a different exit, or one route when only one exit is reachable. | 8-bed plan: 3 zones, 16 taps |
| Checklist | "Routes: 2 of 4 zones done" | ✓ |
| Copy | Starts at the target room's doorway and joins the original path without crossing walls | ✓ |
| Rendering | Straight segments through the taps, small rounded corners, arrowhead at the exit | no segment crosses a wall line |
| Faded Continue | Explains itself on hover/click ("Trace routes for 2 more zones, or use Skip for now.") and shows the checklist | ✓ |
| Found answers | Continue applies unapplied answers with "Added N answers from … · Undo"; a lasting "N answers added from … · Review them"; file type labels; ALL-CAPS names in normal capitalization | ✓ |
| Address lookup | Document addresses use the same lookup, fill the address box, 20 s limit with "Couldn't finish the lookup · Try again" | 1.0 s with an answer; 20.1 s when the geocoder never answers |
| Room labels | AI-read (printed) names aren't drawn again; "Show room names on the map" toggle | ✓ |
| Review & send | While updating: "Checking your latest changes…" with the last known count; one consistent count after | ✓ |
| Small items | Cooled area asked once on Mark up; fuel hours hidden for piped gas; maps question removed (automatic); location map count on arrival and all markers in view; inside-wall exits flagged on migration; intro wording; news checkbox test | ✓ |

## Trust pass (Dec 3): reminders, plan text, readiness, floor plan reliability, readability
- Reminders are opt-in per facility. A date never enrolls anything; the first date asks "Email me reminders for this facility?". A removal is recorded and sticks; the admin test loader never enrolls. Deleting a project deletes its enrollment; orphaned enrollments (projects that no longer exist) are pruned on the next reminders load, the admin clean-up view and the daily cron.
- Reminder email: 16 px dark text, 14 px readable unsubscribe link, one facility heading, a date on every line, "agreement … ends".
- Plan text: no capacity wording when the facility doesn't receive evacuees (3.6.4–3.6.6); 3.6.3 sentence; 1.5 only when a management company is entered; no "None"/"NA" items; 2.2.3 "Not in a hurricane evacuation zone"; transport agreement with contracted-company wording and no placeholders; one CEMP renewal date; per-map appendix letters (F fire, G cooled, E others) in the title block, PDF text and file names.
- Readiness: Review & send counts documents and uploads that aren't ready ("Not ready yet: …"); steps not reached show as "Coming up"; reviewer "Open" goes to the field; reviewer results cached by content hash at temperature 0; license on Start goes to the AHCA license slot; Undo clears the banner; utilities don't get signed-agreement slots.
- Floor plan: automatic crop never cuts a long wall line, and clean-up falls back to the original picture when it would lose a wall; room names read automatically after upload; exits on inside walls rejected (building footprint test), migrated ones flagged; meeting point placed outside the footprint; half-traced route survives a reload; trace banner; "Draw both routes for me" (suggestions to keep or remove); secondary route offset and dark orange; printed room names stay readable over routes; fire map shows no area shading and lists supplies; cooled area size on the protected-space map; floors renumbered; in-page dialogs replace confirm().
- Data sanity: building size per bed outside 150–1,500 sq ft shows "Please check"; FEMA flood zone "I don't know" and an honest "Couldn't find it"; own street never a nearest road; d/b/a split and ALL-CAPS names normalized; fuel distributor phone read from the EECP; no false natural-gas warning for the gas utility; one water standard shown at the question.
- Readability: no text under 14 px, muted text and green darkened for 4.5:1; action links are 44 px buttons; one-line glossary for AHCA, EECP, HFRS, ASL, F.A.C., FEMA zones, CEMP; Ask moved to the top bar; "Saved ✓" and "About N minutes left" in the bottom bar; no premature "Saving…"; opening a project doesn't push a save; "Confirm all from this letter"; Print & sign steps on Review & send.
- Tests: tests/e2e/trust.py (23 checks), tests/ai-review-stable.test.mjs; overhaul/polish updated for appendix letters, Print & sign and automatic room reading.

## Launch pass (Dec 3): reviewer reliability, county-ready text, one readiness model, multi-floor, tablet
- AI: every call goes to the final URL (/api/ai/, /api/ahca/, /api/floor-ai/, /api/remind/), so no 308 on POST. Server retries the AI service on 429/529/5xx (Retry-After respected, 3 tries, ~40 s), falls back if temperature 0 is refused, sends Retry-After on its own 429/503; reviewer hourly limit 30 → 600 per IP (each check is ~20 section calls, the likely cause of the 429s), daily cap 5,000, review max tokens 5,000, thinking off for the reviewer. Client retries 429/502/503/504 with backoff, 45 s per call, a 45 s no-progress watchdog, and a red "Couldn't finish checking your plan · Try again" card; "found nothing else" and "Last checked" only after a complete run.
- "Nothing needed before you send" needs: the AI check finished for the current answers, every rule check passing, no "[needs: …]" in the text, every document ready. Otherwise the count, or "Check not finished". Every "[needs: …]" is a needed item that opens its question (or the answer).
- Text: "None within 6 miles" is a note, not a road ("No major road within 6 miles to the east", "No railroad within 6 miles"); route names de-duplicated (SR 7 = US 441, SR 9 = I-95 …) and an alternate on the primary's main road is a needed item; 3.1.2/3.1.x use each person's own title; surveyed first-floor elevation asked, modeled ground level only a hint; 1.2.2 never uses today's date; plurals, no "..", licensee Title-case; dialysis count asked; Rule 59A-36.025 follow-ups (residents in 5 business days, AHCA proof in 30 days) in Print & sign and as reminders; PBC Fire Rescue email step; past submit-by and expired-EECP paths; utilities not flagged as undated; maps are Appendix E-1…E-4 (fire plan F, EECP G).
- Readiness: one open-items list (rule checks + needs) drives header, ring, step bar, Overview rows, panels and Review & send; no number before documents load (no 68% flash); a screen with nothing required is done once its step is reached; current step's blanks are needed, not "coming up"; receiving = No drops the additional-residents area and map; meeting point and extinguishers required on every floor; minutes-left updates while typing.
- Floors: stair doors accepted as exits on floors above the first ("exit or stairwell"); stairwells never zones; arrowheads end at the EXIT tag's edge, drawn above labels; crossing legs rerouted along open space; fire-plan exit count vs marked exits; Mark up opens on Floor 1.
- Data: county "no sketch" placeholder rejected; building size per bed shown as "Please check" in the lookup and as a check; FEMA zone normalized and filled whenever ✓; host agreement fills AHCA # and administrator.
- Tablet & safety: compact header/step bar/bottom bar at 1024×768 (a question visible on every step), help text under labels, 44 px pills and buttons, 32 px "?" targets, tapped Yes/No stays in place, 10 s Undo on removals, red "Delete [name]" dialog then the projects list, vehicle cards titled by vehicle with Owned/Contracted, seats check for owned vehicles, old Back/Next markup removed.
- Fixed a race where the background public-records fill blocked the document-address lookup.
- Tests: tests/e2e/launch.py (22 checks); guided/overhaul/polish updated for the finished-check rule, Appendix E numbering and the failure card.

## Redesign: homepage, free snapshot, pricing and paywall (branch `redesign`, not live)
- New homepage (warm green + marigold, Gelasio/DM Sans self-hosted), hero address bar "Get your free facility snapshot" with a looping address → snapshot → documents mockup, proof section, founder placeholder (no facility named), hidden quotes, pricing, FAQ, contact form (same address), independence footer.
- /snapshot/: free, no account. Zones, nuclear distance, rail/interstates, nearest hospital/fire/police with drive times, county reviewer, submission method, fee, county requirements, documents needed, common send-back reasons; "Build this plan" with the price up front.
- Billing: $199 founding (first 100, locked), $299 standard, 20% off each with 3+ facilities; one AHCA license = one facility; test-mode checkout until Stripe is approved (live keys ignored unless BILLING_LIVE=1); renewal reminder 14 days ahead; cancel keeps the paid year.
- Paywall: /cemp/ served by api/app.js only to admins, complimentary accounts or accounts with an active facility; AI, sync and reminders need a plan; projects tied to licenses; exports stamped with name, address and license.
- Tests: tests/e2e/redesign.py (home, snapshot, funnel, paywall, multi, mobile), tests/billing.test.mjs.
- Homepage is layout C (A's order + priced steps + founder quote + "Example" result in the hero). Source sections live in qa/tools/home-src.html; `python3 qa/tools/make_layouts.py` builds index.html, /pricing/, /about/, /how-it-works/. Layout review pages removed.
- Site structure: the CEMP landing page is /emergency-plan/ (/ shows the same page for now, canonical to /emergency-plan/). Coming-soon pages with "Email me when it's ready" for /eecp/, /fire-plan/, /generator-checklists/, /licensing/; requests are stored as leads. Tools menu and "Free snapshot" buttons point to the CEMP page.

## Redesign fix pass 1
- Test copy keeps its own data (keys prefixed "pv:" on Vercel preview), links to itself, shows "Test mode: no charge" and its build. CI fix: the state-records lookup skips FloridaHealthFinder details in tests (and caps them at 8 s live).
- Accuracy: Okeechobee (tabbed binder or one emailed document, no fee), Broward (CEMP Portal Workshop; EECP listed once), transportation and receiving-facility wording, EECP 20 sq ft / 80% of beds, fire plan wording (PBC-fire corrected to the county's procedure; 60-day rule), cited send-back reasons, maps wording. Every snapshot document/send-back line cites regulations.json or says "Site recommendation".
- Trust: no personal Gmail on site or legal pages (contact form instead); non-refundable line beside prices; snapshot and sign-up emails from hello@; sign-up confirmations; About page story.
- Phones: walkthrough fits with 12px+ text; 44px tap targets. Snapshot: matched-city note, name casing, fire station addresses, nearest railroad/interstate distances (Form 2.2.5), abbreviations spelled out. How it works has its own content.
- Builder: lessons learned on the Facility step; undated agreements NEEDED with the one-year note; contacts 1.6-1.9 under Team; plural "aren't ready"; signed-agreement uploads cite Form 5.4 (+PBC-uploads); PBC-gas → SP-gas; QA outage simulation stays in the tab.
