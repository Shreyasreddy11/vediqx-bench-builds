"""Prints "version=<major>" for one checkout (v2): its own pin, else the Node LTS current on the commit's date.
Pins: .nvmrc, .node-version, package.json engines.node. An exact or caret pin is used as written; a ">=" range takes
the higher of its floor and the dated LTS, since both satisfy it and the developer then ran the LTS. Anything
unreadable (an alias like lts/hydrogen, a missing file) falls to the dated LTS. Usage: node_version.py <dir> <YYYY-MM-DD>"""
import json, pathlib, re, sys
root, day = pathlib.Path(sys.argv[1]), sys.argv[2]
# Each line's major became the active LTS on that date (nodejs.org release schedule).
LTS = [("2021-10-26", 16), ("2022-10-25", 18), ("2023-10-24", 20), ("2024-10-29", 22), ("2025-10-28", 24)]
dated = 14
for start, major in LTS:
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) and day >= start: dated = major
def pin():
    for f in (".nvmrc", ".node-version"):
        p = root / f
        if p.is_file(): return p.read_text(errors="replace").strip()
    try: return str(json.loads((root / "package.json").read_text(errors="replace")).get("engines", {}).get("node", "")).strip()
    except (OSError, ValueError, AttributeError): return ""
raw = pin()
m = re.search(r"(\d+)", raw)
if m is None: v = dated
elif raw.lstrip().startswith(">"): v = max(int(m.group(1)), dated)
else: v = int(m.group(1))
print(f"version={v}")
