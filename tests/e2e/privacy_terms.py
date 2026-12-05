"""Privacy guard: names, addresses, phones and people from the founder's own facilities must never appear in the
code or on the site. Only one-way hashes of them are kept here, so this file doesn't reveal them either.
Used by tests/e2e/seo.py and tests/e2e/companion.py."""
import hashlib, os, re, subprocess
HASHES = {'e3a6ad032f95a294', '4a983d0a0b9ce15b', 'd053fd22d0271a6a', '011804ce39302447', '625a721b197e03bd', '6037ab933d4ac7e8', '993e29f2b42b583a', '9e30a389d9b43706', '85e7c6b741cd9d41', '8640b8877f24bf73'}
_norm = lambda t: re.findall(r"[a-z0-9]+", t.lower())
def _h(s): return hashlib.sha256(s.encode()).hexdigest()[:16]
def scan(root):
    """the files (tracked by git) that contain any protected term, as words or two-word phrases"""
    hits = []
    for f in subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True).stdout.split():
        if f.endswith((".png", ".woff", ".pdf", ".jpg", ".pyc")): continue
        try: w = _norm(open(os.path.join(root, f), errors="ignore").read())
        except Exception: continue
        grams = set(w) | {a + " " + b for a, b in zip(w, w[1:])}
        if any(_h(g) in HASHES for g in grams): hits.append(f)
    return hits
