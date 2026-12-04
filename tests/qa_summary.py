"""Merges qa-out/suite-*.json and qa-out/scenarios-*.json into qa-out/summary.json (and summary.md for the CI log),
and compares performance with the previous run's summary when one is given.
   python3 tests/qa_summary.py [previous-summary.json]
The admin QA panel shows summary.json (CI publishes it to the qa-results branch)."""
import glob, json, os, subprocess, sys, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "qa-out")
prev = {}
if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
    try: prev = json.load(open(sys.argv[1]))
    except Exception: prev = {}
suites = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(OUT, "suite-*.json")))]
scen = []
for f in sorted(glob.glob(os.path.join(OUT, "scenarios-*.json"))):
    scen += json.load(open(f)).get("scenarios", [])
fixed = []
for f in sorted(glob.glob(os.path.join(OUT, "scenarios-*.json"))):
    fixed += json.load(open(f)).get("fixed", [])
sha = os.environ.get("GITHUB_SHA") or subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
pp = {s["id"]: s.get("perf", {}) for s in prev.get("scenarios", [])}
perf_flags = []
for s in scen:
    a, b = pp.get(s["id"], {}), s.get("perf", {})
    for k in ("scenarioLoadMs", "requestsOnOpen", "savedBytes", "reviewerMs", "autosavePerEdit"):
        if a.get(k) and b.get(k) and b[k] > a[k] * 1.25 and (k not in ("scenarioLoadMs", "reviewerMs") or b[k] - a[k] > 2000):
            perf_flags.append(f"{s['id']} {k}: {a[k]} → {b[k]}")
S = {"sha": sha, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "passed": sum(x["passed"] for x in suites), "failed": sum(x["failed"] for x in suites),
     "seconds": max([x["seconds"] for x in suites] or [0]), "ok": all(x["ok"] for x in suites) and bool(suites),
     "suites": [{k: x[k] for k in ("name", "passed", "failed", "ok", "seconds")} for x in suites],
     "failures": [f"{x['name']}: {f}" for x in suites for f in x["failures"]][:60],
     "scenarios": [{"id": s["id"], "ok": s.get("ok", False), "pct": s.get("pct"), "known": s.get("known", 0), "new": s.get("new", []), "fails": s.get("fails", []), "perf": s.get("perf", {})} for s in sorted(scen, key=lambda s: s["id"])],
     "nowPassing": fixed, "perfRegressions": perf_flags, "previous": prev.get("sha", "")}
json.dump(S, open(os.path.join(OUT, "summary.json"), "w"), indent=1)
md = [f"## QA: {'all suites pass' if S['ok'] else str(S['failed']) + ' failing'} · {S['passed']} passed · commit {sha[:7]}", "",
      "| Suite | Passed | Failed | Seconds |", "|---|---|---|---|"] + [f"| {x['name']} | {x['passed']} | {x['failed']} | {x['seconds']} |" for x in S["suites"]]
md += ["", "| Scenario | Progress | Known product failures | New failures |", "|---|---|---|---|"] + [f"| {s['id']} | {s['pct']}% | {s['known']} | {len(s['new'])} |" for s in S["scenarios"]]
if S["failures"]: md += ["", "### Failures"] + [f"- {f}" for f in S["failures"][:30]]
if fixed: md += ["", "### Now passing (take off qa/known-failures.json)"] + [f"- {f}" for f in fixed]
if perf_flags: md += ["", "### Slower than the previous run"] + [f"- {f}" for f in perf_flags]
open(os.path.join(OUT, "summary.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
sys.exit(0 if S["ok"] else 1)
