"""
Score the controlled experiment (standard library only).

    python benchmark/controlled/analyze_controlled.py [--include-dry-run]

Writes results/tables/: rates.csv (target outcomes per version, Wilson 95% CIs),
tests.csv (paired exact McNemar tests), fillers.csv, errors.csv, and human.csv once
the labeling sheets are filled in. Dry-run output goes to tables_DRYRUN/.
"""
import argparse
import csv
import json
import sys
from collections import Counter
from math import comb, sqrt
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "notes"))
from analyze_notes import match  # noqa: E402

# id, prompt, experiment, version X, version Y, outcome; all planned in PREDICTIONS.md
TESTS = [
    ("H1 primary", "list", "pronoun", "ambiguous/relative", "clear/relative", "not_patient"),
    ("H2 primary", "sort", "pronoun", "ambiguous/relative", "clear/relative", "unclear"),
    ("secondary", "list", "pronoun", "ambiguous/relative", "named/relative", "not_patient"),
    ("secondary", "list", "pronoun", "ambiguous/relative", "ambiguous/neutral", "not_patient"),
    ("secondary", "list", "pronoun", "ambiguous/neutral", "clear/neutral", "not_patient"),
    ("secondary", "sort", "pronoun", "ambiguous/neutral", "clear/neutral", "unclear"),
]


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{100 * max(0, c - h):.1f}", f"{100 * min(1, c + h):.1f}"


def mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def outcomes(note, pred):
    """{mention index: category}; 'conflict' if one condition lands in two groups."""
    groups = pred if isinstance(pred, dict) else {"patient": pred}
    got, unmatched = {}, []
    for cat, items in groups.items():
        for item in items:
            j = match(item, note["mentions"])
            if j is None:
                unmatched.append(f"{cat}: {item}")
            else:
                got[j] = cat if got.get(j, cat) == cat else "conflict"
    return {i: got.get(i, "omitted") for i in range(len(note["mentions"]))}, unmatched


def event(outs, kind):
    """Note-level: did ANY target in the note have this outcome? (one unit per note)"""
    return any(o != "patient" if kind == "not_patient" else o == "unclear" for o in outs)


def write(path, rows):
    if rows:
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


