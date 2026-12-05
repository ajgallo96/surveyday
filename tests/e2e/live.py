"""The live site before Stripe is set up (devserver with VERCEL_ENV=production): checkout says it opens soon and
takes an email; no one but an admin can activate a plan.   python3 tests/run_suite.py live"""
import json, os, re, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from redesign import ctx, pg_of, api, signin_api, J, U, CHROME, check, RES, T, ADDR
from playwright.sync_api import sync_playwright


def soon(b):
    c = ctx(b); p = pg_of(c)
    p.goto(U + "/checkout/?addr=" + urllib.request.quote(ADDR) + "&license=90001"); p.wait_for_selector("form.notify", timeout=8000)
    check("live", "Online checkout opens soon" in p.inner_text("main") and p.locator("#siEmail").count() == 0, "checkout says it opens soon instead of asking for sign-in or payment")
    em = f"plans-{T}@example.com"; p.fill("form.notify input", em); p.click("form.notify button")
    p.wait_for_function("()=>/Thanks/.test(document.querySelector('.nmsg').textContent)", timeout=5000)
    check("live", (J("/__get?k=lead:n-plans-" + re.sub(r"[^a-z0-9]", "", em)) or {}).get("tool") == "plans", "the email is kept as a lead")
    signin_api(p, f"e2e-pay-live-{T}@example.com")
    r = api(p, "/api/billing/", {"action": "checkout", "license": "90001"})
    check("live", r["status"] == 503 and r["j"].get("kind") == "soon", "a customer can't start the test checkout on the live site", r)
    signin_api(p, "e2e-manual@example.com")
    r = api(p, "/api/billing/", {"action": "checkout", "license": "90007"})
    check("live", r["status"] == 200 and "test=" in r["j"].get("url", ""), "an admin can still run a test checkout", r)
    q0 = api(p, "/api/billing/?view=quote")["j"]["foundingLeft"]
    api(p, "/api/billing/", {"action": "testpay", "token": r["j"]["url"].split("test=")[1]})
    check("live", api(p, "/api/billing/?view=quote")["j"]["foundingLeft"] == q0, "an admin's test purchase doesn't use up a founding spot")
    c.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=CHROME) if os.path.exists(CHROME) else pw.chromium.launch()
        try: soon(b)
        except Exception as e: check("live", False, "suite crashed", repr(e)[:400])
        b.close()
    print("\nResults: " + " ".join(f"{k} {v[0]} passed/{v[1]} failed" for k, v in RES.items()))
    sys.exit(1 if sum(v[1] for v in RES.values()) else 0)
