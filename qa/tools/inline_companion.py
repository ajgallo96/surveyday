"""Copies cemp/companion.js (the fire safety plan and EECP writers) into cemp/index.html, between its markers, so the
builder stays one file for api/app.js to serve. Run after editing companion.js:  python3 qa/tools/inline_companion.py
--check exits 1 if index.html is out of date (used by the unit tests)."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
A, B = "<!-- companion:start (cemp/companion.js) -->", "<!-- companion:end -->"
src = open(os.path.join(ROOT, "cemp/companion.js")).read()
# the fire authority panel quotes these requirements' summaries, from qa/regulations.json
import json
_R = json.load(open(os.path.join(ROOT, "qa/regulations.json")))["items"]
_SUM = {r["id"]: r["summary"] for r in _R if r["id"].startswith(("PBC-fire", "PBC-60", "MD-", "LEE-", "SR-", "OK-", "PIN-", "FS-"))}
# what each county publishes for the fire plan and EECP, with sources (qa/tools/make_county_rules.py)
_CR = json.load(open(os.path.join(ROOT, "qa/county_rules.json")))
src = ("window.SD_REGSUM=" + json.dumps(_SUM, ensure_ascii=False, separators=(",", ":")) + ";\n"
       + "window.SD_CRULES=" + json.dumps(_CR, ensure_ascii=False, separators=(",", ":")) + ";\n" + src)
p = os.path.join(ROOT, "cemp/index.html"); h = open(p).read()
block = f"{A}\n<script>\n{src}</script>\n{B}"
k = h.rindex("</body>"); new = h[:h.index(A)] + block + h[h.index(B) + len(B):] if A in h else h[:k] + block + "\n" + h[k:]
if "--check" in sys.argv:
    sys.exit(0 if new == h else (print("cemp/index.html is out of date: run python3 qa/tools/inline_companion.py") or 1))
open(p, "w").write(new); print("companion inlined into cemp/index.html")
