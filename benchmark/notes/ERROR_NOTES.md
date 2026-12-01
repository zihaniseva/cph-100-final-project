# Error categories for the 10 Gemini misses (Nov 30)

Categories are the author's, one rater, not blind to the post hoc patterns reported earlier or to the list of
suggested labels. Spelling is left as entered in `results/error_categories_final.csv`, a backup
copy. `analyze_notes.py` now keeps entered categories when rerun.

| Category (as entered) | Misses | Notes |
|---|---|---|
| Ambiguous pronouns | 5 (4 informant, 1 non-blood relative) | 4 |
| "Abbreviatied expression" (bare lists, e.g. "pancreatitis, atrial fibrillation.") | 4 | 2 |
| Unnecessary information ("His brother has depression, and Mr. Kim has asthma.") | 1 | 1 |

- The 10 misses come from 7 notes, so they are not 10 independent observations.
- The bare-list items are not medical abbreviations. All 4 follow a denial (4 of 24 such list items were missed,
  versus 0 of 191 other section-fragment items), so a bare list alone does not distinguish them. Post hoc.
- The contrast miss is explicit that the patient has asthma; "unnecessary information" is a proposed cause.
- Categories describe the text. They do not show why the model missed an item.
- Nov 30: asked whether "abbreviated expression" means a bare list with no subject or verb, the author answered yes.
  The report can call this category "bare condition lists". The entries themselves are unchanged.
