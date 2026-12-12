"""Publication figures Fig1-Fig5 (stage 14).

Run with the k14_exp venv:
  python make_figures.py [--v4]
Reads only result files (no hard-coded results except the Fig1 counts, which are read from
the RQ1 and RQ2 summary files as well). Writes figures/FigN.png (600 dpi) and FigN.pdf, and
figures/layout_check.json (text overlap / clipping check on the rendered figures).
"""
from __future__ import annotations

import csv
import json
import math
from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch, Rectangle  # noqa: E402
from matplotlib.text import Text  # noqa: E402

HERE = Path(__file__).resolve().parent
INJ = HERE / "data" / "rq2_rq3"
MINE = HERE / "data" / "rq1"
import sys  # noqa: E402

# --v2: manuscript citation order (review R1). Old name -> new name; output in figures_v2/.
V2 = "--v2" in sys.argv
# --v3: manuscript R2 (3 main-text figures + 2 Online Resource figures); output in figures_v3/.
V3 = "--v3" in sys.argv
# --v4: stage 14/17 quality pass of the three main figures (manuscript R3); implies the v3
# wording and file names; output in figures_v4/. Fig. S1/S2 are drawn by the v3 code.
V4 = "--v4" in sys.argv
V3 = V3 or V4
if V3:
    RENAME = {"Fig1": "Fig1", "Fig2": "Fig2", "Fig3": "Fig3", "Fig4": "FigS2", "Fig5": "FigS1"}
else:
    RENAME = ({"Fig1": "Fig1", "Fig5": "Fig2", "Fig2": "Fig3", "Fig3": "Fig4", "Fig4": "Fig5"}
              if V2 else {})
OUT = HERE / ("figures_v4" if V4 else "figures_v3" if V3 else "figures_v2" if V2 else "figures")
OUT.mkdir(exist_ok=True)

MM = 1 / 25.4
W_FULL = 174 * MM
FS = 8  # minimum font size inside figures
plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"],
    "font.size": FS, "axes.labelsize": FS, "xtick.labelsize": FS, "ytick.labelsize": FS,
    "legend.fontsize": FS, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
    "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
    "lines.linewidth": 1.2, "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.dpi": 600,
})
# Okabe-Ito colour-blind-safe palette
OI = {"blue": "#0072B2", "orange": "#E69F00", "green": "#009E73", "verm": "#D55E00",
      "sky": "#56B4E9", "purple": "#CC79A7", "yellow": "#F0E442", "grey": "#7F7F7F"}
CORP = {"20ng": ("20NG (English)", OI["blue"], "o"),
        "imdb": ("IMDB (English)", OI["green"], "^"),
        "nsmc": ("NSMC (Korean)", OI["verm"], "s")}
CORP_ORDER = ["20ng", "imdb", "nsmc"]
CHECK = {}


def load():
    s = json.loads((INJ / "summary.json").read_text(encoding="utf-8"))
    lint = json.loads((INJ / "lint.json").read_text(encoding="utf-8"))
    per = list(csv.DictReader(open(INJ / "per_run.csv", encoding="utf-8")))
    mine = json.loads((MINE / "summary.json").read_text(encoding="utf-8"))
    return s, lint, per, mine


def panel_label(ax, lab, x=-0.16, y=1.02):
    ax.text(x, y, lab, transform=ax.transAxes, fontsize=9, fontweight="bold",
            va="bottom", ha="left")


def save(fig, name):
    name = RENAME.get(name, name)
    fig.savefig(OUT / f"{name}.png", dpi=600)
    fig.savefig(OUT / f"{name}.pdf")
    CHECK[name] = layout_check(fig)
    plt.close(fig)


