"""
Build matched notes that differ in one designed factor at a time.

Pronoun experiment: 3 pronoun versions x 2 preceding sentences.
List experiment:    3 preceding sentences x 2 formats.
Every base case appears in all 6 versions of an experiment; the rest of the note
is identical. Clear and ambiguous versions necessarily use relatives of different
gender, drawn from fixed pairs (mother/father, aunt/uncle, ...).

Run from the repo root: python benchmark/controlled/build_controlled.py
Refuses to overwrite existing notes or labeling sheets (--force to override).
"""
import argparse
import csv
import importlib.util
import json
import random
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("gen", here.parents[1] / "data" / "generate_dataset.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

PAIRS = [dict(F="mother", M="father"), dict(F="sister", M="brother"), dict(F="daughter", M="son"),
         dict(F="aunt", M="uncle"), dict(F="grandmother", M="grandfather")]
CONDITIONS = [c for c in gen.ABBREV if not c.startswith("a ")]
NAMES = {g: [r for r in refs if r[0].isupper()] for g, refs in gen.PATIENT_REFS.items()}


def mention(surface, role, target):
    return dict(canonical=surface, surface=surface, role=role, target=target)


def build(n, seed):
    rng = random.Random(seed)
    notes = []
    for b in range(n):
        g = "FM"[b % 2]
        name, poss, subj = rng.choice(NAMES[g]), gen.POSS[g].capitalize(), gen.SUBJ[g]
        pair = PAIRS[(b // 2) % len(PAIRS)]
        same, opp = pair[g], pair["M" if g == "F" else "F"]

        def add(exp, f1, f2, text, mentions):
            notes.append(dict(note_id=f"{exp}{b:03d}_{f1}_{f2}", base=b, experiment=exp,
                              version=f"{f1}/{f2}", gender=g, text=text, mentions=mentions))

        # pronoun experiment: T target, R the relative's condition, A and Z filler
        t, r, a, z = rng.sample(CONDITIONS, 4)
        for prior in ("neutral", "relative"):
            for pron in ("clear", "ambiguous", "named"):
                rel = opp if pron == "clear" else same
                first = f"{name} was seen in clinic today."
                ms = [mention(t, "target", True), mention(a, "P", False), mention(z, "O", False)]
                if prior == "relative":
                    first += f" {poss} {rel} has {r}."
                    ms.append(mention(r, "O", False))
                who = name if pron == "named" else subj
                hpi = f"HPI: {first} {poss} {rel} reports that {who} has {t}."
                text = "\n".join([hpi, f"PMH: {name} has a history of {a}.",
                                  f"FAMILY HISTORY: Family history of {z} in {poss.lower()} cousin."])
                add("pronoun", pron, prior, text, ms)

        # list experiment: T1/T2 targets, Y in the preceding sentence, A and Z filler
        t1, t2, y, a, z = rng.sample(CONDITIONS, 5)
        for prior in ("neutral", "denial", "relative"):
            for fmt in ("bare", "labeled"):
                first = {"neutral": f"{name} has a history of {y}.", "denial": f"{name} denies {y}.",
                         "relative": f"{poss} {same} has {y}."}[prior]
                lst = ("PMH: " if fmt == "labeled" else "") + f"{t1}, {t2}."
                text = "\n".join([f"HPI: {name} presents with {a}.", f"PMH: {first} {lst}",
                                  f"FAMILY HISTORY: Family history of {z} in {poss.lower()} cousin."])
                add("list", prior, fmt, text,
                    [mention(t1, "target", True), mention(t2, "target", True),
                     mention(y, {"neutral": "P", "denial": "PN", "relative": "O"}[prior], False),
                     mention(a, "P", False), mention(z, "O", False)])
    return notes


def labeling(notes, seed):
    """60 blind items, 10 per pronoun version, each from a different base case."""
    rng = random.Random(seed + 1)
    vers = sorted({n["version"] for n in notes if n["experiment"] == "pronoun"})
    by = {(n["base"], n["version"]): n for n in notes if n["experiment"] == "pronoun"}
    bases = rng.sample(sorted({b for b, _ in by}), 10 * len(vers))
    items = [by[b, vers[i % len(vers)]] for i, b in enumerate(bases)]
    rng.shuffle(items)
    for who in "AB":
        order = items[:]
        random.Random(f"{seed}{who}").shuffle(order)
        with open(here / f"label_sheet_{who}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["item", "excerpt", "condition", "your_label (patient / other / unclear)"])
            for n in order:
                w.writerow([f"x{items.index(n):02d}", n["text"].split("\n")[0],
                            n["mentions"][0]["surface"], ""])
    with open(here / "label_key.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["item", "note_id", "version"])
        w.writerows([f"x{i:02d}", n["note_id"], n["version"]] for i, n in enumerate(items))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    if (here / "notes.jsonl").exists() and not args.force:
        sys.exit("notes.jsonl already exists; --force would replace it and any labels.")
    if args.n < 60:
        ap.error("--n must be at least 60 (one base case per labeling item)")
    notes = build(args.n, args.seed)
    with open(here / "notes.jsonl", "w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(n) + "\n" for n in notes)
    labeling(notes, args.seed)
    print(f"wrote {len(notes)} notes ({args.n} bases x 12 versions) and two labeling sheets")
