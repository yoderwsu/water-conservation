"""Draw the bar-ledger and withdrawal-depletion (W-D) figures from figures/scenarios.csv.

Run from the repository root:  python figures/make_ledger.py   [--png DIR]

Writes, in figures/:
  ledger_pair1.pdf ... ledger_pair5.pdf   one figure per pair of scenarios: (a) bar ledgers side by side,
                                          (b) both scenarios on one W-D plane
  plane_overview.pdf                      every scenario on one change plane (two panels)
  ledgers_all.pdf                         the bar ledgers of all five pairs, without symbols (practitioner.tex)

Each scenario has rows, one per path of its use. CSV columns:
  scenario, pair, title, short (name of the after bar), before_label (name of the before bar),
  supply (word under each bar), left_label (name for water left in the source),
  part, label, kind, before, after_practice, share_left, share_local_reuse, share_reuse_new,
  reuse_depletion, reuse_consumed_part, reuse_return_part.
kind is one of ben (beneficial consumption C_b), oth (non-beneficial consumption C_n), sink (non-recoverable
outflow N), late (return flow via an aquifer), early (quick return flow). Depletion D = ben + oth + sink;
return flow R = late + early.

States follow the manuscript: 0 (before the site action) and 1 (after). after_practice gives the
measure alone. The water it saves, F, is left in the source (share_left) or put back to use on site
(local reuse): either in the measure's own mix of paths (share_local_reuse) or in a new use, such as
new homes, that consumes a fraction reuse_depletion (share_reuse_new). Savings in the manuscript are
for the whole site action: S_W = W0 - W1, S_D = D0 - D1. The measure-alone point is drawn as a hollow
dot where local reuse follows it.
"""
import argparse
import csv
from collections import OrderedDict
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle

HERE = Path(__file__).resolve().parent
DATA = HERE / "scenarios.csv"

INK, MUTED = "#1b2329", "#5d6a72"
FILL = {"ben": "#7d776c", "oth": "#b9b4aa", "sink": "#4a4f55", "late": "#2f6db5", "early": "#9bbbe0", "left": "#d7e6f5"}
KIND_NAME = {"ben": "Consumed, beneficial", "oth": "Consumed, other", "sink": "Lost to a sink",
             "late": "Back late, via an aquifer", "early": "Back early", "left": "Left in the source"}
STACK = ["ben", "oth", "sink", "late", "early", "left"]          # bottom to top
DEPLETING = ("ben", "oth", "sink")
RETURNING = ("late", "early")
COL = {"a": "#c0562f", "b": "#1f8a70", "": "#c0562f"}          # scenario colour by its letter
BASEC = "#5d6a72"
MINUS = "−"


def fmt(v):
    r = round(v, 1)
    return (MINUS if r < 0 else "") + f"{abs(r):g}"


def sgn(v):
    return "0" if abs(v) < 0.05 else ("+" if v > 0 else "") + fmt(v)


# ----------------------------------------------------------------------------- data
def load():
    sc = OrderedDict()
    for r in csv.DictReader(open(DATA, encoding="utf-8")):
        s = sc.setdefault(r["scenario"], {k: r[k] for k in ("scenario", "pair", "title", "short", "before_label", "supply", "left_label")}
                          | {"parts": [], "b": {}, "tau": {},
                             "ls": float(r["share_left"]), "lu": float(r["share_local_reuse"]),
                             "lt": float(r["share_reuse_new"]), "dt": float(r["reuse_depletion"]),
                             "tc": r["reuse_consumed_part"], "tr": r["reuse_return_part"]})
        s["parts"].append((r["part"], r["label"], r["kind"]))
        s["b"][r["part"]] = float(r["before"])
        s["tau"][r["part"]] = float(r["after_practice"])
    for s in sc.values():
        compute(s)
    return sc