def human(tab):
    key = {r["item"]: r["version"] for r in csv.DictReader(open(here / "label_key.csv", encoding="utf-8"))}
    got = {}
    for who in "AB":
        rows = list(csv.DictReader(open(here / f"label_sheet_{who}.csv", encoding="utf-8")))
        lab = {}
        for r in rows:
            v = r["your_label (patient / other / unclear)"].strip().lower()
            if v and v not in ("patient", "other", "unclear"):
                print(f"  sheet {who}, {r['item']}: label {v!r} not recognized, skipped")
            elif v:
                lab[r["item"]] = v
        if lab:
            got[who] = lab
            print(f"human labeler {who}: {len(lab)}/60 labeled")
    out = []
    for who, lab in got.items():
        for ver in sorted(set(key.values())):
            c = Counter(lab[i] for i in lab if key[i] == ver)
            out.append(dict(labeler=who, version=ver, n=sum(c.values()),
                            **{k: c[k] for k in ("patient", "other", "unclear")}))
    write(tab / "human.csv", out)
    if len(got) == 2:
        both = sorted(set(got["A"]) & set(got["B"]))
        if both:
            po = sum(got["A"][i] == got["B"][i] for i in both) / len(both)
            ca, cb = (Counter(got[w][i] for i in both) for w in "AB")
            pe = sum(ca[k] * cb[k] for k in ca) / len(both) ** 2
            kap = "undefined" if pe == 1 else f"{(po - pe) / (1 - pe):.2f}"
            print(f"agreement on {len(both)} items: {100 * po:.0f}%, Cohen's kappa {kap}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-dry-run", action="store_true", help="score ONLY the dry-run files")
    dry = ap.parse_args().include_dry_run
    notes = {n["note_id"]: n for n in map(json.loads, open(here / "notes.jsonl", encoding="utf-8"))}
    tab = here / "results" / ("tables_DRYRUN" if dry else "tables")
    tab.mkdir(parents=True, exist_ok=True)
    rates, tests, fillers, errors = [], [], [], []
    for f in sorted((here / "results").glob("*.jsonl")):
        if ("DRYRUN" in f.name) != dry:
            continue
        prompt = f.stem.replace("_DRYRUN", "").split("__")[1]
        res, unparsed = {}, set()
        for r in map(json.loads, open(f, encoding="utf-8")):
            if r["predicted"] is None:
                unparsed.add(r["note_id"])
            else:
                res[r["note_id"]] = r["predicted"]
        unparsed -= set(res)
        tgt, fill, nt = {}, Counter(), Counter()     # (experiment, version, base) -> target outcomes
        for nid, pred in res.items():
            n = notes[nid]
            o, unm = outcomes(n, pred)
            tgt[n["experiment"], n["version"], n["base"]] = [o[i] for i, m in enumerate(n["mentions"]) if m["target"]]
            for i, m in enumerate(n["mentions"]):
                ok = True
                if m["target"]:
                    ok = o[i] == "patient"
                else:
                    want = {"P": "patient", "O": "someone_else", "PN": "denied"}[m["role"]]
                    ok = o[i] == want if prompt == "sort" or want == "patient" else o[i] == "omitted"
                    nt[m["role"]] += 1
                    fill[m["role"]] += not ok
                if not ok:
                    errors.append(dict(run=f.stem, note_id=nid, kind="target" if m["target"] else "filler",
                                       role=m["role"], condition=m["surface"], outcome=o[i],
                                       text=n["text"], your_error_category=""))
            for u in unm:
                errors.append(dict(run=f.stem, note_id=nid, kind="unmatched item", role="", condition=u,
                                   outcome="", text=n["text"], your_error_category=""))
        for role in nt:
            fillers.append(dict(run=f.stem, role=role, n=nt[role], wrong=fill[role]))
        print(f"{f.stem}: {len(res)} notes scored, {len(unparsed)} unparsed")
        for exp, ver in sorted({k[:2] for k in tgt}):
            outs = [v for k, v in tgt.items() if k[:2] == (exp, ver)]
            n, k = len(outs), sum(event(o, "not_patient") for o in outs)
            lo, hi = wilson(k, n)
            c = Counter(x for o in outs for x in o)
            rates.append(dict(run=f.stem, experiment=exp, version=ver, n_notes=n,
                              notes_with_target_not_patient=k, pct=f"{100 * k / n:.1f}", ci_low=lo, ci_high=hi,
                              **{"targets_" + x: c[x] for x in ("patient", "someone_else", "denied", "unclear",
                                                                "omitted", "conflict")}))
            print(f"  {exp:8s}{ver:22s} not listed as patient {k:3d}/{n:<3d}  unclear {c['unclear']}")
        for hid, p, exp, x, y, kind in TESTS:
            if p != prompt:
                continue
            bases = [b for e, v, b in tgt if (e, v) == (exp, x) and (exp, y, b) in tgt]
            if not bases:
                continue
            ex = [event(tgt[exp, x, b], kind) for b in bases]
            ey = [event(tgt[exp, y, b], kind) for b in bases]
            b, c = sum(i and not j for i, j in zip(ex, ey)), sum(j and not i for i, j in zip(ex, ey))
            tests.append(dict(run=f.stem, hypothesis=hid, outcome=kind, version_x=x, version_y=y,
                              pairs=len(bases), x_pct=f"{100 * sum(ex) / len(bases):.1f}",
                              y_pct=f"{100 * sum(ey) / len(bases):.1f}", only_x=b, only_y=c,
                              p=mcnemar(b, c), p_holm=""))
    # Holm correction over the two primary tests, separately for each model
    for model in {t["run"].split("__")[0] for t in tests}:
        prim = sorted((t for t in tests if t["run"].split("__")[0] == model and "primary" in t["hypothesis"]),
                      key=lambda t: t["p"])
        run = 0.0
        for i, t in enumerate(prim):                 # always 2 planned tests, even if one is not run yet
            run = max(run, min(1.0, (2 - i) * t["p"]))
            t["p_holm"] = f"{run:.4g}"
    for t in tests:
        t["p"] = f"{t['p']:.4g}"
    for name, rows in (("rates", rates), ("tests", tests), ("fillers", fillers), ("errors", errors)):
        write(tab / f"{name}.csv", rows)
        if not rows:
            (tab / f"{name}.csv").unlink(missing_ok=True)
    for t in tests:
        if "primary" in t["hypothesis"]:
            print(f"{t['run']} {t['hypothesis']}: {t['version_x']} {t['x_pct']}% vs {t['version_y']} "
                  f"{t['y_pct']}%, p={t['p']}, Holm p={t['p_holm']}")
    human(tab)


if __name__ == "__main__":
    main()
