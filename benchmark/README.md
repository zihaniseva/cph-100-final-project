# Benchmark: does LLM accuracy on experiencer attribution depend on the test?

Everything runs from the repo root. Only the `run_*.py` scripts need an API key (`GEMINI_API_KEY`, never in a file).

| Part | Folder | Status |
| --- | --- | --- |
| Sentence test: 600 sentences, 12 structures | this folder | done: Flash and Flash Lite 600/600, keyword 500/600 |
| Whole notes: list the patient's conditions | [`notes/`](notes/) | done: Flash and keyword |
| Controlled pronoun experiment | [`controlled/`](controlled/) | done: Flash, both prompts; label sheet B not collected |
| Realism check against MTS-Dialog | [`external/`](external/) | done: no model run |
| Naturalness ratings, two rounds | `handcheck_sheet.csv`, `recheck_sheet.csv` | done, see [RECHECK_NOTES.md](RECHECK_NOTES.md) |
| Figures | `make_figures.py` -> `figures/` | done |

Not run: few-shot prompting, the repeat-run stability check, Flash Lite on notes, and the list experiment.

Score again with `python benchmark/analyze.py` (sentences). Both `analyze*.py` scripts keep any error
categories already entered by hand; `notes/results/error_categories_final.csv` is a backup.

## The test set

600 sentences: 50 from each of the 12 sentence structures in `data/`, 25 PATIENT and 25 OTHER in every structure, and 112 minimal pairs kept whole.

- **Set A ("typical")**: the 2 plain structures, 100 sentences.
- **Set B ("stress test")**: the other 10 structures, 500 sentences.

## Hand-check guide

For each row, `label_ok` is Y if the label names the person the target condition is mentioned **about**. A negated mention still counts: "her cousin has no history of eczema" is about the cousin, so it's OTHER. `natural` is Y if a clinician could plausibly write the sentence. Result: 100/100 labels OK and 76/100 natural. All sentences were kept; results are reported for all rows and for the natural ones.

## Keyword baseline, already scored

A ConText-style rule: a relative, spouse, or family-history word opens a scope until the end of the clause, and a target inside that scope is OTHER. It scores 100% on set A and 80% on set B. All of its errors come from four structures where it scores 50%: informant, long distance, pronoun coreference, and non-blood relative. The other eight structures don't trip it up at all, which is worth discussing in the write-up.

## Design choices to be ready to explain

- The task definition in `prompts.py`, especially how negated mentions are labeled
- Why temperature is 0 and why every raw response is saved
- What minimal-pair consistency adds over plain accuracy
- What `composition.csv` shows: how a headline accuracy shifts as hard sentences make up more of a test set
