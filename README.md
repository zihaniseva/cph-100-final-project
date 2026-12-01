# Whose Condition Is It? How Test Design Changes What We Conclude About an LLM

**How do a test's sentences, output format and scoring affect conclusions about whether a large language model (LLM) can tell a patient's conditions from someone else's?**

CPH 100 Final Project · Eva ([@zihaniseva](https://github.com/zihaniseva)), working solo · Fall 2026

A clinical note can mention conditions of the patient and of other people. This project studies how the way we test an LLM on telling them apart changes the conclusion. It tests written, synthetic text, and does not test an AI scribe or clinical performance.

## The four parts

| Part | Material | Task | Run on | Folder |
| --- | --- | --- | --- | --- |
| Sentences | 600 synthetic sentences, 12 structures | label the target condition PATIENT or OTHER | Gemini 3.8 Flash, Gemini 3.1 Flash Lite, keyword rule | [`benchmark/`](benchmark/) |
| Whole notes | 150 synthetic notes, 1,838 conditions | list the patient's conditions | Flash, keyword rule | [`benchmark/notes/`](benchmark/notes/) |
| Pronoun experiment | 600 synthetic notes: 100 cases × 6 versions | list the patient's conditions, or sort all conditions into four groups | Flash | [`benchmark/controlled/`](benchmark/controlled/) |
| Realism check | MTS-Dialog: 237 sections counted, 30 labeled | compare with the 150 notes | no model | [`benchmark/external/`](benchmark/external/) |

The keyword rule is a simplified version of ConText (Harkema et al., 2009).

## Main results

**The sentences and the scoring unit matter.** Both Gemini models labeled 600/600 sentences correctly. The keyword rule got 100% of typical sentences and 80% of stress tests, which were partly chosen to defeat rules like it. On the same notes, the keyword rule handled 85.4% of conditions correctly but got 7.3% of whole notes fully right. For Flash, the figures were 99.5% and 95.3%.

![Two systems under four ways of testing and scoring](benchmark/figures/fig1_test_type.png)

**Wording, output format and answer key matter.** When a relative's condition came first, Flash left the target condition out of the patient's list in 68 of 100 notes with an ambiguous pronoun and 0 of 100 with a clear one. With a prompt that offered an "unclear" group, it called 86 of the 100 ambiguous targets unclear and 0 of the 100 clear ones. Both [predictions](benchmark/controlled/PREDICTIONS.md) were committed before the runs and supported. The author's labels differed: 10 of 10 ambiguous excerpts in this condition were read as the patient's.

![Where the target condition went in each version](benchmark/figures/fig2_pronoun.png)

**The notes are not typical notes.** A relative's condition is stated in 150/150 of our family/social history sections and 9/20 of those sampled from MTS-Dialog, and in 112/150 and 1/10 of the HPIs.

![Our notes compared with MTS-Dialog](benchmark/figures/fig3_realism.png)

## Limitations

- Ambiguous sentences have no verified answer, so "left out" is not automatically an error.
- All labels come from one rater, the author, who knew the hypotheses. Some labels were changed after the definitions were clarified or after an AI assistant pointed items out. Details are in the notes linked below.
- The text is synthetic, and the pronoun experiment uses one sentence frame. Results do not show how often this pattern occurs in practice.
- The list and sort prompts differ in more than the "unclear" group.
- One model provider, with one run per item.

How the labels were made and changed: [pronoun labels](benchmark/controlled/LABEL_NOTES.md), [naturalness ratings](benchmark/RECHECK_NOTES.md), [error categories](benchmark/notes/ERROR_NOTES.md), [MTS-Dialog labels](benchmark/external/README.md).

## Reproduce

Scoring uses saved model answers, so it needs no API key. From the repo root:

```bash
python benchmark/keyword_baseline.py                 # keyword rule on the sentences
python benchmark/analyze.py                          # sentences
python benchmark/notes/analyze_notes.py              # whole notes
python benchmark/controlled/analyze_controlled.py    # pronoun experiment
python benchmark/recheck.py score                    # naturalness ratings
python benchmark/make_figures.py                     # figures (needs matplotlib)
```

The MTS-Dialog files are not included. To rerun that part, download them as described in [`benchmark/external/README.md`](benchmark/external/README.md). Scripts named `run_*.py` call the Gemini API (`pip install google-genai`, with `GEMINI_API_KEY` set in the terminal, never in a file). The full sentence dataset and its generator are in [`data/`](data/).

## Sources and assistance

- MTS-Dialog: Ben Abacha, A., Yim, W., Fan, Y., & Lin, T. (2023). An empirical study of clinical note generation from doctor-patient encounters. *EACL*, 2291–2302. [doi](https://doi.org/10.18653/v1/2023.eacl-main.168). [Data](https://github.com/abachaa/MTS-Dialog), CC BY 4.0. Files in `benchmark/external/` contain excerpts.
- ConText: Harkema, H., Dowling, J. N., Thornblade, T., & Chapman, W. W. (2009). *Journal of Biomedical Informatics, 42*(5), 839–851. [doi](https://doi.org/10.1016/j.jbi.2009.05.002).
- Claude Code (Anthropic) assisted with synthetic data, code, analysis, figures, literature search and documentation.