def compute(s):
    kind = {k: t for k, _, t in s["parts"]}
    s["kind"] = kind
    W = lambda x: sum(x[k] for k in kind)
    D = lambda x: sum(x[k] for k in kind if kind[k] in DEPLETING)
    b, t = s["b"], s["tau"]
    F = W(b) - W(t)
    wt = W(t)
    fin = {k: t[k] + s["lu"] * F * t[k] / wt for k in kind}                  # local reuse in the tau mix
    if s["lt"]:
        fin[s["tc"]] += s["lt"] * F * s["dt"]
        fin[s["tr"]] += s["lt"] * F * (1 - s["dt"])
    fin["left"] = s["ls"] * F
    s["a"] = fin
    s["W0"], s["Wt"], s["W1"] = W(b), W(t), W(fin)
    s["D0"], s["Dt"], s["D1"] = D(b), D(t), D(fin)
    s["F"], s["Fwet"] = F, s["D0"] - s["Dt"]
    s["Fdry"] = F - s["Fwet"]
    s["dW"], s["dD"] = s["W1"] - s["W0"], s["D1"] - s["D0"]
    s["SW"], s["SD"] = s["W0"] - s["W1"], s["D0"] - s["D1"]
    s["phi"] = s["SD"] / s["SW"] if abs(s["SW"]) > 1e-9 else float("nan")
    # Practice code, as in Section 5, read from the measure alone: A if beneficial consumption falls,
    # else B or C by the larger part of F; flagged "local reuse" if the saved water is used again on site.
    dcb = sum(t[k] - b[k] for k in kind if kind[k] == "ben")
    typ = "D" if abs(F) < 0.5 else "A" if -dcb > 0.05 * F else "B" if s["Fwet"] > s["Fdry"] else "C"
    s["code"] = typ + ("·local reuse" if s["lu"] + s["lt"] > 0 else "")
    s["letter"] = s["scenario"][1:] if len(s["scenario"]) > 1 else ""


# ----------------------------------------------------------------------------- bar ledger
def ledger(ax, groups, gap_in=1.0, gap_out=1.5, bw=0.62, fs=1.0):
    """groups: list of lists of bars; a bar is (name, comps, under, kind, labels).
    Bars in a group are joined by bands; groups are separated by a wider gap."""
    xs, x, tops = [], 0.0, {}
    for gi, g in enumerate(groups):
        xs.append([])
        for bi in range(len(g)):
            xs[-1].append(x)
            x += bw + gap_in
        x += gap_out - gap_in
    top = max(sum(c.values()) for g in groups for _, c, _, _, _ in g)
    for gi, g in enumerate(groups):
        for bi, (name, comp, under, kind, labels) in enumerate(g):
            xc, y = xs[gi][bi], 0.0
            order = sorted(comp, key=lambda k: STACK.index(kind[k]))
            for k in order:
                v = comp[k]
                if v > 1e-9:
                    ax.add_patch(Rectangle((xc - bw / 2, y), bw, v, fc=FILL[kind[k]], ec="white", lw=0.9,
                                           hatch="////" if kind[k] == "sink" else None))
                    if v >= 0.05 * top:
                        dark = kind[k] in ("ben", "late", "sink")
                        ax.text(xc, y + v / 2, fmt(v), ha="center", va="center", fontsize=7 * fs, fontweight="bold",
                                color="white" if dark else INK,
                                bbox=dict(boxstyle="round,pad=0.1", fc=FILL[kind[k]], ec="none") if kind[k] == "sink" else None)
                tops[(gi, bi, k)] = (y, y + v)
                y += v
            dep = sum(v for k, v in comp.items() if kind[k] in DEPLETING)
            word = "depleted" if any(kind[k] == "sink" for k in comp) else "consumed"
            sep = " " if len(groups) == 1 else "\n"
            ax.annotate(f"{word}{sep}{fmt(dep)}", (xc, top), xytext=(0, 2), textcoords="offset points", ha="center", va="bottom", fontsize=6.6 * fs, color=INK,
                    fontweight="bold", linespacing=1.0)
            ax.annotate(name, (xc, 0), xytext=(0, -2.5), textcoords="offset points", ha="center", va="top",
                        fontsize=7 * fs, color=INK, fontweight="bold")
            ax.annotate(under, (xc, 0), xytext=(0, -2.5 - 8.5 * fs), textcoords="offset points", ha="center", va="top",
                        fontsize=6.6 * fs, color=MUTED)
        for bi in range(len(g) - 1):
            kind = g[bi][3]
            for k in set(g[bi][1]) | set(g[bi + 1][1]):
                (a0, a1), (b0, b1) = tops.get((gi, bi, k), (0, 0)), tops.get((gi, bi + 1, k), (0, 0))
                if a1 - a0 + b1 - b0 <= 1e-9:
                    continue
                xa, xb = xs[gi][bi] + bw / 2, xs[gi][bi + 1] - bw / 2
                ax.add_patch(Polygon([(xa, a0), (xb, b0), (xb, b1), (xa, a1)], fc=FILL[g[bi + 1][3].get(k, kind.get(k))], alpha=0.28, lw=0))
    ax.set_xlim(-bw / 2 - 0.25, xs[-1][-1] + bw / 2 + 0.25)
    ax.set_ylim(0, top)
    ax.axis("off")
    return top, xs


