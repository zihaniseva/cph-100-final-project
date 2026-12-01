"""Naturalness check: do forms like our 12 sentence templates occur in MTS-Dialog notes and dialogues?
Broad regexes propose matches (precision varies, so read form_matches.csv). No model is used.
    python3 -I benchmark/external/count_forms.py

Known problem: the informant pattern needs a condition from the list C, so it finds 0 although 23 notes have a
relative reporting something (see README.md). Left as run; do not cite its informant count.
Note forms are third person; dialogue forms are the first-person counterpart. Unit: one unique section/dialogue.
"""
import csv, re
from pathlib import Path
here = Path(__file__).resolve().parent
R = (r"(?:(?:maternal|paternal|great|half|step)[- ]?)*(?:mother|mom|father|dad|sister|brother|daughter|son|aunt|uncle|"
     r"grandmother|grandma|grandfather|grandpa|cousin|niece|nephew)s?")
NB = r"(?:wife|husband|partner|spouse|boyfriend|girlfriend|fianc[eé]e?)"
C = (r"(?:cancer|carcinoma|diabet\w*|heart (?:disease|attack|failure)|MI\b|stroke|hypertension|high blood pressure|asthma|"
     r"depress\w+|bipolar|schizophreni\w+|anxiety|seizure\w*|epilep\w+|leukemia|lymphoma|melanoma|dementia|alzheimer\w*|"
     r"parkinson\w*|arthritis|kidney \w+|thyroid|cholesterol|glaucoma|COPD|emphysema|tubercul\w+|\bTB\b|coronary|migraine\w*|"
     r"lupus|anemia|alcohol\w*|allerg\w+|eczema|hepatitis|tumor\w*|infection\w*)")
P = r"(?:his|her|the patient's|patient's)"
S = r"[^.;?!\n]"
HAVE = r"(?:has|had|have|having|suffers?|suffered|diagnosed|developed)"
NOTE = {
 "narrative": rf"\b(?:{P} )?{R}\b(?: also| recently)? (?:has|had|was diagnosed|with)\b{S}{{0,40}}{C}",
 "age_and_death": rf"\b{R}\b{S}{{0,25}}\b(?:died|deceased|passed away|at (?:the )?age|in (?:his|her) \d0)\b{S}*{C}",
 "fh_trigger_phrase": rf"family (?:medical )?history (?:is |was )?(?:\w+ )?(?:significant |positive |remarkable |notable |strong )?(?:for|of){S}*{C}",
 "patient_subject_family_history": rf"\b(?:he|she|patient|Mr\.? \w+|Mrs\.? \w+|Ms\.? \w+) (?:has|had|reports) (?:a |an )?(?:\w+ )?family history",
 "negation_scope": rf"\b(?:no|denies|denied|negative)\b{S}{{0,25}}family history|no (?:known )?history of{S}*in (?:the |his |her )?family",
 "section_fragment": rf"\b{R}\s*(?::|--?|\()\s*{S}{{0,30}}{C}|{C}\s*(?:--|-|\(|in)\s*(?:{P} )?{R}\b",
 "non_blood_relative": rf"\b{NB}\b{S}{{0,25}}\b(?:has|had|with|diagnosed|suffers)\b{S}*{C}",
 "multi_relative_negation": rf"\b{R}\b{S}*{C}{S}*\b(?:but|however)\b{S}*\b(?:no|denies|not|without)\b{S}*{C}",
 "contrast": rf"\b(?:he|she|patient|Mr\.? \w+|Ms\.? \w+) (?:has|had){S}*{C}{S}*\b(?:and|but|while)\b {P} {R} {HAVE}{S}*{C}",
 "long_distance": rf"\b{R}, who\b{S}*,{S}*\b{HAVE}\b{S}*{C}",
 "informant": rf"\b(?:{R}|{NB}) (?:also )?(?:reports?|reported|states?|stated|says|said|notes?|noted|describes?) (?:that )?{S}*\b(?:has|had|have|having|is|was)\b{S}*{C}",
 "pronoun_coreference": rf"\b(?:with|accompanied by) (?:his|her) {R}[^?!\n]{{0,80}}\.\s+(?:He|She) (?:has|had){S}*{C}",
 "relative_then_pronoun (added)": rf"\b{R}\b{S}*{C}{S}*[.;]\s+(?:He|She)(?: also)? (?:has|had){S}*{C}",
}
I = r"\b(?:my|his|her)"
DIAL = {
 "narrative": rf"{I} {R}(?:'s)?\b(?: also)? (?:has|had|have|got|was diagnosed|suffers?){S}{{0,40}}{C}",
 "age_and_death": rf"{I} {R}\b{S}{{0,25}}\b(?:died|passed)\b{S}*{C}",
 "fh_trigger_phrase": rf"family history (?:of|for){S}*{C}|\b(?:runs? in|in) (?:my|the|your) family",
 "patient_subject_family_history": r"\b(?:I|you) (?:do )?(?:have|had) (?:a |an |any )?(?:\w+ )?family history",
 "negation_scope": r"\bno (?:known )?family history|no history of[^.?!\n]*in (?:my|the|your) family",
 "section_fragment": None,
 "non_blood_relative": rf"{I} {NB}\b{S}{{0,25}}\b(?:has|had|got|diagnosed|suffers)\b{S}*{C}",
 "multi_relative_negation": rf"{I} {R}\b{S}*{C}{S}*\bbut\b{S}*\b(?:no|not|don't|doesn't|never)\b",
 "contrast": rf"\bI (?:have|had){S}*{C}{S}*\b(?:and|but|while)\b my {R} {HAVE}{S}*{C}",
 "long_distance": rf"\b{R}, who\b{S}*,{S}*\b{HAVE}\b{S}*{C}",
 "informant": rf"{I} (?:{R}|{NB}) (?:says|said|tells|told|noticed|thinks|thought){S}*",
 "pronoun_coreference": rf"\b{R}\b{S}*[.?!]\s+(?:\w+:\s+)?(?:He|She) (?:also )?(?:has|had){S}*{C}",
 "relative_then_pronoun (added)": rf"{I} {R}\b{S}*{C}{S}*[.;]\s+(?:He|She)(?: also)? (?:has|had){S}*{C}",
}
rows = [r for f in sorted((here / "mts_dialog").glob("*.csv")) for r in csv.DictReader(open(f, encoding="utf-8-sig"))]
out = []
for where, col, pats in (("note", "section_text", NOTE), ("dialogue", "dialogue", DIAL)):
    texts = {}
    for r in rows:
        texts.setdefault(" ".join(r[col].split()) if where == "note" else r[col].strip(), r)
    print(f"{where}: {len(texts)} unique texts")
    for name, p in pats.items():
        hits = [(t, r, m) for t, r in texts.items() if p and (m := re.search(p, t, re.I if where == "dialogue" or "pronoun" not in name else 0))]
        print(f"  {name:34s}{len(hits) if p else 'n/a'}")
        out += [dict(where=where, form=name, ID=r["ID"], section=r["section_header"],
                     match=" ".join(m.group().split())) for t, r, m in hits]
    if where == "dialogue":
        sp = {}
        for t in texts:
            for s in set(re.findall(r"(?m)^(\w+):", t)):
                sp[s] = sp.get(s, 0) + 1
        print("  speakers (dialogues containing each):", sorted(sp.items(), key=lambda x: -x[1])[:8])
with open(here / "form_matches.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
