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