def group_bars(s, with_base=True):
    kind = dict(s["kind"], left="left")
    under = lambda w: f"{s['supply']} {fmt(w)}"
    base = (s["before_label"], dict(s["b"], left=0.0), under(s["W0"]), kind, None)
    after = (s["short"] if with_base is None else "After", s["a"], under(s["W1"]), kind, None)
    return [base, after] if with_base is not False else [after]


def legend_row(fig, scs, y):
    """Legend by fate, with the path names of the scenarios shown."""
    names = {}
    for s in scs:
        for k, lab, t in s["parts"]:
            names.setdefault(t, [])
            if lab not in names[t]:
                names[t].append(lab)
    names["left"] = list(dict.fromkeys(s["left_label"] for s in scs))
    present = [t for t in reversed(STACK) if t in names]
    handles = [Rectangle((0, 0), 1, 1, fc=FILL[t], ec="#999" if t == "left" else "white", lw=0.5,
                         hatch="////" if t == "sink" else None) for t in present]
    labels = [f"{KIND_NAME[t]}: {', '.join(n[0].lower() + n[1:] if i and n[1:2].islower() else n for i, n in enumerate(names[t]))}" if t != "left"
              else names[t][0] for t in present]
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, y), ncol=2,
               frameon=False, fontsize=6.6, handlelength=1.1, handleheight=1.1, columnspacing=1.2)


# ----------------------------------------------------------------------------- W-D plane
def arrow(ax, a, b, col, ls="-", lw=1.4, z=3):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=9, color=col, lw=lw, ls=ls,
                                 shrinkA=4, shrinkB=4, zorder=z))


def dot(ax, p, col, hollow=False, ms=6.5):
    ax.plot(*p, "o", ms=ms, mfc="white" if hollow else col, mec=col if hollow else "white", mew=1.3, zorder=5)


def diagonals(ax, x0, x1, y0, y1, step, label_r=True):
    """Grey lines of equal return flow R = W - D (or equal change in R on a change plane)."""
    span = x1 - x0
    for r in np.arange(-400, 401, step):
        ax.plot([x0 - 500, x1 + 500], [x0 - 500 - r, x1 + 500 - r], color="#c9d0d4" if r == 0 else "#e6e9ec",
                lw=0.9 if r == 0 else 0.6, zorder=0)
        xb = y0 + r
        if label_r and r >= 0 and x0 + span * 0.02 < xb < x1 - span * 0.1:
            ax.text(xb + span * 0.01, y0 + span * 0.012, f"R={r:g}", fontsize=5.6, color="#9aa4ab", va="bottom")


