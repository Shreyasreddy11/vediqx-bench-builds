"""Validates a dispatch: the app is one apps.json names, every sha is a full 40-character hex sha, at most 60, no
repeats, and the batch label is plain. Anything else stops the run before a single build starts."""
import json, os, re, sys
apps = json.load(open("apps.json"))
app, shas, batch = os.environ["APP"], os.environ["SHAS"].split(), os.environ["BATCH"]
if app not in apps: sys.exit(f"unknown app: {app!r}")
if not re.fullmatch(r"[A-Za-z0-9-]{1,40}", batch): sys.exit("the batch label is letters, digits and dashes only")
if not 1 <= len(shas) <= 60: sys.exit(f"between 1 and 60 shas, not {len(shas)}")
if len(set(shas)) != len(shas): sys.exit("a sha is repeated")
bad = [s for s in shas if not re.fullmatch(r"[0-9a-f]{40}", s)]
if bad: sys.exit(f"not a full lowercase sha: {bad[0][:60]!r}")
with open(os.environ["GITHUB_OUTPUT"], "a") as out:
    out.write(f"repo={apps[app]['repo']}\n")
    out.write(f"kind={apps[app].get('kind', 'node')}\n")
    out.write(f"dir={apps[app].get('dir', '.')}\n")
    fb = apps[app].get("fallback_build", "")
    if not re.fullmatch(r"[a-z:-]{0,30}", fb): sys.exit("fallback_build is a script name: lowercase letters, colons and dashes")
    out.write(f"fallback_build={fb}\n")
    out.write(f"shas={json.dumps(shas)}\n")
print(f"{app}: {len(shas)} shas")
