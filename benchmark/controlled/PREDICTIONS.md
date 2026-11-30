# Predictions, written before any model saw these notes

The ideas came from an error analysis of the 150 note-level results (10 misses), so that data cannot
confirm them. These are tests on new notes. "Not listed" means the target condition was not put in the
patient's list.

**Scope, decided Nov 30 before any controlled note was run on a model:** only the pronoun experiment
(600 notes, 100 base cases x 6 versions) will be run. The list experiment, including a planned test of
denials (formerly H2), was dropped to save time and because its bare-list format is partly an artifact of
the note generator. Its 600 notes stay in `notes.jsonl` but are not used.

Primary tests (exact McNemar, two-sided, Holm-corrected over the two, gemini-3.8-flash, 100 base cases):

- **H1, pronoun:** after a sentence about the relative, the target is not listed more often when the
  pronoun is ambiguous than when its gender makes it clear (list prompt).
- **H2, uncertainty:** with the sort prompt, ambiguous targets go to "unclear" more often than clear ones
  (after a sentence about the relative).

All other comparisons in `analyze_controlled.py` are secondary and uncorrected; describe them as exploratory.
For ambiguous sentences "patient" is the design's reading, not a verified truth, so "not listed" there is
not automatically an error. Human labels show how people read them.

If a run stops short of 100 bases, report the number completed and don't choose the stopping point
by looking at the results.