def plane(ax, scs, labpos):
    pts = [(s["W0"], s["D0"]) for s in scs] + [(s[w], s[d]) for s in scs for w, d in (("Wt", "Dt"), ("W1", "D1"))]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 24) * 1.5
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    x0, y0 = max(cx - span / 2, 0), max(cy - span / 2, 0)
    x1, y1 = x0 + span, y0 + span
    diagonals(ax, x0, x1, y0, y1, 10 if span < 60 else 20, label_r=min(ys) - y0 > 0.1 * span)
    drawn_base, drawn_tau = set(), set()
    for s in scs:
        col = COL[s["letter"]]
        b, t, f = (s["W0"], s["D0"]), (s["Wt"], s["Dt"]), (s["W1"], s["D1"])
        if b not in drawn_base:
            dot(ax, b, BASEC)
            dx, dy, ha = labpos.get("base" + s["scenario"], labpos.get("base", (0, 0, "left")))
            ax.text(b[0] + dx * span, b[1] + dy * span, "Before" + (f" ({s['scenario']})" if len(scs) > 1 and
                    any(o["W0"] != s["W0"] or o["D0"] != s["D0"] for o in scs) else ""),
                    fontsize=6.6, color=BASEC, fontweight="bold", ha=ha, va="center")
            drawn_base.add(b)
        same = abs(t[0] - f[0]) < 1e-6 and abs(t[1] - f[1]) < 1e-6
        if (b, t) not in drawn_tau:
            arrow(ax, b, t, col if same else "#444")
            drawn_tau.add((b, t))
        if not same:
            dot(ax, t, "#444", hollow=True)
            arrow(ax, t, f, col)
        dot(ax, f, col)
        twins = [o for o in scs if (o["W1"], o["D1"]) == f]
        if twins[0] is not s:
            continue
        dx, dy, ha = labpos.get(s["scenario"], (0.03, 0, "left"))
        text = f"{s['scenario']} {s['short']}" if len(twins) == 1 else "After (" + ", ".join(o["scenario"] for o in twins) + ")"
        ax.text(f[0] + dx * span, f[1] + dy * span, text, fontsize=6.6, color=col if len(twins) == 1 else INK,
                fontweight="bold", ha=ha, va="center")
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal")
    ax.set_xlabel("Withdrawal $W$", fontsize=7); ax.set_ylabel("Depletion $D$", fontsize=7)
    ax.tick_params(labelsize=6.5)
    return span


# ----------------------------------------------------------------------------- figures
LABPOS = {   # label offsets as fractions of the plane's span: (dx, dy, alignment)
    "1": {"1a": (-0.04, 0, "right"), "1b": (0, -0.07, "center"), "base": (0, -0.07, "center")},
    "2": {"2a": (-0.04, 0.04, "right"), "2b": (0, -0.07, "center"), "base": (0.03, -0.06, "left")},
    "3": {"3a": (0, -0.07, "center"), "3b": (0, -0.07, "center"), "base3a": (0.03, 0.03, "left"), "base3b": (0.03, 0.03, "left")},
    "4": {"4a": (0, -0.065, "center"), "4b": (0, -0.065, "center"), "base4a": (0.02, 0.05, "left"), "base4b": (0.02, 0.05, "left")},
    "5": {"5": (0.0, 0.07, "left"), "base": (0.0, 0.07, "right")},
}


