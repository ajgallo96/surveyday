# Self-QA walk: CEMP Builder guided path

A new project, created the way a first-time administrator would (no admin tools), walked start to finish at
1300 × 900 (desktop) and 375 × 780 (phone). Every screen was checked against four questions:
**next** (is it obvious what to do next?), **alarm** (is anything red or alarming that doesn't need to be?),
**twice** (is any fact asked a second time?) and **numbers** (do the numbers agree with the other screens?).

## Pass 1 (found issues)

| Screen | Note | Fixed |
|---|---|---|
| Choose / intro / terms | Clear. Terms now asked once per account, not per project. | — |
| Step 1 · Start with what you have | Two equal buttons ("Skip, I'll type it" and Continue): two primary actions. | Skip is now a ghost button |
| Step 1 · Tell us about the facility | Lead said "shows on the right", wrong on a phone. Address hint said "above", the box is below. | Reworded both |
| Step 1 · Your residents | Clear; counts only, never names. | — |
| Step 2 · Team / Evacuation / Vendors | Headings were the generic "Facility details" on every screen. | Each screen has its own heading and "Step X of 5" |
| Step 3 · Building & maps | Eyebrow "Appendix E, F and G" didn't say where you are in the five steps. | "Step 3 of 5 · Building & maps" |
| Step 4 · Power / Fire plan and drills | Fine. Upload or type, both clearly optional. | — |
| Step 5 · Review & send | "17 items would get the plan sent back" and "would get the plan sent back" on the roadmap read as alarming; "Fix anything that needed before you send before you submit" was garbled. | "17 things needed before you send", "Finish anything still needed, then send." |
| Stepper (phone) | Five step names didn't fit; "Plan progress" overlapped "Jump to any section". | Numbers only except the current step; progress shown once (header) |
| Stepper (desktop) | "Plan progress" sat on top of "Jump to any section". | Fixed alignment |
| Floor plan (after a one-space import) | No way to split the big space except drawing walls. | One-tap "Split it into Bedroom wing / Common area / Dining" |
| Answers page | Named "Portal answers" in places. | "Answers for the county portal" everywhere |
| Documents (popup) | A hidden "Uploaded" checkbox showed up on every document. | Hidden again; Documents has no inputs |

## Pass 2 (after fixes)

| Screen | Next | Alarm | Twice | Numbers |
|---|---|---|---|---|
| Step 1 · Start with what you have | Drop files, or "Skip, I'll type it" (secondary) / Continue | None | — | Progress "Let's start" in header |
| Step 1 · Tell us about the facility | Type the address, Look it up | None; reviewer list is neutral ("Needed before you send") | No | Same % in header and stepper |
| Step 1 · Your residents | Fill counts, Continue | Tab counts are small grey/amber numbers, not red | No | Matches panel |
| Step 2 · Your emergency team | Add people once | None | Names entered here are reused everywhere | Matches |
| Step 2 · Receiving facilities and transport | Two hosts, vehicles | None | Host license #, vehicles asked only here | Matches |
| Step 2 · Your vendors | Vendor rows (address, account, quantity on the row) | None | Vendor details no longer asked again on the agreement | Matches |
| Step 3 · Building & maps | Find my building / draw / upload | None | — | "Documents ready: X of Y" same as Documents and Submit |
| Step 4 · Power, supplies and your EECP | Upload approved plan or enter details | None | Fuel distributor hidden when a fuel vendor is listed | Matches |
| Step 4 · Fire plan, registrations and drills | Same pattern | None | No | Matches |
| Step 5 · Review & send | Review them, then print and submit | Count of needed items in amber, calm wording | No | Same counts as panel and Overview |
| Dates | Timeline, one reminder switch | None; no Confirm buttons | No | "N of M dates set" matches Overview |
| Phone (all of the above) | Same | None | No | No sideways scrolling on any screen |

## Pass 3

No new notes on desktop or phone.
