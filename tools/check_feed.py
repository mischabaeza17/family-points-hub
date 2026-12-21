"""Check feed.json against the same rules the app uses. Exit code 1 if anything would be dropped.
Usage: python3 tools/check_feed.py feed.json"""
import json, re, sys

FROM = {"UR", "MR", "C1", "TY", "BILT", "WF"}
PROGRAMS = FROM | {"CASH", "UA", "AA", "DL", "WN", "B6", "AS", "AC", "AVIOS", "FB", "VS", "AMTK", "HH", "MAR", "HY", "IHG", "WYN", "CH", "ACC", "SQ", "CX", "QF", "EK", "EY", "AV", "TK", "NH"}
CATS = {"dining", "grocery", "gas", "travel", "bills", "other"}
TRAITS = {"kids", "toddlers", "pet", "senior"}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
problems = []


def bad(where, why):
    problems.append(f"{where}: {why}")


def text(where, v, n):
    if not isinstance(v, str):
        bad(where, "must be text")
    elif "<" in v or ">" in v:
        bad(where, "no < or > allowed (plain text only)")
    elif len(v) > n:
        bad(where, f"longer than {n} characters")


def url(where, v):
    if v and not (isinstance(v, str) and re.match(r"^https://[^\s\"'<>]+$", v)):
        bad(where, "url must start with https://")


f = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "feed.json"))
if not (isinstance(f.get("updated"), str) and DATE.match(f["updated"])):
    bad("updated", "must be YYYY-MM-DD")
for i, d in enumerate(f.get("deals", [])):
    w = f"deals[{i}]"
    if d.get("f") not in FROM: bad(w, "f must be one of " + ", ".join(sorted(FROM)))
    if not isinstance(d.get("b"), (int, float)) or not 0 < d["b"] <= 200: bad(w, "b must be a number 1–200")
    if not (isinstance(d.get("e"), str) and DATE.match(d["e"])): bad(w, "e must be YYYY-MM-DD")
    if not isinstance(d.get("t"), str) or len(d["t"]) >= 40: bad(w, "t must be text under 40 characters")
    for k, n in (("note", 400), ("catch", 400), ("who", 400), ("post", 120)):
        if k in d: text(f"{w}.{k}", d[k], n)
    url(f"{w}.url", d.get("url"))
for i, n in enumerate(f.get("news", [])):
    w = f"news[{i}]"
    if not (isinstance(n.get("d"), str) and DATE.match(n["d"])): bad(w, "d must be YYYY-MM-DD")
    if not (isinstance(n.get("t"), str) and n["t"].strip()): bad(w, "t (headline) required")
    for k, m in (("t", 200), ("b", 800), ("do", 400), ("k", 40)):
        if k in n: text(f"{w}.{k}", n[k], m)
    url(f"{w}.url", n.get("url"))
for k, v in (f.get("vals") or {}).items():
    if k not in PROGRAMS or not isinstance(v, (int, float)) or not 0 < v <= 3: bad(f"vals.{k}", "unknown program or value not 0–3")
for k, v in (f.get("fees") or {}).items():
    if not isinstance(v, (int, float)) or not 0 <= v < 2000: bad(f"fees.{k}", "fee must be 0–1999")
for k, v in (f.get("partners") or {}).items():
    if k not in FROM or not isinstance(v, list) or any(x not in PROGRAMS for x in v): bad(f"partners.{k}", "unknown bank or program")
for k, v in (f.get("refs") or {}).items():
    if not (isinstance(v, list) and len(v) >= 2 and isinstance(v[0], (int, float)) and 0 <= v[0] <= 200000 and v[1] in PROGRAMS): bad(f"refs.{k}", "must be [amount, program, note]")
for i, c in enumerate(f.get("cards", [])):
    w = f"cards[{i}]"
    if not (isinstance(c.get("id"), str) and re.match(r"^[a-z0-9]{2,12}$", c["id"])): bad(w, "id must be 2–12 lowercase letters/digits")
    if not (isinstance(c.get("n"), str) and c["n"].strip()): bad(w, "n (name) required")
    if c.get("cur") not in PROGRAMS: bad(w, "cur must be a program key")
    for cat, x in (c.get("r") or {}).items():
        if cat not in CATS or not isinstance(x, (int, float)) or not 0 <= x <= 10: bad(f"{w}.r.{cat}", "category or rate invalid")
for i, t in enumerate(f.get("tips", [])):
    w = f"tips[{i}]"
    text(f"{w}.t", t.get("t", ""), 260)
    if t.get("trait") and t["trait"] not in TRAITS: bad(w, "trait must be kids, toddlers, pet or senior")
    if t.get("cur") and t["cur"] not in PROGRAMS: bad(w, "cur must be a program key")
    if t.get("until") and not DATE.match(str(t["until"])): bad(w, "until must be YYYY-MM-DD")

for cid, L in (f.get("credits") or {}).items():
    w = f"credits.{cid}"
    if not re.match(r"^[a-z0-9]{2,12}$", str(cid)) or not isinstance(L, list): bad(w, "card id + list of [key, label, amount, cadence]"); continue
    for j, x in enumerate(L):
        ok = isinstance(x, list) and len(x) >= 4 and isinstance(x[0], str) and re.match(r"^[a-z0-9]{1,12}$", x[0]) and isinstance(x[1], str) and x[1].strip() and isinstance(x[2], (int, float)) and 0 < x[2] <= 2000 and x[3] in ("m", "q", "h", "y", "cm")
        if not ok: bad(f"{w}[{j}]", "must be [key, label, amount 0–2000, m|q|h|y|cm]")
        elif "<" in x[1] or ">" in x[1]: bad(f"{w}[{j}]", "label can't contain < or >")

if problems:
    print("feed.json has problems (the app would drop these items):")
    print("\n".join("  - " + p for p in problems))
    sys.exit(1)
print(f"feed.json OK — {len(f.get('deals', []))} deals, {len(f.get('news', []))} news, {len(f.get('cards', []))} card updates, {len(f.get('tips', []))} tips, {len(f.get('credits') or {})} credit lists")
