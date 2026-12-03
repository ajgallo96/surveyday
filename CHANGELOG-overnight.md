# Overnight build: CEMP Builder quality and flow overhaul

Each entry: what changed, why, and how it was verified.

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
| tests/e2e/guided.py | 15 suites, 41 checks: three modes, progress parity, lookup refresh, exits, document vs typed values, ask-once, Documents read-only, dates, test email 200/429, admin cleanup, room split, migration, phone, accessibility. |
| tests/ai-review.test.mjs | The review prompt treats "Documents on file" facts as verified. |
| tests/e2e/full_flow.py | Updated for the one reminder switch. |
| Admin › Clean up test data | Lists reminder enrollments and saved projects; "Select test data" ticks only rows that look like tests; removes in bulk after a confirmation. |
| QA-NOTES.md | Three passes; the last had no new notes. |