def pair_figure(sc, pair, out):
    scs, groups = ledger_groups(sc, pair)
    shared = len(groups) == 1 and len(scs) == 2
    nbars = sum(len(g) for g in groups)
    fig = plt.figure(figsize=(6.5, 2.75))
    gs = fig.add_gridspec(1, 2, width_ratios=[0.9 + (0.6 if nbars > 3 else 0.45) * nbars, 1.9], wspace=0.14)
    axl, axp = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    top, xs = ledger(axl, groups)
    if not shared and len(scs) == 2:      # name each before-and-after group
        for gx, s in zip(xs, scs):
            axl.annotate(f"{s['scenario']}  {s['short']}", (sum(gx) / len(gx), top), xytext=(0, 20), textcoords="offset points",
                     ha="center", va="bottom", fontsize=7, color=COL[s["letter"]], fontweight="bold")
    plane(axp, scs, LABPOS[pair])
    pad = 32 if len(groups) == 2 else 18
    axl.set_title("(a) Bar ledger", fontsize=7.5, loc="left", color=INK, pad=pad)
    axp.set_title("(b) Withdrawal–depletion plane", fontsize=7.5, loc="left", color=INK, pad=pad)
    legend_row(fig, scs, 0.0)
    fig.savefig(out, bbox_inches="tight")
    return fig


def overview(sc, out):
    groups = [("(a) Same measure, with and without local reuse", ["1a", "1b", "2a", "2b"], (-56, 6), (-8, 44)),
              ("(b) Different practices or settings,\nno local reuse", ["3a", "3b", "4a", "4b", "5"], (-30, 6), (-24, 9))]
    tag = {"1a": (2, 1.5, "left"), "1b": (0, -3.5, "center"), "2a": (2, 0, "left"), "2b": (0, 3, "center"),
           "3a": (-2, 0, "right"), "3b": (0, -2.6, "center"), "4a": (-2, 0, "right"), "4b": (1.6, -1.6, "left"), "5": (2, 2.2, "left")}
    fig = plt.figure(figsize=(6.5, 3.35))
    gsp = fig.add_gridspec(1, 2, width_ratios=[62, 36], wspace=0.18)
    for gi, (title, keys, (xl, xh), (yl, yh)) in enumerate(groups):
        ax = fig.add_subplot(gsp[gi])
        diagonals(ax, xl, xh, yl, yh, 10, label_r=False)
        ax.axhline(0, color="#888", lw=0.7); ax.axvline(0, color="#888", lw=0.7)
        if gi == 0:
            ax.text(-30, 0.6, "depletion unchanged", ha="center", va="bottom", fontsize=5.6, color="#8f99a0")
        dot(ax, (0, 0), BASEC)
        ax.text(0.8, -1.2, "Before", fontsize=6.4, color=BASEC, va="top", fontweight="bold")
        for k in keys:
            s = sc[k]
            col = COL[s["letter"]]
            t = (s["Wt"] - s["W0"], s["Dt"] - s["D0"])
            f = (s["dW"], s["dD"])
            same = abs(t[0] - f[0]) < 1e-6 and abs(t[1] - f[1]) < 1e-6
            arrow(ax, (0, 0), t, col if same else "#444", lw=1.0 if f[0] < xl else 1.2)
            if not same:
                dot(ax, t, "#444", hollow=True)
                arrow(ax, t, f, col)
            if xl <= f[0] <= xh:
                dot(ax, f, col)
                dx, dy, ha = tag[k]
                ax.text(f[0] + dx, f[1] + dy, k, fontsize=7.2, color=col, fontweight="bold", ha=ha, va="center")
            else:   # off scale to the left: label at the edge
                ax.text(xl + 0.8, 1.2 + 1.6, f"{k} ← off scale: ΔW {sgn(f[0])}, ΔD {sgn(f[1])}",
                        fontsize=6.2, color=col, fontweight="bold", ha="left", va="bottom")
        ax.set_xlim(xl, xh); ax.set_ylim(yl, yh); ax.set_aspect("equal")
        ax.set_xlabel("Change in withdrawal, $\\Delta W$", fontsize=7)
        ax.set_ylabel("Change in depletion, $\\Delta D$", fontsize=7)
        ax.tick_params(labelsize=6.5)
        ax.set_title(title, fontsize=7.2, loc="left", color=INK)
    fig.savefig(out, bbox_inches="tight")
    return fig


