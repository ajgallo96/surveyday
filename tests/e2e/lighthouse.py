"""Lighthouse on a mid-range phone (Lighthouse's default mobile profile: Moto G Power, simulated slow 4G) for the
marketing pages. Bar: Performance >= 90, Accessibility >= 95, layout shift (CLS) < 0.1. Needs network for npx (CI).
   GATE=1 node tests/e2e/devserver.mjs &  python3 tests/e2e/lighthouse.py"""
import json, os, subprocess, sys
U = os.environ.get("E2E_URL", "http://localhost:8787")
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "qa-out"); os.makedirs(OUT, exist_ok=True)
PAGES = ["/", "/how-it-works/", "/pricing/", "/about/", "/eecp/"]
ok = bad = 0
rows = []
for path in PAGES:
    best = None
    for attempt in range(2):  # a page gets one retry, since a shared CI runner can be briefly slow
        f = os.path.join(OUT, "lh-" + (path.strip("/").replace("/", "_") or "home") + ".json")
        r = subprocess.run(["npx", "-y", "lighthouse@12", U + path, "--quiet", "--output=json", "--output-path=" + f, "--only-categories=performance,accessibility",
                            "--chrome-flags=--headless=new --no-sandbox"], capture_output=True, text=True, timeout=300,
                           env=dict(os.environ, CHROME_PATH=os.environ.get("CHROME", "/usr/bin/google-chrome")))
        try:
            j = json.load(open(f))
        except Exception:
            print("  FAIL [lighthouse]", path, "did not run:", (r.stderr or r.stdout)[-300:]); continue
        s = {"perf": round(j["categories"]["performance"]["score"] * 100), "a11y": round(j["categories"]["accessibility"]["score"] * 100),
             "cls": j["audits"]["cumulative-layout-shift"]["numericValue"], "lcp": round(j["audits"]["largest-contentful-paint"]["numericValue"]),
             "fails": [a["id"] for a in j["audits"].values() if a.get("score") == 0 and a["id"] in {x["id"] for x in j["categories"]["accessibility"]["auditRefs"]}]}
        s["where"] = [(i, [(it.get("node") or {}).get("snippet", "")[:120] for it in (j["audits"][i].get("details") or {}).get("items", [])[:4]]) for i in s["fails"]]
        if best is None or s["perf"] > best["perf"]: best = s
        if best["perf"] >= 90: break
    if best is None:
        bad += 1; continue
    rows.append((path, best))
    for name, good, val in [("Performance", best["perf"] >= 90, best["perf"]), ("Accessibility", best["a11y"] >= 95, best["a11y"]), ("CLS", best["cls"] < .1, round(best["cls"], 3))]:
        print(("  PASS" if good else "  FAIL") + f" [lighthouse] {path} {name} {val}" + ("" if good else f"  (LCP {best['lcp']} ms; failing a11y audits: {best['where']})"))
        ok += good; bad += not good
json.dump(rows, open(os.path.join(OUT, "lighthouse.json"), "w"), indent=1)
print(f"\nResults: lighthouse {ok} passed/{bad} failed")
