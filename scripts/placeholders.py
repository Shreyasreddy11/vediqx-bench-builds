"""Prints NUL-separated NAME=VALUE pairs for every variable an app's own .env.example names, so its build sees the
same names a developer would. The value is the example's own, or a placeholder chosen by the name's ending when the
example leaves it empty. Names already set win. Values are printed, never evaluated: build.sh exports each as one
string. Nothing here is a secret, and nothing is read from anywhere but the app's committed example files."""
import os, pathlib, re, sys
root = pathlib.Path(sys.argv[1])
seen = {}
for f in sorted(root.glob("**/.env*example*")):
    if "node_modules" in f.parts: continue
    for line in f.read_text(errors="replace").splitlines():
        m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
        if not m or m.group(1) in seen: continue
        v = m.group(2).strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'": v = v[1:-1]
        elif " #" in v: v = v.split(" #", 1)[0].strip()
        seen[m.group(1)] = v
def placeholder(name):
    n = name.upper()
    # v2: a host, base or origin is URL-shaped (apps validate these as URLs at build); a bare domain stays a name.
    if n.endswith(("_DOMAIN", "HOSTNAME")): return "placeholder.example.invalid"
    if "DATABASE" in n or "POSTGRES" in n or n.endswith("DB_URL"): return "postgresql://postgres:postgres@127.0.0.1:5432/app"
    if n.endswith(("_URL", "_URI", "_ENDPOINT", "_HOST", "_BASE", "_ORIGIN")): return "http://127.0.0.1:3000"
    if n.endswith(("_CREDENTIALS", "_JSON")): return "{}"
    if n.endswith(("_PORT",)): return "3000"
    return "placeholder"
for k, v in seen.items():
    if k in os.environ or k in {"PATH", "HOME", "NODE_OPTIONS", "CI"}: continue
    sys.stdout.write(f"{k}={v or placeholder(k)}\0")
