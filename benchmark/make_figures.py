"""Three report figures from the saved results (needs matplotlib).  python3 benchmark/make_figures.py"""
import csv, json
from math import sqrt
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
here = Path(__file__).resolve().parent
BLUE, ORANGE, AQUA, GRAY, INK, MUTED = "#2a78d6", "#eb6834", "#1baf7a", "#c9c8c2", "#0b0b0b", "#52514e"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.edgecolor": GRAY,
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK, "figure.facecolor": "white",
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 220})
rd = lambda p: list(csv.DictReader(open(here / p, encoding="utf-8-sig")))
def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * max(0, c - h), 100 * min(1, c + h)
def save(fig, name):
    fig.savefig(here / "figures" / name, bbox_inches="tight"); plt.close(fig)

# Figure 1: the same systems under four ways of testing and scoring
T = {r["id"]: r for r in rd("test_set.csv")}
def sent(f, sets):
    P = {r["id"]: r["prediction"] for r in map(json.loads, open(here / f"results/{f}.jsonl"))}
    ids = [i for i, r in T.items() if r["test_set"] in sets]
    return sum(P[i] == T[i]["label"] for i in ids), len(ids)
S = sorted({r["test_set"] for r in T.values()})
notes = {r["method"]: round(float(r["exact_match_notes_%"]) * int(r["notes_scored"]) / 100)
         for r in rd("notes/results/tables/summary.csv")}
by = rd("notes/results/tables/by_structure.csv")
def mentions(method):           # every condition mention in the notes, handled correctly or not
    n = sum(int(r["n"]) for r in by if r["method"] == method)
    return n - sum(int(r["errors"]) for r in by if r["method"] == method), n
groups = [f"Typical sentences\n(n={sent('keyword', S[:1])[1]})", f"Stress-test sentences\n(n={sent('keyword', S[1:])[1]})", f"Conditions in notes\n(n={mentions('keyword')[1]:,})", "Whole notes,\nall correct (n=150)"]
fig, ax = plt.subplots(figsize=(7.4, 3.1))
for off, f, n, c, lab in ((-.19, "keyword", "keyword", GRAY, "Keyword baseline"), (.19, "gemini_zero_shot", "gemini", BLUE, "Gemini 3.8 Flash")):
    v = [sent(f, S[:1]), sent(f, S[1:]), mentions(n), (notes[n], 150)]
    y = [100 * k / m for k, m in v]
    ci = [wilson(k, m) for k, m in v]
    ax.bar([i + off for i in range(4)], y, .34, color=c, label=lab,
           yerr=[[max(0, a - l) for a, (l, h) in zip(y, ci)], [max(0, h - a) for a, (l, h) in zip(y, ci)]], error_kw=dict(ecolor=MUTED, lw=1))
    for i, (a, (l, h)) in enumerate(zip(y, ci)):
        ax.text(i + off, max(a, h) + 1.5, f"{a:.1f}%", ha="center", va="bottom", fontsize=8.5)
ax.set_xticks(range(4), groups); ax.set_ylim(0, 112); ax.set_yticks([0, 25, 50, 75, 100]); ax.set_ylabel("% correct")
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(.5, 1.17), ncol=2); ax.tick_params(length=0)
save(fig, "fig1_test_type.png")

# Figure 2: pronoun experiment
rates = {(r["run"], r["version"]): r for r in rd("controlled/results/tables/rates.csv")}
hum = {r["version"]: r for r in rd("controlled/results/tables/human.csv") if r["labeler"] == "A"}
V = [(p, c) for p in ("clear", "named", "ambiguous") for c in ("neutral", "relative")]
fig, axs = plt.subplots(1, 3, figsize=(8.2, 3.0), sharey=True)
COL = dict(patient=BLUE, omitted=GRAY, unclear=ORANGE, someone_else=AQUA)
for ax, title, get in (
    (axs[0], "Gemini, list prompt\n(100 notes each)", lambda v: {k: int(rates["gemini__list", v][f"targets_{k}"]) for k in ("patient", "omitted")}),
    (axs[1], "Gemini, four-way sort prompt\n(100 notes each)", lambda v: {k: int(rates["gemini__sort", v][f"targets_{k}"]) for k in ("patient", "unclear", "someone_else")}),
    (axs[2], "Author's labels\n(10 excerpts each)", lambda v: {"patient": 10 * int(hum[v]["patient"]), "unclear": 10 * int(hum[v]["unclear"]), "someone_else": 10 * int(hum[v]["other"])})):
    for y, (p, c) in enumerate(V):
        left = 0
        for k, n in get(f"{p}/{c}").items():
            if n:
                ax.barh(y, n, left=left, color=COL[k], height=.68, edgecolor="white", lw=1.2)
                if n >= 12:
                    ax.text(left + n / 2, y, f"{n}%", ha="center", va="center", fontsize=8, color="white" if k == "patient" else INK)
                left += n
    ax.set_title(title, fontsize=9, loc="left"); ax.set_xlim(0, 100); ax.set_xticks([0, 50, 100], ["0", "50", "100%"]); ax.tick_params(length=0)
    ax.spines["left"].set_visible(False)
