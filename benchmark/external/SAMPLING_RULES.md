# Sampling rules (written before the sample was drawn, Nov 30)

Question: do our synthetic notes resemble MTS-Dialog notes in structure and content?

- Pool: unique MTS-Dialog section texts (exact duplicates once) naming a relative or spouse (the REL pattern in
  `sample_mts.py`), sections FAM/SOCHX and GENHX, at most 150 words. The 10 hand-picked excerpts in
  `mts_label_sheet.csv` are excluded.
- Sample: 20 FAM/SOCHX and 10 GENHX, seed 100, no replacement and no swapping. All 30 are kept, including ones
  with no condition.
- Strata are sampled separately and reported separately; a combined figure is not an estimate for the corpus.
- Comparison: the same measures are computed on our 150 notes, using only their HPI and FAMILY/SOCIAL HISTORY
  sections. Measures are descriptive (no tests).
- Content rules: kinship words, reference forms for the patient, third-person pronouns, and conditions per
  sentence using our own condition list plus common terms.
- Known before this was written: the 59 pronoun candidates and the first 23 reporting-verb matches had been read.
