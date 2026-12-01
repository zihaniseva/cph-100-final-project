# External check on MTS-Dialog (stage 1, exploratory, no model run)

Data: MTS-Dialog (Ben Abacha et al., EACL 2023), CC BY 4.0, https://github.com/abachaa/MTS-Dialog,
downloaded Nov 30, 2026. The four main CSVs go in `mts_dialog/` (not committed). `mts_candidates.csv` and
`mts_label_sheet.csv` contain excerpts of it.

Run `python3 -I benchmark/external/count_mts.py`. The rules were written before any counts were seen.

| Count | n |
|---|---|
| Section texts | 1,701 |
| Unique section texts | 1,502 |
| Name a relative | 303 |
| Same-gender he/she follows a relative (same or next sentence) | 59 |
| ...patient gender shown by a gender word and matching | 14 |
| ...no gender word for the patient | 38 |
| Match the "relative reports (that) he/she" form | 6 |

Limits:
- Counts are candidates, not ambiguous cases. Many are clear on reading.
- The rules look for gender words ("woman", "Mr") and ignore "his"/"her", so 14 is not a count of same-gender
  cases, and 38 is not a count of truly unknown gender.
- Not everything is caught (plurals, intervening sentences, dialogue text), so these are not prevalence rates.
- All 59 were read by Claude, an AI assistant, which picked 10 with a condition or finding worth a human
  label, deliberately mixing seemingly clear and seemingly unclear ones. The selection is not random, so no
  rate can be computed from the sheet. Nobody has labeled it yet.

# Naturalness check: do our template forms occur in MTS-Dialog? (exploratory, Nov 30)

`python3 -I benchmark/external/count_forms.py` searches 1,502 unique notes and 1,696 unique dialogues for
forms like our 12 structures and writes `form_matches.csv`. No model was run.

- The unit is sections or dialogues with at least one regex match. Only samples of the long match lists were read.
- Regexes use a fixed condition list and broad but imperfect patterns. **Zero means not found by this search,
  not that the form never occurs.** Example: the informant pattern finds 0, but a note with "Mom states she has
  been diagnosed with MRSA" exists (MRSA is not in the list).
- Dialogue patterns are first-person counterparts and some are looser (`fh_trigger_phrase` counts any "in your
  family"), so note and dialogue counts cannot be compared to each other.
- Some matches are false: in `relative_then_pronoun`, 1 of the 4 note matches is a real case.
- MTS-Dialog notes come from MTSamples and its dialogues were written from the notes, so neither is a
  recording of real visits. This checks form, not real-world frequency.
- The grouping of structures by match count was made after seeing the counts.

## Correction and note-level comparison (Nov 30)

The informant count of 0 above is misleading: that pattern required a condition from a fixed list. A direct
search for a family member followed by a reporting verb finds 23 notes ("mother states...", "daughter reports
that..."). Most report symptoms, behavior or exposures, and many patients are children. So informant is
a form seen in notes, while "relative reports that [patient] has [diagnosis]" was not found. Do not claim that all four forms the
keyword baseline fails on are rare. Non-blood relative, long distance and pronoun coreference remain at 0-1.

Our 150 notes have a median of 98.5 words and about 6 family/spouse words each. MTS-Dialog items are single
sections (168 unique family/social sections naming a relative, median 23.5 words), so whole-note length and
density cannot be compared directly.

## Random sample and structure/content comparison (Nov 30)

Rules were fixed in `SAMPLING_RULES.md` before drawing; `sample_mts.py` draws 30 sections and writes
`comparison.csv`. `mts_sample_sheet.csv` is the labeling sheet (blank). Limits:
- The condition list includes the conditions in our notes but only some of those in MTS-Dialog, so condition
  density in MTS-Dialog is undercounted and the gap with ours is overstated.
- Our FAMILY and SOCIAL HISTORY sections were joined to match FAM/SOCHX.
- MTS-Dialog sections were selected for naming a relative and for being at most 150 words; ours were not.
- 20 + 10 sections give very wide uncertainty. The pool columns describe every eligible section.
- Claude's reading of the sample (not a human label, not blind): 9 of 20 FAM/SOCHX and 1 of 10 GENHX sections
  state a relative's condition, and none has an unclear attribution.

**Decision, Nov 30:** the MTS-Dialog sample is a realism check only. No model is run on it.

## Author labels on the 30-section sample (Nov 30)

One rater, not independent: the author had seen Claude's reading before labeling. Three versions are kept:

1. `mts_sample_labels_round1.csv`: first pass.
2. `mts_sample_labels_round2.csv`: all 30 rechecked after the definitions were clarified and after Claude pointed
   out s12 and s15. 12 attribution labels changed, all from "none": 11 to clear (s13, s18, s21-s25, s27-s30) and
   1 to unclear (s04). No relative-condition label changed.
3. `mts_sample_sheet.csv`: **final.** The author then asked to change s12 and s15, which Claude had twice flagged
   as differing from its own reading. Claude entered the values (s12 N/none to Y/clear; s15 Y/unclear to
   Y/clear), which match its reading. These two labels are therefore not independent of Claude's suggestion.

Final results:
- States a relative's condition: FAM/SOCHX 9/20 (95% CI 26-66%), GENHX 1/10 (2-40%). Before the last change,
  FAM/SOCHX was 8/20 (22-61%). Our notes, affirmed conditions only: 150/150 and 112/150.
- Attribution: 21 clear, 1 unclear (s04), 8 none. Before the last change: 19, 2, 9.
- All 10 sections stating a relative's condition are clear. Before the last change: 8 of 9.
- `closest_template` and `notes` are blank, so no reasons were recorded.
- Claude read none of the 30 as unclear; s04 is the remaining difference on that point. By Claude's reading, s04
  has no he/she that could mean either the patient or a same-gender relative with a condition.
