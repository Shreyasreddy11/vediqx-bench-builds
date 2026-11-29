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
SHAPED = ("_DOMAIN", "HOSTNAME", "_URL", "_URI", "_ENDPOINT", "_HOST", "_BASE", "_ORIGIN", "_PORT", "_CREDENTIALS", "_JSON")
def value(k, v):
    """v3: the example's own value; an empty one stays empty (as a developer who copied the example has it), unless its
    name needs a shape to be read at all (a URL, a port, JSON) or names a secret, which gets a placeholder."""
    n = k.upper()
    # v2.1: A DATABASE-NAMED VARIABLE ALWAYS NAMES THE HARNESS'S ONE DATABASE. An example's own value there (documenso's
    # :54320) can only point at a database that doesn't exist here, so it would fail the commit for the harness's fault.
    if "DATABASE" in n or "POSTGRES" in n or n.endswith("DB_URL"): return placeholder(k)
    if v: return v
    if n.endswith(SHAPED) or "DATABASE" in n or "POSTGRES" in n: return placeholder(k)
    # A SECRET'S SHAPE, NOT A SECRET: 64 hex characters, what `openssl rand -hex 32` gives a developer, so a length
    # check passes (formbricks' ENCRYPTION_KEY is exactly 64). It's this fixed, public string for every commit.
    if any(w in n for w in ("SECRET", "KEY", "TOKEN", "PASSWORD", "SALT")): return "0123456789abcdef" * 4
    return ""
SKIP = {"PATH", "HOME", "NODE_OPTIONS", "CI"}
out = {k: os.environ[k] if k in os.environ else value(k, v) for k, v in seen.items() if k not in SKIP}
for k, v in out.items():
    if k not in os.environ: sys.stdout.write(f"{k}={v}\0")
# v3: ONE .ENV AT THE APP'S ROOT, as the apps' own setup says (`cp .env.example .env`): some builds read the file
# itself, and their committed symlinks (formbricks apps/web/.env, cal.com packages/prisma/.env) point at this one.
# Written only where none is committed; values on one line, double-quoted, so nothing in them is read as a second line.
q = lambda v: '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").replace("\r", " ") + '"'
env = root / ".env"
if not env.exists() and not env.is_symlink():
    env.write_text("".join(f"{k}={q(v)}\n" for k, v in out.items()))
