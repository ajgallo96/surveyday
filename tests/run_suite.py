"""Runs end-to-end suites, each against its own fresh devserver, and records the result in qa-out/suite-<name>.json.
   python3 tests/run_suite.py overhaul polish ...      (names of files in tests/e2e, without .py)
   python3 tests/run_suite.py scenarios:S01,S02,S03     (scenario shards)
   python3 tests/run_suite.py unit                      (node --test tests/*.test.mjs)
Exit code 1 if any suite has a failing check or doesn't finish. Used by CI and by tests/run_all.sh.
"""
import json, os, re, socket, subprocess, sys, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "qa-out"); os.makedirs(OUT, exist_ok=True)


def safe(n): return re.sub(r"[^\w-]", "_", n)


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def run(name):
    t0 = time.time(); env = dict(os.environ)
    if name == "unit":
        r = subprocess.run(["node", "--test"] + sorted(os.path.join(ROOT, "tests", f) for f in os.listdir(os.path.join(ROOT, "tests")) if f.endswith(".test.mjs")), cwd=ROOT, capture_output=True, text=True, timeout=600)
        out = r.stdout + r.stderr; ok = int((re.search(r"# pass (\d+)", out) or [0, 0])[1]); bad = int((re.search(r"# fail (\d+)", out) or [0, 0])[1])
        return {"name": "unit", "passed": ok, "failed": bad, "ok": r.returncode == 0 and bad == 0, "seconds": round(time.time() - t0), "failures": [l for l in out.splitlines() if l.startswith("not ok")][:20]}
    port = free_port(); env.update(PORT=str(port), E2E_URL=f"http://localhost:{port}")
    script, arg = (name.split(":", 1) + [""])[:2]
    if script == "redesign": env["GATE"] = "1"
    if script == "live": env["GATE"] = "1"; env["VERCEL_ENV"] = "production"
    if script in ("motion", "lighthouse"): env["GATE"] = "1"
    if script == "scenarios": env["QA_SHARD"] = re.sub(r"\W", "", arg) or "all"
    srv = subprocess.Popen(["node", os.path.join(ROOT, "tests/e2e/devserver.mjs")], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try: socket.create_connection(("127.0.0.1", port), timeout=0.2).close(); break
            except OSError: time.sleep(0.1)
        cmd = [sys.executable, os.path.join(ROOT, "tests/e2e", script + ".py")] + ([arg] if arg else [])
        r = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, timeout=1200)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""); out += "\nTIMEOUT"
    finally:
        srv.terminate()
    open(os.path.join(OUT, "log-" + safe(name) + ".txt"), "w").write(out)
    res = re.findall(r"(\w+) (\d+) passed/(\d+) failed", (re.findall(r"Results: .*", out) or [""])[-1])
    passed = sum(int(a) for _, a, b in res); failed = sum(int(b) for _, a, b in res)
    finished = bool(res)
    fails = [l.strip() for l in out.splitlines() if l.strip().startswith("FAIL")][:40]
    if not finished: fails.append("did not finish: " + " | ".join(out.strip().splitlines()[-3:])[:400])
    return {"name": name, "passed": passed, "failed": failed + (0 if finished else 1), "ok": finished and failed == 0, "seconds": round(time.time() - t0), "failures": fails}


if __name__ == "__main__":
    allok = True
    for n in sys.argv[1:]:
        r = run(n); allok &= r["ok"]
        json.dump(r, open(os.path.join(OUT, "suite-" + safe(n) + ".json"), "w"), indent=1)
        print(f"{'PASS' if r['ok'] else 'FAIL'} {n}: {r['passed']} passed, {r['failed']} failed ({r['seconds']} s)")
        for f in r["failures"][:8]: print("   ", f[:220])
    sys.exit(0 if allok else 1)
