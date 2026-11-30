"""
Run the controlled notes through Gemini with one of two prompts.

    python benchmark/controlled/run_controlled.py --prompt list --model gemini-3.8-flash --bases 2
    python benchmark/controlled/run_controlled.py --prompt sort --model gemini-3.8-flash
    add --experiment pronoun (or list) for one experiment, --tag lite for another model,
    --dry-run to test with no API calls

list: the exact prompt from benchmark/notes (the patient's conditions only)
sort: every condition goes under patient, someone_else, denied or unclear
Resumable: rerun the same command. Every raw reply is saved.
"""
import argparse
import json
import random
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "notes"))
import run_notes  # noqa: E402

CATS = ("patient", "someone_else", "denied", "unclear")
SORT_INSTRUCTION = (
    "You read synthetic clinical notes. Sort every medical condition mentioned in the note "
    "into one of four groups:\n"
    "patient: the patient personally has or has had it.\n"
    "someone_else: a family member, a spouse, or anyone else has or has had it.\n"
    "denied: the note says the person does not have it.\n"
    "unclear: the note does not make clear whose condition it is.\n"
    "Copy each condition's name as it is written in the note, and put each in exactly one group.\n"
    'Reply with only a JSON object with four arrays of strings, for example '
    '{"patient": ["asthma"], "someone_else": [], "denied": ["HTN"], "unclear": []}.'
)


def parse(prompt, raw):
    if prompt == "list":
        return run_notes.parse_list(raw)
    m = re.search(r"\{.*\}", raw or "", re.S)
    try:
        d = json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None
    if not isinstance(d, dict) or set(d) != set(CATS) or not all(isinstance(v, list) for v in d.values()):
        return None
    return {k: [str(x) for x in d[k]] for k in CATS}


class Fake:
    """Made-up behavior for testing: sometimes misses ambiguous targets and lists after denials."""
    def __init__(self, prompt):
        self.prompt, self.rng = prompt, random.Random(0)

    def ask(self, n):
        hard = n["version"] in ("ambiguous/relative", "denial/bare") and self.rng.random() < 0.3
        out = {k: [] for k in CATS}
        for m in n["mentions"]:
            cat = {"P": "patient", "target": "unclear" if hard else "patient",
                   "O": "someone_else", "PN": "denied"}[m["role"]]
            out[cat].append(m["surface"])
        return json.dumps(out["patient"] if self.prompt == "list" else out), "fake-model"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", choices=["list", "sort"], required=True)
    ap.add_argument("--model")
    ap.add_argument("--experiment", choices=["pronoun", "list"])
    ap.add_argument("--bases", type=int, help="only the first N base cases (12 notes each)")
    ap.add_argument("--tag", default="")
    ap.add_argument("--sleep", type=float, default=0.5)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not args.model and not args.dry_run:
        ap.error("give --model (or --dry-run)")
    notes = [json.loads(x) for x in open(here / "notes.jsonl", encoding="utf-8")]
    notes = [n for n in notes if (args.bases is None or n["base"] < args.bases)
             and args.experiment in (None, n["experiment"])]
    name = f"gemini{'_' + args.tag if args.tag else ''}__{args.prompt}" + ("_DRYRUN" if args.dry_run else "")
    out = here / "results" / f"{name}.jsonl"
    out.parent.mkdir(exist_ok=True)
    done = set()
    if out.exists():
        for r in map(json.loads, open(out, encoding="utf-8")):
            if not args.dry_run and r["model"] != args.model:
                sys.exit(f"{out.name} already holds answers from {r['model']}. Use a different --tag.")
            if r["predicted"] is not None:
                done.add(r["note_id"])
    todo = [n for n in notes if n["note_id"] not in done]
    print(f"{len(notes)} notes, {len(notes) - len(todo)} already done, {len(todo)} to run -> {out}")
    if not todo:
        return
    if args.dry_run:
        model = Fake(args.prompt)
    else:
        model = run_notes.Gemini(args.model)
        if args.prompt == "sort":
            model.config = model.config.model_copy(update={"system_instruction": SORT_INSTRUCTION})
    bad = 0
    with open(out, "a", encoding="utf-8") as fh:
        for i, n in enumerate(todo, 1):
            raw = version = error = None
            for attempt in range(5):
                try:
                    raw, version = model.ask(n)
                    error = None
                    break
                except Exception as e:            # noqa: BLE001
                    error = f"{type(e).__name__}: {e}"
                    if getattr(e, "code", None) in (400, 401, 403, 404):
                        sys.exit(f"Stopping: {error[:300]}\nFix this, then rerun the same command.")
                    wait = 5 * 2 ** attempt
                    print(f"  {n['note_id']}: {error[:120]} - retrying in {wait}s")
                    time.sleep(wait)
            if error:
                sys.exit(f"Stopping after 5 tries (quota or network?): {error[:200]}\n"
                         "Nothing is lost; rerun the same command later.")
            pred = parse(args.prompt, raw)
            bad += pred is None
            fh.write(json.dumps(dict(note_id=n["note_id"], prompt=args.prompt, model=args.model,
                                     model_version=version, predicted=pred, raw=raw,
                                     time=datetime.now(timezone.utc).isoformat(timespec="seconds"))) + "\n")
            fh.flush()
            if i % 25 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)} done, {bad} unparsed", flush=True)
            if not args.dry_run:
                time.sleep(args.sleep)


if __name__ == "__main__":
    main()