def ledger_groups(sc, pair):
    scs = [s for s in sc.values() if s["pair"] == pair]
    if len(scs) == 2 and scs[0]["b"] == scs[1]["b"] and scs[0]["kind"] == scs[1]["kind"]:
        a, b = scs
        return scs, [[group_bars(b, None)[1], group_bars(a, None)[0], group_bars(a, None)[1]]]
    if len(scs) == 1:
        return scs, [group_bars(scs[0], None)]
    return scs, [group_bars(s) for s in scs]


PAIR_TITLE = {"1": "1  Irrigation efficiency", "2": "2  Indoor fixtures, inland city", "3": "3  Rainwater harvesting",
              "4": "4  Fallowing and turf removal", "5": "5  Industrial cooling"}


def all_ledgers(sc, out):
    """Bar ledgers of every pair on one page, with words only (for the plain-language companion)."""
    pairs = sorted({s["pair"] for s in sc.values()})
    fig, axs = plt.subplots(len(pairs), 1, figsize=(6.5, 1.9 * len(pairs)), gridspec_kw={"hspace": 1.25})
    for ax, pair in zip(axs, pairs):
        scs, groups = ledger_groups(sc, pair)
        top, xs = ledger(ax, groups, fs=0.88, gap_in=1.5, gap_out=2.2)
        ax.set_xlim(-0.75, 8.4)          # same bar width in every row
        if len(groups) == 2:
            for gx, s in zip(xs, scs):
                ax.annotate(s["short"], (sum(gx) / len(gx), top), xytext=(0, 20), textcoords="offset points",
                            ha="center", va="bottom", fontsize=7,
                        color=COL[s["letter"]], fontweight="bold")
        ax.set_title(PAIR_TITLE[pair], fontsize=8, loc="left", color=INK, pad=32 if len(groups) == 2 else 18)
    lg = axs[0].inset_axes([0.68, 0.0, 0.32, 1.0]); lg.axis("off")
    for j, t in enumerate(reversed(STACK)):
        y = 0.92 - j * 0.17
        lg.add_patch(Rectangle((0.02, y - 0.05), 0.08, 0.1, fc=FILL[t], ec="#999" if t == "left" else "white", lw=0.5,
                               hatch="////" if t == "sink" else None, transform=lg.transAxes))
        lg.text(0.14, y, {"left": "Left in the river or aquifer"}.get(t, KIND_NAME[t]), va="center", fontsize=7,
                color=INK, transform=lg.transAxes)
    fig.savefig(out, bbox_inches="tight")
    return fig


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", help="also write PNG previews to this folder")
    args = ap.parse_args()
    plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "pdf.fonttype": 42, "hatch.linewidth": 0.5,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#888",
                         "xtick.color": "#444", "ytick.color": "#444", "mathtext.fontset": "dejavuserif"})
    sc = load()
    figs = {f"ledger_pair{p}": pair_figure(sc, p, HERE / f"ledger_pair{p}.pdf") for p in sorted({s["pair"] for s in sc.values()})}
    figs["plane_overview"] = overview(sc, HERE / "plane_overview.pdf")
    figs["ledgers_all"] = all_ledgers(sc, HERE / "ledgers_all.pdf")
    if args.png:
        Path(args.png).mkdir(parents=True, exist_ok=True)
        for name, fig in figs.items():
            fig.savefig(Path(args.png) / f"{name}.png", dpi=170, bbox_inches="tight", facecolor="white")
    for s in sc.values():
        print(f"{s['scenario']:>3} {s['code']:<16} S_W {fmt(s['SW']):>4} S_D {fmt(s['SD']):>5} L_R {fmt(s['SW'] - s['SD']):>5} "
              f"phi {s['phi']:+.2f}")


if __name__ == "__main__":
    main()