def layout_check(fig) -> dict:
    """Pairwise overlap of visible text and clipping against the figure edge (in pixels)."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    fb = fig.bbox
    texts = [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()
             and t.get_alpha() != 0]
    boxes = []
    for t in texts:
        try:
            boxes.append((t, t.get_window_extent(r)))
        except RuntimeError:
            continue
    clipped = [t.get_text()[:40] for t, b in boxes
               if b.x0 < fb.x0 - 0.5 or b.y0 < fb.y0 - 0.5 or b.x1 > fb.x1 + 0.5
               or b.y1 > fb.y1 + 0.5]
    overl = []
    for (t1, b1), (t2, b2) in combinations(boxes, 2):
        ix = min(b1.x1, b2.x1) - max(b1.x0, b2.x0)
        iy = min(b1.y1, b2.y1) - max(b1.y0, b2.y0)
        if ix > 1 and iy > 1:
            overl.append([t1.get_text()[:30], t2.get_text()[:30]])
    min_fs = min(t.get_fontsize() for t, _ in boxes)
    return {"n_text": len(boxes), "clipped": clipped, "overlaps": overl, "min_fontsize": min_fs}


# ------------------------------------------------------------------ Fig 1
def fig1(s, mine):
    H = 116
    fig = plt.figure(figsize=(W_FULL, H * MM))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 174)
    ax.set_ylim(0, H)
    ax.axis("off")
    inside = []
    LINE = "#444444"

    def box(x, y, w, h, text, fc="#FFFFFF", bold_first=False, ec="#555555", n_bold=1):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.6",
                           fc=fc, ec=ec, lw=0.7)
        ax.add_patch(p)
        if bold_first:
            parts = text.split("\n")
            first, rest = "\n".join(parts[:n_bold]), "\n".join(parts[n_bold:])
            n_lines = len(parts)
            top = y + h / 2 + n_lines * 3.6 / 2
            t1 = ax.text(x + w / 2, top, first, ha="center", va="top", fontweight="bold",
                         linespacing=1.25)
            inside.append((t1, p))
            if rest:
                t2 = ax.text(x + w / 2, top - 3.6 * n_bold, rest, ha="center", va="top",
                             linespacing=1.25)
                inside.append((t2, p))
        else:
            t = ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", linespacing=1.25)
            inside.append((t, p))
        return p

    def arrow(x0, y0, x1, y1):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=7,
                                     lw=0.8, color=LINE, shrinkA=0, shrinkB=0))

    def column(x, w, top, items, gap=3.0):
        """Vertical chain of boxes; items = (text, height, kwargs). Returns box extents."""
        ext, y = [], top
        for i, (t, h, kw) in enumerate(items):
            box(x, y - h, w, h, t, **kw)
            ext.append((y - h, y))
            if i < len(items) - 1:
                arrow(x + w / 2, y - h, x + w / 2, y - h - gap)
            y = y - h - gap
        return ext

    # top: audit -> error types
    box(52, 104, 70, 10, "Practitioner audit of a reused\ntext-mining notebook template",
        fc="#EDEDED")
    arrow(87, 104, 87, 99.5)
    p_err = FancyBboxPatch((2, 79), 170, 20.5, boxstyle="round,pad=0,rounding_size=1.6",
                           fc="#FFF3D6", ec="#555555", lw=0.7)
    ax.add_patch(p_err)
    t = ax.text(87, 97.6, "Nine silent error types (code runs without an error message)",
                ha="center", va="top", fontweight="bold")
    inside.append((t, p_err))
    errs = [["F1  topic-id shift in the topic table", "F2  truncated-vocabulary denominator",
             "F3  aggressive document-frequency filter"],
            ["F4  lexicon mismatch, unmatched = 0", "F5  substring instead of token matching",
             "F6  permutation p-value without +1"],
            ["F7  rounded topic weights from strings", "F8  show() before savefig()",
             "F9  English-only embedding on Korean text"]]
    for j, colx in enumerate((6, 61, 114)):
        for i in range(3):
            t = ax.text(colx, 91.2 - i * 4.3, errs[i][j], ha="left", va="top")
            inside.append((t, p_err))
    # strands
    cols = [(2, 55, "#DCEBF7", "RQ1  Prevalence in notebooks"),
            (60, 55, "#FBE3D6", "RQ2  Impact on reported results"),
            (118, 54, "#DFF2EA", "RQ3  Detection")]
    for x, w, fc, title in cols:
        ax.add_patch(FancyBboxPatch((x, 2), w, 72, boxstyle="round,pad=0,rounding_size=2",
                                    fc=fc, ec="none", alpha=0.6))
        ax.text(x + w / 2, 71.6, title, ha="center", va="top", fontsize=9, fontweight="bold")
        arrow(x + w / 2, 79, x + w / 2, 74.3)
    n = mine
    lab_n = sum(v["precision"]["n_labeled"] for v in n["per_detector"].values())
    column(7, 45, 66, [
        (f"{n['N_searched']:,} unique notebook files\nfound by GitHub code search", 10, {}),
        (f"{n['N_downloaded']:,} downloaded", 6.5, {}),
        (f"{n['N_included']:,} included", 6.5, {}),
        (f"{n['N_unique']:,} unique notebooks", 6.5, {}),
        (f"10 AST detectors (D1–D10):\nnotebook-level prevalence;\nlabeled sample n = {lab_n}\n"
         "(two LLM raters)", 16.5, {"fc": "#FFFFFF"}) if V3 else
        (f"10 AST detectors (D1–D10):\nnotebook-level prevalence;\nprecision sample n = {lab_n}",
         13, {"fc": "#FFFFFF"})])
    E = s["rq3"]["completion"]
    nref = s["rq3"]["false_alarm"]["all_reference_runs"]["n"]
    nmut = E["mutant_runs_completed"]
    ext2 = column(65, 44, 66, [
        ("3 public corpora: 20NG, IMDB,\nNSMC (Korean); n = 5,000 each", 10, {}),
        ("7 correct reference pipelines\n(topic models, term statistics,\n"
         "lexicon sentiment, test, plot)", 13, {}),
        ("14 mutants: one minimal code\nedit per injected error", 10, {}),
        (f"{E['runs_with_output']} runs ({nref} reference,\n{nmut} mutant)", 9, {}),
        ("Change in reported results\n(bootstrap 95% CIs, seed IQR)", 9.5, {})])
    # RQ3
    box(121, 55, 48, 11, "Inputs from RQ2: 7 reference +\n14 mutant scripts; 306 runs")
    box(121, 23, 23, 26, "Linters\npylint,\nruff default,\nruff ALL", bold_first=True)
    box(146, 23, 23, 26, ("Contract\nchecks\nI1–I9 with\npre-specified\nthresholds" if V3 else
                          "Checks\ninvariants\nI1–I9 with\npre-specified\nthresholds"),
        bold_first=True, n_bold=2 if V3 else 1)
    box(121, 4, 48, 13, "Detection rate on mutants;\nfalse alarms on correct\nruns (Wilson 95% CIs)")
    arrow(132.5, 55, 132.5, 49)
    arrow(157.5, 55, 157.5, 49)
    arrow(132.5, 23, 132.5, 17)
    arrow(157.5, 23, 157.5, 17)
    # RQ2 -> RQ3 connector in the gutter (scripts from the mutant box, runs from the run box)
    gx = 116.5
    y_mut = sum(ext2[2]) / 2
    y_runs = sum(ext2[3]) / 2
    ax.plot([109, gx], [y_mut, y_mut], color=LINE, lw=0.8)
    ax.plot([109, gx], [y_runs, y_runs], color=LINE, lw=0.8)
    ax.plot([gx, gx], [y_runs, 60.5], color=LINE, lw=0.8)
    arrow(gx, 60.5, 121, 60.5)
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    bad = []
    for t, p in inside:
        tb, pb = t.get_window_extent(r), p.get_window_extent(r)
        if tb.x0 < pb.x0 + 1 or tb.x1 > pb.x1 - 1 or tb.y0 < pb.y0 + 1 or tb.y1 > pb.y1 - 1:
            bad.append(t.get_text()[:40])
    save(fig, "Fig1")
    return {"n_box_texts": len(inside), "texts_outside_their_box": bad}


# ------------------------------------------------------------------ Fig 2
def fig2():
    rows = list(csv.DictReader(open(INJ / "figdata" / "fig_f2_inflation_vs_m.csv",
                                    encoding="utf-8")))
    fig, axs = plt.subplots(1, 2, figsize=(W_FULL, 62 * MM))
    off = {"20ng": 0.94, "imdb": 1.0, "nsmc": 1.06}
    for c in CORP_ORDER:
        lab, col, mk = CORP[c]
        rr = [r for r in rows if r["corpus"] == c]
        m = [int(r["m"]) * off[c] for r in rr]
        y = [float(r["inflation_ratio"]) for r in rr]
        lo = [y_ - float(r["ci_low"]) for y_, r in zip(y, rr)]
        hi = [float(r["ci_high"]) - y_ for y_, r in zip(y, rr)]
        axs[0].errorbar(m, y, yerr=[lo, hi], color=col, marker=mk, ms=4, capsize=2,
                        elinewidth=0.8, label=lab)
        axs[1].plot([int(r["m"]) * off[c] for r in rr],
                    [float(r["in_vocab_token_share"]) for r in rr], color=col, marker=mk,
                    ms=4, label=lab)
    for ax in axs:
        ax.set_xscale("log")
        ax.set_xticks([100, 300, 1000, 5000])
        ax.set_xticklabels(["100", "300", "1,000", "5,000"])
        ax.minorticks_off()
        ax.set_xlabel("Display vocabulary size m (max_features)")
    axs[0].axhline(1, color="#888888", lw=0.7, ls=":")
    axs[0].set_ylabel("Inflation of top-20 term shares\n(faulty / correct)")
    axs[0].set_ylim(0, 8)
    axs[1].set_ylabel("In-vocabulary share of all tokens")
    axs[1].set_ylim(0, 1.05)
    axs[0].legend(loc="upper right", frameon=False)
    panel_label(axs[0], "(a)", x=-0.2)
    panel_label(axs[1], "(b)", x=-0.2)
    fig.tight_layout(w_pad=2.5)
    save(fig, "Fig2")


# ------------------------------------------------------------------ Fig 3
def fig3(s):
    E = s["rq2_effects"]
    na_of = {"F3_005": 0.05, "F3_010": 0.1, "F3_020": 0.2}
    floor = {(e["cfg"]["corpus"], e["cfg"]["k"]): e["jaccard_ref_vs_ref_other_seed"]
             for e in E["F3_seed_baseline"]}
    fig, axs = plt.subplots(1, 3, figsize=(W_FULL, 66 * MM))
    xs_pos = {0.05: 0, 0.1: 1, 0.2: 2}
    off = {"20ng": -0.12, "imdb": 0.0, "nsmc": 0.12}
    koff = {10: -0.03, 20: 0.03}
    for c in CORP_ORDER:
        lab, col, mk = CORP[c]
        for k, ls in ((10, "-"), (20, "--")):
            pts = sorted(((na_of[v], e) for v in na_of for e in E[v]
                          if e["cfg"]["corpus"] == c and e["cfg"]["k"] == k),
                         key=lambda t: t[0])
            x = [xs_pos[na] + off[c] + koff[k] for na, _ in pts]
            for ax, key in ((axs[0], "ref_top10_removed"),
                            (axs[1 if k == 10 else 2], "jaccard_matched")):
                med = [e[key]["median"] for _, e in pts]
                lo = [m - e[key]["q1"] for m, (_, e) in zip(med, pts)]
                hi = [e[key]["q3"] - m for m, (_, e) in zip(med, pts)]
                xx = x if ax is axs[0] else [xs_pos[na] + off[c] for na, _ in pts]
                ax.errorbar(xx, med, yerr=[lo, hi], color=col, marker=mk, ms=3.5,
                            ls=ls if ax is axs[0] else "-", capsize=1.5, elinewidth=0.8,
                            mfc=col if k == 10 or ax is not axs[0] else "white")
    for ax, k in ((axs[1], 10), (axs[2], 20)):
        for c in CORP_ORDER:
            fl = floor[(c, k)]
            ax.axhspan(fl["q1"], fl["q3"], color=CORP[c][1], alpha=0.18, lw=0)
            ax.axhline(fl["median"], color=CORP[c][1], lw=0.6, ls=":")
        ax.set_ylim(0, 0.4)
        ax.set_ylabel("Matched Jaccard\nwith reference topics")
        ax.text(0.03, 0.97, f"k = {k}", transform=ax.transAxes, ha="left", va="top")
    axs[0].set_ylim(-0.02, 0.7)
    axs[0].set_ylabel("Share of reference top-10\nwords removed")
    for ax in axs:
        ax.set_xticks([0, 1, 2])
        ax.set_xticklabels(["0.05", "0.1", "0.2"])
        ax.set_xlim(-0.45, 2.45)
        ax.set_xlabel("no_above (reference 0.5)")
    for ax, lab in zip(axs, "abc"):
        panel_label(ax, f"({lab})", x=-0.30, y=1.03)
    handles = [Line2D([], [], color=CORP[c][1], marker=CORP[c][2], ms=4, label=CORP[c][0])
               for c in CORP_ORDER]
    handles += [Line2D([], [], color="#444444", ls="-", marker="o", ms=3.5, label="k = 10"),
                Line2D([], [], color="#444444", ls="--", marker="o", ms=3.5, mfc="white",
                       label="k = 20 (panel a)"),
                Patch(fc="#999999", alpha=0.35, label="Seed-to-seed noise floor (IQR)")]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 0.0), columnspacing=1.5, handlelength=2.2)
    fig.tight_layout(rect=(0, 0.16, 1, 1), w_pad=1.6)
    save(fig, "Fig3")


# ------------------------------------------------------------------ Fig 4
def fig4(s, lint, per):
    order = ["F1g", "F1b", "F2", "F3_005", "F3_010", "F3_020", "F4a", "F4b", "F4ab", "F5",
             "F6", "F7", "F8", "F9"]
    desc = {"F1g": "F1 topic-id shift (LDA)", "F1b": "F1 topic-id shift (BERTopic)",
            "F2": "F2 truncated denominator", "F3_005": "F3 df filter, no_above 0.05",
            "F3_010": "F3 df filter, no_above 0.1", "F3_020": "F3 df filter, no_above 0.2",
            "F4a": "F4a nouns-only lexicon lookup", "F4b": "F4b unmatched scored 0",
            "F4ab": "F4ab both", "F5": "F5 substring matching", "F6": "F6 p without +1",
            "F7": "F7 rounded topic weights", "F8": "F8 show() before savefig()",
            "F9": "F9 English-only embedding"}
    ck = "Contract" if V3 else "Invariant"  # manuscript R3 term (v3 only)
    cols = ["pylint", "ruff\ndefault", "ruff\nALL", f"{ck}\nchecks\n(primary)",
            f"{ck}\nchecks\n(sensitive)", f"{ck}\nchecks (output\nchanged)"]

    def sens_flag(r):
        flags = []
        for i in range(1, 10):
            c = f"I{i}"
            if c == "I3" and r.get("I3_flag_lo") in ("True", "False"):
                flags.append(r["I3_flag_lo"] == "True")
            elif c == "I4" and r.get("I4_flag_hi") in ("True", "False"):
                flags.append(r["I4_flag_hi"] == "True")
            elif r.get(f"{c}_flag") in ("True", "False"):
                flags.append(r[f"{c}_flag"] == "True")
        return any(flags)

    cells, notes = [], {}
    for v in order:
        row = []
        for tool in ("pylint", "ruff_default", "ruff_all"):
            x = lint["mutants"][v]["tools"][tool]
            k = int(x["hit"])
            row.append((k, 1, "†" if (x["hit"] and not x["semantic_new_hit"]) else ""))
        d = s["rq3"]["detection"][v]
        row.append((d["any"]["k"], d["any"]["n"], ""))
        rr = [r for r in per if r["variant"] == v]
        row.append((sum(sens_flag(r) for r in rr), len(rr), ""))
        ch = d.get("any_changed_only", {"k": 0, "n": 0})
        row.append((ch["k"], ch["n"], ""))
        cells.append(row)
    refr = [r for r in per if r["variant"] == "REF"]
    fa = s["rq3"]["false_alarm"]["all_reference_runs"]
    cells.append([None, None, None, (fa["k"], fa["n"], ""),
                  (sum(sens_flag(r) for r in refr), len(refr), ""), None])
    labels = [f"{desc[v]}" for v in order] + ["False alarms on correct runs"]

    fig = plt.figure(figsize=(W_FULL, 118 * MM))
    ax = fig.add_axes([0.30, 0.135, 0.59, 0.745])
    cmap = plt.get_cmap("Blues")
    nr, nc = len(cells), len(cols)
    for i, row in enumerate(cells):
        for j, cell in enumerate(row):
            y = nr - 1 - i
            if cell is None or cell[1] == 0:
                ax.add_patch(Rectangle((j, y), 1, 1, fc="#F2F2F2", ec="white", lw=1.5))
                ax.text(j + 0.5, y + 0.5, "–", ha="center", va="center", color="#777777")
                continue
            k, n, mark = cell
            rate = k / n
            fa_row = i == nr - 1
            fc = "#FBE3D6" if fa_row else ("#C8C8C8" if mark else cmap(0.08 + 0.8 * rate))
            ax.add_patch(Rectangle((j, y), 1, 1, fc=fc, ec="white", lw=1.5))
            txt = f"{k}/{n}{mark}"
            ax.text(j + 0.5, y + 0.5, txt, ha="center", va="center",
                    color="white" if (rate > 0.55 and not fa_row and not mark) else "#1A1A1A")
    ax.set_xlim(0, nc)
    ax.set_ylim(0, nr)
    ax.axhline(1, color="#333333", lw=0.9)
    ax.axvline(3, color="#333333", lw=0.9)
    ax.set_xticks([j + 0.5 for j in range(nc)])
    ax.set_xticklabels(cols)
    ax.xaxis.tick_top()
    ax.set_yticks([nr - 1 - i + 0.5 for i in range(nr)])
    ax.set_yticklabels(labels)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.text(1.5, -0.35, "line-level hit on the mutated line\n(per mutant script, n = 1)",
            ha="center", va="top", fontsize=FS, color="#333333")
    ax.text(4.5, -0.35, "any check flags\n(runs of the mutant)",
            ha="center", va="top", fontsize=FS, color="#333333")
    cax = fig.add_axes([0.925, 0.35, 0.018, 0.40])
    sm = plt.cm.ScalarMappable(cmap=matplotlib.colors.LinearSegmentedColormap.from_list(
        "b", [cmap(0.08), cmap(0.88)]), norm=plt.Normalize(0, 1))
    cb = fig.colorbar(sm, cax=cax)
    cb.set_label("Detection rate")
    cb.outline.set_linewidth(0.5)
    fig.text(0.02, 0.008, "† grey: the only message on the mutated line is a layout "
             "message (line too long), not a finding about the error.  – not applicable.",
             fontsize=FS, ha="left", va="bottom")
    save(fig, "Fig4")
    return cells


# ------------------------------------------------------------------ Fig 5
def fig5(mine):
    names = {"D1": "D1 topic-id shift", "D2": "D2 truncated denominator",
             "D3": "D3 aggressive df filter", "D4": "D4 lexicon unmatched as 0",
             "D5": "D5 substring matching", "D6": "D6 p without +1",
             "D7": "D7 parsing topic strings", "D8": "D8 show() before savefig()",
             "D9": "D9 English-only embedding", "D10": "D10 swallowed exception"}
    det = mine["per_detector"]
    keys = [f"D{i}" for i in range(1, 11)]
    N = mine["N_unique"]
    fig, ax = plt.subplots(figsize=(W_FULL, 80 * MM))
    y = list(range(len(keys)))[::-1]
    h = 0.36
    for yy, k in zip(y, keys):
        d = det[k]
        sh, (lo, hi) = d["share"] * 100, [v * 100 for v in d["ci95"]]
        failed = k == "D2"
        ax.barh(yy + h / 2, sh, height=h, color=OI["sky"], ec="#333333" if failed else "none",
                lw=0.5, hatch="////" if failed else None, alpha=1)
        ax.errorbar(sh, yy + h / 2, xerr=[[max(sh - lo, 0.0)], [max(hi - sh, 0.0)]], color="#222222", lw=0.7,
                    capsize=1.5)
        adj = d["precision_adjusted_share"]
        if adj is not None:
            a = adj * 100
            alo, ahi = [v * 100 for v in d["precision_adjusted_ci95_mc"]]
            ax.barh(yy - h / 2, a, height=h, color=OI["blue"],
                    ec="#333333" if failed else "none", lw=0.5,
                    hatch="////" if failed else None)
            ax.errorbar(a, yy - h / 2, xerr=[[max(a - alo, 0.0)], [max(ahi - a, 0.0)]], color="#222222", lw=0.7,
                        capsize=1.5)
        p = d["precision"]
        right = max(hi, (d["precision_adjusted_ci95_mc"] or [0, 0])[1] * 100)
        nl = p.get("notebook_level", {})
        if nl.get("n_notebooks_labelled"):
            lab = (f"{d['notebooks_flagged']}/{N:,}; precision {nl['n_notebooks_tp']}/"
                   f"{nl['n_notebooks_labelled']} notebooks")
        else:
            lab = f"{d['notebooks_flagged']}/{N:,}; not labelled"
        if failed:
            lab += " (failed detector)"
        ax.text(right + 0.15, yy, lab, va="center", fontsize=FS, color="#333333")
    ax.set_yticks(y)
    ax.set_yticklabels([names[k] for k in keys])
    ax.set_xlabel(f"Share of {N:,} unique notebooks flagged (%)")
    ax.set_xlim(0, 10.5)
    ax.set_xticks([0, 2, 4, 6, 8, 10])
    ax.set_ylim(-0.7, len(keys) - 0.3)
    ax.legend(handles=[Patch(fc=OI["sky"], label="Flagged share (Wilson 95% CI)"),
                       Patch(fc=OI["blue"], label="Precision-adjusted share (MC 95% CI)"),
                       Patch(fc="white", ec="#333333", hatch="////", lw=0.5,
                             label=("Failed detector (no true positives in labeled sample)" if V3
                            else "Failed detector (precision 0)"))],
              loc="lower center", bbox_to_anchor=(0.5, 0.0), ncol=3, frameon=False,
              bbox_transform=fig.transFigure, columnspacing=1.2, handlelength=1.6)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    save(fig, "Fig5")


def fig_rq1_raters(mine, rr):
    """v2 Fig. 2: flagged share + two-rater range of the notebook-level precision-adjusted
    share (lower = TP by both raters, upper = TP by either; post-hoc review R1)."""
    names = {"D1": "D1 topic-id shift", "D2": "D2 truncated denominator",
             "D3": "D3 aggressive df filter", "D4": "D4 lexicon unmatched as 0",
             "D5": "D5 substring matching", "D6": "D6 p without +1",
             "D7": "D7 parsing topic strings", "D8": "D8 show() before savefig()",
             "D9": "D9 English-only embedding", "D10": "D10 swallowed exception"}
    det, R = mine["per_detector"], rr["per_detector"]
    keys = [f"D{i}" for i in range(1, 11)]
    N = mine["N_unique"]
    assert rr["N_unique"] == N
    fig, ax = plt.subplots(figsize=(W_FULL, 96 * MM))
    y = [3.0 * i for i in range(len(keys))][::-1]
    h = 0.78
    series = [("flag", OI["sky"], +h), ("both_lower", OI["blue"], 0.0),
              ("either_upper", OI["orange"], -h)]

    def bar(yy, val, lo, hi, col, failed):
        ax.barh(yy, val, height=h, color=col, ec="#333333" if failed else "none", lw=0.5,
                hatch="////" if failed else None)
        ax.errorbar(val, yy, xerr=[[max(val - lo, 0.0)], [max(hi - val, 0.0)]],
                    color="#222222", lw=0.7, capsize=1.5)

    for yy, k in zip(y, keys):
        d, r = det[k], R[k]
        assert r["flagged_notebooks"] == d["notebooks_flagged"]
        failed = k == "D2"
        right = 0.0
        for s, col, off in series:
            if s == "flag":
                val, (lo, hi) = d["share"] * 100, [v * 100 for v in d["ci95"]]
            elif r[s] is not None:
                val = r[s]["adjusted_share"] * 100
                lo, hi = [v * 100 for v in r[s]["ci95_mc"]]
            else:
                continue
            bar(yy + off, val, lo, hi, col, failed)
            right = max(right, hi)
        if d["notebooks_flagged"] == 0:
            lab = f"0/{N:,}; no flags"
        else:
            lo_, up_ = r["both_lower"], r["either_upper"]
            tp = (f"{lo_['nb_tp']}" if lo_["nb_tp"] == up_["nb_tp"]
                  else f"{lo_['nb_tp']}–{up_['nb_tp']}")
            lab = f"{d['notebooks_flagged']}/{N:,}; TP notebooks {tp} of {lo_['nb_labelled']}"
            if failed:
                lab += " (failed detector)"
        ax.text(right + 0.15, yy, lab, va="center", fontsize=FS, color="#333333")
    ax.set_yticks(y)
    ax.set_yticklabels([names[k] for k in keys])
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel(f"Share of {N:,} unique notebooks (%)")
    ax.set_xlim(0, 10.5)
    ax.set_xticks([0, 2, 4, 6, 8, 10])
    ax.set_ylim(min(y) - 1.6, max(y) + 1.6)
    if V3:  # agreement-based labeling range, not statistical bounds (review R2)
        lab_lo = ("Adjusted share, labeling range, lower end (TP by both raters; "
                  "MC 95% CI)")
        lab_up = ("Adjusted share, labeling range, upper end (TP by either rater; "
                  "MC 95% CI)")
    else:
        lab_lo = "Adjusted share, TP by both raters (lower; MC 95% CI)"
        lab_up = "Adjusted share, TP by either rater (upper; MC 95% CI)"
    handles = [Patch(fc=OI["sky"], label="Flagged share (Wilson 95% CI)"),
               Patch(fc=OI["blue"], label=lab_lo), Patch(fc=OI["orange"], label=lab_up),
               Patch(fc="white", ec="#333333", hatch="////", lw=0.5,
                     label=("Failed detector (no true positives in labeled sample)" if V3
                            else "Failed detector (precision 0)"))]
    if V3:
        fig.set_size_inches(W_FULL, 112 * MM)
        ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.02, 0.0), ncol=1,
                  frameon=False, bbox_transform=fig.transFigure, handlelength=1.6)
        fig.tight_layout(rect=(0, 0.19, 1, 1))
    else:
        ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.0), ncol=2,
                  frameon=False, bbox_transform=fig.transFigure, columnspacing=1.5,
                  handlelength=1.6)
        fig.tight_layout(rect=(0, 0.11, 1, 1))
    save(fig, "Fig5")


# ================================================================== v4 (stage 14/17 pass)
# Same data sources and values as v3; only the drawing changes (see figure_benchmark_v4.md).
GRID = "#E3E3E3"
STRAND = {  # header tint, border, outcome-box tint (Okabe-Ito hues, desaturated tints)
    "RQ1": ("#D6E8F5", OI["blue"], "#EAF3FA"),
    "RQ2": ("#F8DCCB", OI["verm"], "#FCEEE6"),
    "RQ3": ("#D3EEE3", OI["green"], "#E9F6F1"),
}


def ptitle(ax, lab, title, x=-0.16):
    """Bold panel letter + plain panel title above the axes (left-aligned)."""
    t1 = ax.text(x, 1.045, lab, transform=ax.transAxes, fontsize=9, fontweight="bold",
                 va="bottom", ha="left")
    ax.annotate(title, xy=(1, 0), xycoords=t1, xytext=(4, 0), textcoords="offset points",
                va="bottom", ha="left", fontsize=9)


def light_grid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, lw=0.5, zorder=0)
    ax.set_axisbelow(True)


def fig1_v4(s, mine):
    H = 116
    fig = plt.figure(figsize=(W_FULL, H * MM))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 174)
    ax.set_ylim(0, H)
    ax.axis("off")
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    inside = []
    LINE = "#4D4D4D"
    LS = 3.55  # line pitch in mm (8 pt x 1.25)

    def width_mm(txt, bold):
        t = ax.text(0, 0, txt, fontweight="bold" if bold else "normal")
        w = t.get_window_extent(rend).width / fig.dpi * 25.4
        t.remove()
        return w

    def rich_line(xc, yc, parts, patch):
        """One centred line made of (text, bold) parts."""
        ws = [width_mm(t, b) for t, b in parts]
        x = xc - sum(ws) / 2
        for (t, b), w in zip(parts, ws):
            tt = ax.text(x, yc, t, ha="left", va="center_baseline",
                         fontweight="bold" if b else "normal")
            inside.append((tt, patch))
            x += w

    def box(x, y, w, h, lines, fc="#FFFFFF", ec="#6E6E6E", lw=0.6, head=None):
        """lines: list of str or list of (text, bold) parts; head = bold title lines."""
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2",
                           fc=fc, ec=ec, lw=lw, zorder=2)
        ax.add_patch(p)
        allines = [[(hl, True)] for hl in (head or [])] + [
            [(ln, False)] if isinstance(ln, str) else ln for ln in lines]
        n = len(allines)
        y0 = y + h / 2 + (n - 1) * LS / 2
        for i, parts in enumerate(allines):
            rich_line(x + w / 2, y0 - i * LS - 0.35, parts, p)
        return p

    def arrow(x0, y0, x1, y1):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=7,
                                     lw=0.7, color=LINE, shrinkA=0, shrinkB=0, zorder=3))

    def column(x, w, top, items, gap=3.0):
        ext, y = [], top
        for i, (lines, h, kw) in enumerate(items):
            box(x, y - h, w, h, lines, **kw)
            ext.append((y - h, y))
            if i < len(items) - 1:
                arrow(x + w / 2, y - h, x + w / 2, y - h - gap)
            y = y - h - gap
        return ext

    # top: audit -> nine error types
    box(52, 104.5, 70, 9.5, ["Practitioner audit of a reused", "text-mining notebook template"],
        fc="#F2F2F2")
    arrow(87, 104.5, 87, 100)
    p_err = FancyBboxPatch((2, 79.5), 170, 20.5, boxstyle="round,pad=0,rounding_size=1.2",
                           fc="#FFF5DC", ec="#B08A2E", lw=0.6)
    ax.add_patch(p_err)
    t = ax.text(87, 97.9, "Nine silent error types (code runs without an error message)",
                ha="center", va="top", fontweight="bold")
    inside.append((t, p_err))
    errs = [[("F1", "topic-id shift in the topic table"), ("F2", "truncated-vocabulary denominator"),
             ("F3", "aggressive document-frequency filter")],
            [("F4", "lexicon mismatch, unmatched = 0"), ("F5", "substring instead of token matching"),
             ("F6", "permutation p-value without +1")],
            [("F7", "rounded topic weights from strings"), ("F8", "show() before savefig()"),
             ("F9", "English-only embedding on Korean text")]]
    for j, colx in enumerate((6, 61, 114)):
        for i in range(3):
            code, desc = errs[i][j]
            y = 91.4 - i * 4.3
            t1 = ax.text(colx, y, code, ha="left", va="top", fontweight="bold")
            t2 = ax.text(colx + 5.6, y, desc, ha="left", va="top")
            inside += [(t1, p_err), (t2, p_err)]
    # three strands: white body, tinted header strip, coloured hairline border
    cols = [(2, 55, "RQ1", "RQ1  Prevalence in notebooks"),
            (60, 55, "RQ2", "RQ2  Impact on reported results"),
            (118, 54, "RQ3", "RQ3  Detection")]
    for x, w, key, title in cols:
        head, edge, _ = STRAND[key]
        ax.add_patch(FancyBboxPatch((x, 2), w, 72, boxstyle="round,pad=0,rounding_size=1.6",
                                    fc="#FFFFFF", ec=edge, lw=0.8, zorder=1))
        ax.add_patch(FancyBboxPatch((x + 0.4, 67.6), w - 0.8, 6.0,
                                    boxstyle="round,pad=0,rounding_size=1.2",
                                    fc=head, ec="none", zorder=1))
        pt = Rectangle((x, 67.2), w, 7.2, fc="none", ec="none")
        ax.add_patch(pt)
        t = ax.text(x + w / 2, 70.6, title, ha="center", va="center", fontsize=9,
                    fontweight="bold", zorder=4)
        inside.append((t, pt))
        arrow(x + w / 2, 79.5, x + w / 2, 74.3)
    n = mine
    lab_n = sum(v["precision"]["n_labeled"] for v in n["per_detector"].values())
    t1 = STRAND["RQ1"][2]
    column(7, 45, 65.5, [
        ([[(f"{n['N_searched']:,}", True), (" unique notebook files", False)],
          "found by GitHub code search"], 10, {}),
        ([[(f"{n['N_downloaded']:,}", True), (" downloaded", False)]], 6.5, {}),
        ([[(f"{n['N_included']:,}", True), (" included", False)]], 6.5, {}),
        ([[(f"{n['N_unique']:,}", True), (" unique notebooks", False)]], 6.5, {}),
        (["notebook-level prevalence;", f"labeled sample n = {lab_n}", "(two LLM raters)"], 18,
         {"fc": t1, "head": ["10 AST detectors (D1–D10):"]})], gap=3.5)
    E = s["rq3"]["completion"]
    nref = s["rq3"]["false_alarm"]["all_reference_runs"]["n"]
    nmut = E["mutant_runs_completed"]
    t2 = STRAND["RQ2"][2]
    ext2 = column(65, 44, 65.5, [
        (["3 public corpora: 20NG, IMDB,", "NSMC (Korean); n = 5,000 each"], 10, {}),
        (["7 correct reference pipelines", "(topic models, term statistics,",
          "lexicon sentiment, test, plot)"], 13, {}),
        ([[("14", True), (" mutants: one minimal code", False)], "edit per injected error"], 10,
         {}),
        ([[(f"{E['runs_with_output']}", True), (f" runs ({nref} reference,", False)],
          f"{nmut} mutant)"], 9, {}),
        (["(bootstrap 95% CIs, seed IQR)"], 9.5, {"fc": t2,
                                                   "head": ["Change in reported results"]})],
        gap=2.6)
    # RQ3
    t3 = STRAND["RQ3"][2]
    box(121, 54.5, 48, 11, ["Inputs from RQ2: 7 reference +", "14 mutant scripts; 306 runs"])
    box(121, 22, 23, 25, ["pylint,", "ruff default,", "ruff ALL"], head=["Linters"])
    box(146, 22, 23, 25, ["I1–I9 with", "pre-specified", "thresholds"],
        head=["Contract", "checks"])
    box(121, 4, 48, 13, ["Detection rate on mutants;", "false alarms on correct",
                         "runs (Wilson 95% CIs)"], fc=t3)
    arrow(132.5, 54.5, 132.5, 47)
    arrow(157.5, 54.5, 157.5, 47)
    arrow(132.5, 22, 132.5, 17)
    arrow(157.5, 22, 157.5, 17)
    # RQ2 -> RQ3 connector in the gutter
    gx = 116.5
    y_mut = sum(ext2[2]) / 2
    y_runs = sum(ext2[3]) / 2
    for yy in (y_mut, y_runs):
        ax.plot([109, gx], [yy, yy], color=LINE, lw=0.7, zorder=3)
    ax.plot([gx, gx], [y_runs, 60], color=LINE, lw=0.7, zorder=3)
    arrow(gx, 60, 121, 60)
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    bad = []
    for t, p in inside:
        tb, pb = t.get_window_extent(r), p.get_window_extent(r)
        if tb.x0 < pb.x0 + 1 or tb.x1 > pb.x1 - 1 or tb.y0 < pb.y0 + 1 or tb.y1 > pb.y1 - 1:
            bad.append(t.get_text()[:40])
    save(fig, "Fig1")
    return {"n_box_texts": len(inside), "texts_outside_their_box": bad}


def fig2_v4():
    rows = list(csv.DictReader(open(INJ / "figdata" / "fig_f2_inflation_vs_m.csv",
                                    encoding="utf-8")))
    fig, axs = plt.subplots(1, 2, figsize=(W_FULL, 62 * MM))
    off = {"20ng": 0.94, "imdb": 1.0, "nsmc": 1.06}
    for c in CORP_ORDER:
        lab, col, mk = CORP[c]
        rr = [r for r in rows if r["corpus"] == c]
        m = [int(r["m"]) * off[c] for r in rr]
        y = [float(r["inflation_ratio"]) for r in rr]
        lo = [y_ - float(r["ci_low"]) for y_, r in zip(y, rr)]
        hi = [float(r["ci_high"]) - y_ for y_, r in zip(y, rr)]
        axs[0].errorbar(m, y, yerr=[lo, hi], color=col, marker=mk, ms=4.2, capsize=1.8,
                        elinewidth=0.8, mec="white", mew=0.5, label=lab, zorder=3)
        axs[1].plot(m, [float(r["in_vocab_token_share"]) for r in rr], color=col, marker=mk,
                    ms=4.2, mec="white", mew=0.5, label=lab, zorder=3)
    for ax in axs:
        ax.set_xscale("log")
        ax.set_xticks([100, 300, 1000, 5000])
        ax.set_xticklabels(["100", "300", "1,000", "5,000"])
        ax.minorticks_off()
        ax.set_xlim(78, 6400)
        ax.set_xlabel("Display vocabulary size m (max_features)")
        light_grid(ax)
    axs[0].axhline(1, color="#555555", lw=0.7, ls=(0, (3, 2)), zorder=2)
    axs[0].text(84, 1.18, "1 = no inflation", ha="left", va="bottom", color="#444444")
    axs[0].set_ylabel("Share ratio (faulty / correct)")
    axs[0].set_ylim(0, 8)
    axs[0].set_yticks([0, 2, 4, 6, 8])
    axs[1].set_ylabel("Share of all tokens")
    axs[1].set_ylim(0, 1.05)
    axs[1].set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    axs[1].set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"])
    axs[0].legend(handles=[Line2D([], [], color=CORP[c][1], marker=CORP[c][2], ms=4.2,
                                  mec="white", mew=0.5, label=CORP[c][0]) for c in CORP_ORDER],
                  loc="upper right", frameon=False, handlelength=1.8, borderaxespad=0.2)
    ptitle(axs[0], "(a)", "Inflation of top-20 term shares", x=-0.15)
    ptitle(axs[1], "(b)", "In-vocabulary share of all tokens", x=-0.15)
    fig.tight_layout(w_pad=3.0)
    save(fig, "Fig2")


def fig3_v4(s):
    E = s["rq2_effects"]
    na_of = {"F3_005": 0.05, "F3_010": 0.1, "F3_020": 0.2}
    floor = {(e["cfg"]["corpus"], e["cfg"]["k"]): e["jaccard_ref_vs_ref_other_seed"]
             for e in E["F3_seed_baseline"]}
    fig = plt.figure(figsize=(W_FULL, 66 * MM))
    # (b) and (c) share the y axis, so they sit closer together than (a) and (b)
    gs = fig.add_gridspec(1, 5, width_ratios=[1, 0.36, 1, 0.07, 1], left=0.085, right=0.99,
                          top=0.86, bottom=0.345, wspace=0)
    a0 = fig.add_subplot(gs[0])
    a1 = fig.add_subplot(gs[2])
    a2 = fig.add_subplot(gs[4], sharey=a1)
    axs = [a0, a1, a2]
    xs_pos = {0.05: 0, 0.1: 1, 0.2: 2}
    off = {"20ng": -0.12, "imdb": 0.0, "nsmc": 0.12}
    koff = {10: -0.03, 20: 0.03}
    for c in CORP_ORDER:
        lab, col, mk = CORP[c]
        for k, ls in ((10, "-"), (20, (0, (3.5, 1.8)))):
            pts = sorted(((na_of[v], e) for v in na_of for e in E[v]
                          if e["cfg"]["corpus"] == c and e["cfg"]["k"] == k),
                         key=lambda t: t[0])
            x = [xs_pos[na] + off[c] + koff[k] for na, _ in pts]
            for ax, key in ((a0, "ref_top10_removed"),
                            (a1 if k == 10 else a2, "jaccard_matched")):
                med = [e[key]["median"] for _, e in pts]
                lo = [m - e[key]["q1"] for m, (_, e) in zip(med, pts)]
                hi = [e[key]["q3"] - m for m, (_, e) in zip(med, pts)]
                xx = x if ax is a0 else [xs_pos[na] + off[c] for na, _ in pts]
                open_ = ax is a0 and k == 20
                ax.errorbar(xx, med, yerr=[lo, hi], color=col, marker=mk, ms=3.8,
                            ls=ls if ax is a0 else "-", capsize=1.5, elinewidth=0.8,
                            mfc="white" if open_ else col, mec=col if open_ else "white",
                            mew=0.8 if open_ else 0.5, zorder=3)
    for ax, k in ((a1, 10), (a2, 20)):
        for c in CORP_ORDER:
            fl = floor[(c, k)]
            ax.axhspan(fl["q1"], fl["q3"], color=CORP[c][1], alpha=0.16, lw=0, zorder=1)
            ax.axhline(fl["median"], color=CORP[c][1], lw=0.6, ls=":", zorder=2)
        ax.set_ylim(0, 0.4)
        ax.set_yticks([0, 0.1, 0.2, 0.3, 0.4])
    a1.set_ylabel("Matched Jaccard")
    plt.setp(a2.get_yticklabels(), visible=False)
    a0.set_ylim(-0.02, 0.7)
    a0.set_yticks([0, 0.2, 0.4, 0.6])
    a0.set_ylabel("Share removed")
    for ax in axs:
        ax.set_xticks([0, 1, 2])
        ax.set_xticklabels(["0.05", "0.1", "0.2"])
        ax.set_xlim(-0.45, 2.45)
        light_grid(ax)
    a1.set_xlabel("no_above (reference 0.5)")
    a0.set_xlabel("no_above (reference 0.5)")
    a2.set_xlabel("no_above (reference 0.5)")
    titles = ("Reference top-10 words removed", "Topic overlap, k = 10",
              "Topic overlap, k = 20")
    for ax, lab, title, x in zip(axs, "abc", titles, (-0.2, -0.2, -0.04)):
        ptitle(ax, f"({lab})", title, x=x)
    handles = [Line2D([], [], color=CORP["20ng"][1], marker="o", ms=4, mec="white", mew=0.5,
                      label=CORP["20ng"][0]),
               Line2D([], [], color="#444444", ls="-", marker="o", ms=3.8, mec="white",
                      mew=0.5, label="k = 10"),
               Line2D([], [], color=CORP["imdb"][1], marker="^", ms=4, mec="white", mew=0.5,
                      label=CORP["imdb"][0]),
               Line2D([], [], color="#444444", ls=(0, (3.5, 1.8)), marker="o", ms=3.8,
                      mfc="white", mew=0.8, label="k = 20 (panel a)"),
               Line2D([], [], color=CORP["nsmc"][1], marker="s", ms=4, mec="white", mew=0.5,
                      label=CORP["nsmc"][0]),
               Patch(fc="#9A9A9A", alpha=0.32, label="Seed-to-seed noise floor (IQR; dotted = median)")]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 0.0), columnspacing=1.8, handlelength=2.4)
    save(fig, "Fig3")


def main():
    s, lint, per, mine = load()
    if V4:
        inside = fig1_v4(s, mine)
        fig2_v4()
        fig3_v4(s)
    else:
        inside = fig1(s, mine)
        fig2()
        fig3(s)
    cells = fig4(s, lint, per)
    if V2 or V3:
        rr = json.loads((MINE / "rater_range_R1.json").read_text(encoding="utf-8"))
        fig_rq1_raters(mine, rr)
    else:
        fig5(mine)
    CHECK["Fig1_text_inside_boxes"] = inside
    CHECK["v2_rename_old_to_new"] = RENAME
    (OUT / "layout_check.json").write_text(json.dumps(CHECK, indent=1, ensure_ascii=False),
                                           encoding="utf-8")
    (OUT / ("figS2_cells.json" if V3 else "fig5_cells.json" if V2 else "fig4_cells.json")).write_text(json.dumps(cells, ensure_ascii=False), encoding="utf-8")
    for k, v in CHECK.items():
        print(k, v if not isinstance(v, dict) else
              {kk: (vv if kk != "overlaps" else len(vv)) for kk, vv in v.items()})


if __name__ == "__main__":
    main()
