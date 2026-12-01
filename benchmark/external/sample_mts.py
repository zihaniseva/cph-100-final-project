"""Draw the MTS-Dialog sample in SAMPLING_RULES.md and compare it with our notes. No model is used.
    python3 -I benchmark/external/sample_mts.py
"""
import csv, json, random, re, statistics as st
from collections import Counter
from pathlib import Path
here = Path(__file__).resolve().parent
REL = re.compile(r"\b(mother|mom|father|dad|sister|brother|daughter|son|aunt|uncle|grandmother|grandma|grandfather|"
                 r"grandpa|cousin|niece|nephew|sibling|parent|child|wife|husband|spouse|partner)s?\b|\bchildren\b", re.I)
COND = re.compile(r"\b(cancer|carcinoma|diabet\w*|heart (?:disease|attack|failure|problems?)|MI|CVA|stroke|hypertension|"
                  r"high blood pressure|asthma|depress\w+|bipolar|schizophreni\w+|anxiety|seizures?|epilepsy|leukemia|"
                  r"lymphoma|melanoma|dementia|alzheimer\w*|parkinson\w*|arthritis|kidney (?:disease|stones|failure)|"
                  r"thyroid|hypothyroidism|cholesterol|glaucoma|COPD|emphysema|tuberculosis|TB|coronary|migraines?|lupus|"
                  r"anemia|eczema|hepatitis|tumor|infections?|pancreatitis|cirrhosis|gout|osteoporosis|fever|cough|pain|"
                  r"headaches?|vomiting|diarrhea|CAD|CHF|HTN|DM2?|HLD|AFib|fibrillation|psoriasis|sclerosis|"
                  r"Huntington\w*|Crohn\w*|apnea|scoliosis|celiac)\b", re.I)
def sents(t): return [s for s in re.split(r"(?<=[.!?;])\s+", re.sub(r"\b(Mr|Mrs|Ms|Dr)\.", r"\1", t)) if s.strip()]
def measure(texts):
    ss = [s for t in texts for s in sents(t)]
    n, w = len(texts), [len(t.split()) for t in texts]
    k = Counter(m.group().lower().rstrip("s") for t in texts for m in REL.finditer(t))
    per = lambda f: f"{100 * sum(map(f, texts)) / n:.0f}%"
    return {"sections": n, "median words": st.median(w), "mean sentences": f"{len(ss) / n:.1f}",
            "mean words per sentence": f"{sum(w) / len(ss):.1f}",
            "condition words per 100 words": f"{100 * sum(len(COND.findall(t)) for t in texts) / sum(w):.1f}",
            "family words per 100 words": f"{100 * sum(len(REL.findall(t)) for t in texts) / sum(w):.1f}",
            "% sections using Mr/Ms/Mrs": per(lambda t: bool(re.search(r"\b(Mr|Ms|Mrs)\b", t))),
            "% sections with he/she": per(lambda t: bool(re.search(r"\b(he|she)\b", t, re.I))),
            "% sentences naming both a relative and a condition": f"{100 * sum(bool(REL.search(s) and COND.search(s)) for s in ss) / len(ss):.0f}%",
            "% sentences with no condition word": f"{100 * sum(not COND.search(s) for s in ss) / len(ss):.0f}%",
            "top family words": ", ".join(f"{a} {b}" for a, b in k.most_common(6))}
picked = {r["note_section"] for r in csv.DictReader(open(here / "mts_label_sheet.csv", encoding="utf-8-sig"))}
pool = {}
for f in sorted((here / "mts_dialog").glob("*.csv")):
    for r in csv.DictReader(open(f, encoding="utf-8-sig")):
        t = " ".join(r["section_text"].split())
        if r["section_header"] in ("FAM/SOCHX", "GENHX") and REL.search(t) and len(t.split()) <= 150 and t not in picked:
            pool.setdefault(t, dict(source=f"{f.stem} ID {r['ID']}", section=r["section_header"], text=t))
rng, sample = random.Random(100), []
for sec, n in (("FAM/SOCHX", 20), ("GENHX", 10)):
    p = [v for v in pool.values() if v["section"] == sec]
    print(sec, "pool", len(p))
    sample += rng.sample(p, n)
for i, s in enumerate(sample, 1): s["item"] = f"s{i:02d}"
ours = {"FAM/SOCHX": [], "GENHX": []}
for n in map(json.loads, open(here.parent / "notes" / "notes.jsonl", encoding="utf-8")):
    d = dict(re.findall(r"(?m)^([A-Z ]+): (.*)$", n["text"]))
    ours["FAM/SOCHX"].append(" ".join(d[k] for k in ("FAMILY HISTORY", "SOCIAL HISTORY") if k in d))
    ours["GENHX"].append(d["HPI"])
out = []
for sec in ours:
    cols = {"ours": measure(ours[sec]), "mts_sample": measure([s["text"] for s in sample if s["section"] == sec]),
            "mts_pool": measure([v["text"] for v in pool.values() if v["section"] == sec])}
    for m in cols["ours"]:
        out.append(dict(section=sec, measure=m, **{c: v[m] for c, v in cols.items()}))
        print(f"{sec:10s}{m:52s}{cols['ours'][m]!s:>45} | {cols['mts_sample'][m]!s:>45} | {cols['mts_pool'][m]}")
for name, rows in (("comparison.csv", out), ("mts_sample.csv", [{k: s[k] for k in ("item", "section", "source", "text")} for s in sample])):
    with open(here / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
