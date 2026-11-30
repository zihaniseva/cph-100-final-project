# Controlled experiment: ambiguity and context

100 base cases, each written in 6 versions (600 notes), to test a pattern seen in the note-level errors:
omissions when a pronoun could mean the patient or a relative.
Predictions are in [PREDICTIONS.md](PREDICTIONS.md). Commit them before the first real run.

| Experiment | Factor 1 | Factor 2 |
| --- | --- | --- |
| Pronoun | clear / ambiguous / patient named | sentence before: neutral / same relative has a condition |

`notes.jsonl` also holds 600 notes for a list experiment that was dropped before any run (see the predictions),
so always pass `--experiment pronoun`.

From the repo root, with `GEMINI_API_KEY` set:

```bash
python3 benchmark/controlled/run_controlled.py --prompt list --experiment pronoun --model gemini-3.8-flash
python3 benchmark/controlled/run_controlled.py --prompt sort --experiment pronoun --model gemini-3.8-flash
python3 benchmark/controlled/analyze_controlled.py
```

For Flash Lite, add `--model gemini-3.1-flash-lite --tag lite`. Runs resume where they stopped.

**Labeling:** you fill in `label_sheet_A.csv`, a classmate fills in `label_sheet_B.csv` (patient / other /
unclear). Don't open `label_key.csv` or discuss items until both are finished. Anyone who has studied the
design isn't fully blind to it; say so in the write-up.

## Limits

- Clear and ambiguous versions use relatives of different gender; nothing else can make the pronoun clear.
  "Named" uses the same relative as "ambiguous", so it checks that this isn't what drives the result.
- The sort prompt differs from the list prompt in more than "unclear" (it asks for every condition), so
  comparing the two prompts doesn't isolate that option. H2 compares versions within the sort prompt.
- The preceding-sentence factor in the pronoun experiment adds a sentence, so it also changes length.
- Templated text, one run per note.