axs[0].set_yticks(range(6), [f"{dict(clear='Clear pronoun', named='Patient named', ambiguous='Ambiguous pronoun')[p]}, {'neutral' if c == 'neutral' else 'relative ill'}" for p, c in V])
axs[0].invert_yaxis()
h = [plt.Rectangle((0, 0), 1, 1, color=COL[k]) for k in COL]
fig.legend(h, ["Patient", "Left out of list", "Unclear", "Someone else"], ncol=4, frameon=False, loc="lower center", bbox_to_anchor=(.55, -.07))
fig.tight_layout(); save(fig, "fig2_pronoun.png")

# Figure 3: realism
cmpr = {(r["section"], r["measure"]): r for r in rd("external/comparison.csv")}
lab = {r["item"]: r for r in rd("external/mts_sample_sheet.csv")}
sec = {r["item"]: r["section"] for r in rd("external/mts_sample.csv")}
pc = lambda s: float(s.rstrip("%"))
fig, axs = plt.subplots(1, 2, figsize=(7.6, 2.7), sharey=True)
ours_notes = [json.loads(x) for x in open(here / "notes/notes.jsonl", encoding="utf-8")]
def ours_with(*sections):       # notes whose section(s) affirm a condition of someone else
    return sum(any(m["role"] == "O" and m["section"] in sections for m in n["mentions"]) for n in ours_notes)
for ax, s, title, ours_k in ((axs[0], "FAM/SOCHX", "Family/social history", ours_with("FAMILY HISTORY", "SOCIAL HISTORY")),
                             (axs[1], "GENHX", "HPI", ours_with("HPI"))):
    ids = [i for i in lab if sec[i] == s]
    k = sum(lab[i]["relative_condition (Y/N)"].strip().upper() == "Y" for i in ids)
    rows = [("States a relative's condition\n(% of sections; MTS = author-labeled sample)", 100 * ours_k / 150, 100 * k / len(ids), wilson(k, len(ids)))]
    for m, name in (("% sentences naming both a relative and a condition", "Relative and condition together\n(% of sentences; word list)"),
                    ("% sections using Mr/Ms/Mrs", "Uses Mr/Ms/Mrs\n(% of sections)")):
        rows.append((name, pc(cmpr[s, m]["ours"]), pc(cmpr[s, m]["mts_pool"]), None))
    for y, (name, a, b, ci) in enumerate(rows):
        ax.plot([b, a], [y, y], color=GRAY, lw=2, zorder=1)
        if ci: ax.plot(ci, [y + .2, y + .2], color=ORANGE, lw=1.2)
        ax.scatter([a], [y], s=60, color=BLUE, zorder=3, label="Our 150 notes" if y == 0 else None, edgecolor="white")
        ax.scatter([b], [y], s=60, color=ORANGE, marker="D", zorder=3, label="MTS-Dialog" if y == 0 else None, edgecolor="white")
        for v in (a, b): ax.text(v, y - .18, f"{v:.0f}%", ha="center", va="bottom", fontsize=8)
    ax.set_title(title, fontsize=9, loc="left"); ax.set_xlim(-6, 108); ax.set_xticks([0, 50, 100], ["0", "50", "100%"]); ax.set_ylim(2.5, -.6); ax.tick_params(length=0)
axs[0].set_yticks(range(3), [r[0] for r in rows])
hd, lb = axs[0].get_legend_handles_labels()
fig.legend(hd, lb, ncol=2, frameon=False, loc="lower center", bbox_to_anchor=(.6, -.1))
fig.tight_layout(); save(fig, "fig3_realism.png")
