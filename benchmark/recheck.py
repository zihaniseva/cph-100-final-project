"""
Blind second rating of naturalness, to measure self-agreement.

    python3 benchmark/recheck.py build   # writes recheck_sheet.csv (won't overwrite)
    python3 benchmark/recheck.py score   # compares it with handcheck_sheet.csv

Covers every sentence of each type that had at least one unnatural rating the first time.
"""
import csv
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

here = Path(__file__).resolve().parent
first, sheet = here / "handcheck_sheet.csv", here / "recheck_sheet.csv"
NAT = "natural (Y/N)"


def read(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig", newline="")))


def build():
    if sheet.exists():
        sys.exit(f"{sheet.name} already exists; not overwriting it.")
    rows = read(first)
    types = {r["structure"] for r in rows if r[NAT] == "N"}
    todo = [r for r in rows if r["structure"] in types]
    random.Random(1130).shuffle(todo)
    with open(sheet, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "text", NAT, "reason if N"])
        w.writerows([r["id"], r["text"], "", ""] for r in todo)
    print(f"wrote {len(todo)} sentences to {sheet}")


def score():
    old = {r["id"]: r for r in read(first)}
    new = {r["id"]: (r[NAT] or "").strip().upper() for r in read(sheet)}
    bad = {i: v for i, v in new.items() if v not in ("Y", "N", "")}
    if bad:
        print("not Y or N, skipped:", bad)
    ids = [i for i, v in new.items() if v in ("Y", "N")]
    print(f"{len(ids)}/{len(new)} re-rated")
    if not ids:
        return
    a, b = [old[i][NAT] for i in ids], [new[i] for i in ids]
    n, po = len(ids), sum(x == y for x, y in zip(a, b)) / len(ids)
    pe = sum(a.count(k) * b.count(k) for k in "YN") / n ** 2
    kappa = "undefined" if pe == 1 else f"{(po - pe) / (1 - pe):.2f}"
    print(f"self-agreement {100 * po:.1f}%, Cohen's kappa {kappa}")
    print(f"natural: first {a.count('Y')}/{n}, second {b.count('Y')}/{n}")
    by = defaultdict(list)
    for i, x, y in zip(ids, a, b):
        by[old[i]["structure"]].append((x, y))
    for s, v in sorted(by.items()):
        print(f"  {s:26s} first N {sum(x == 'N' for x, _ in v)}, second N {sum(y == 'N' for _, y in v)}, "
              f"agree {sum(x == y for x, y in v)}/{len(v)}")
    codes = defaultdict(int)                     # reason codes, see recheck_criteria.md; "P, W" counts as both
    for r in read(sheet):
        if new[r["id"]] == "N":
            found = set(re.findall(r"\b[NPW]\b", (r["reason if N"] or "").upper()))
            for c in found or {"no code"}:
                codes[c] += 1
    print("reasons for N:", dict(codes))
    for i, x, y in zip(ids, a, b):
        if x != y:
            print(f"  changed {x}->{y}: {old[i]['text']}")


if __name__ == "__main__":
    {"build": build, "score": score}.get(sys.argv[1] if len(sys.argv) > 1 else "",
                                         lambda: sys.exit(__doc__))()
