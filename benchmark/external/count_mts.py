"""Stage 1 external check: how often do MTS-Dialog note sections contain our hard case? No model is used.

    python3 -I benchmark/external/count_mts.py

Counting rules (written before looking at any counts):
  relative    the section text names a relative.
  pronoun     a he/she follows a same-gender relative in the same or the next sentence.
  same_gender pronoun, and the patient's gender (from words in the section) matches, so either could be meant.
  unknown     pronoun, but the section does not show the patient's gender.
  informant   "<relative> reports/says/... (that) he/she" in one sentence, our template's form.
Rules only find candidates; whether a candidate is truly ambiguous needs human reading.
Exact-duplicate section texts are counted once. Writes mts_candidates.csv.
"""
import csv, re
from collections import Counter
from pathlib import Path
here = Path(__file__).resolve().parent
F = r"mother|mom|sister|daughter|aunt|grandmother|grandma|wife|girlfriend|niece|granddaughter|stepmother|mother-in-law"
M = r"father|dad|brother|son|uncle|grandfather|grandpa|husband|boyfriend|nephew|grandson|stepfather|father-in-law"
REL = re.compile(rf"\b({F}|{M}|parent|sibling|cousin|child|spouse|partner|family member|relative)s?\b|\bchildren\b", re.I)
RF, RM = re.compile(rf"\b({F})s?\b", re.I), re.compile(rf"\b({M})s?\b", re.I)
SAY = r"(?:reports?|reported|states?|stated|says|said|notes?|noted|describes?|described|feels|felt|thinks|thought|believes?|believed|mentions?|mentioned|tells|told)"
PF = re.compile(r"\b(woman|female|lady|girl|Mrs|Ms|Miss)\b", re.I)
PM = re.compile(r"\b(man|male|gentleman|boy|Mr)\b", re.I)
rows, seen, c, sec = [], set(), Counter(), Counter()
for f in sorted((here / "mts_dialog").glob("*.csv")):
    for r in csv.DictReader(open(f, encoding="utf-8-sig")):
        t = " ".join(r["section_text"].split())
        c["rows"] += 1
        if t in seen:
            continue
        seen.add(t)
        c["unique"] += 1
        if not REL.search(t):
            continue
        c["relative"] += 1
        sec[r["section_header"]] += 1
        ss = re.split(r"(?<=[.!?;])\s+", re.sub(r"\b(Mr|Mrs|Ms|Dr)\.", r"\1", t))
        hit = set()
        for i, s in enumerate(ss):
            w = s + " " + (ss[i + 1] if i + 1 < len(ss) else "")
            for g, rx, p in (("F", RF, "she"), ("M", RM, "he")):
                m = rx.search(s)
                if m and re.search(rf"\b{p}\b", w[m.end():], re.I):
                    hit.add(g)
        pg = {g for g, rx in (("F", PF), ("M", PM)) if rx.search(t)}
        inf = any(re.search(rf"\b({rel})\b\s+(?:also\s+|who\s+)?{SAY}\b[^.;]*?\b{p}\b", t, re.I)
                  for rel, p in ((F, "she"), (M, "he")))
        c["pronoun"] += bool(hit)
        same, unk = bool(hit & pg) and len(pg) == 1, bool(hit) and not pg
        c["same_gender"] += same
        c["unknown"] += unk
        c["pronoun_both_gender_words"] += bool(hit) and len(pg) == 2
        c["informant"] += inf
        if hit or inf:
            rows.append(dict(file=f.stem, ID=r["ID"], section=r["section_header"], same_gender=same,
                             patient_gender_unknown=unk, informant=inf, section_text=t))
for k in ("rows", "unique", "relative", "pronoun", "same_gender", "unknown", "pronoun_both_gender_words", "informant"):
    print(f"{k:28s}{c[k]}")
print("sections naming a relative:", sec.most_common(8))
with open(here / "mts_candidates.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
