"""Draw the before-and-after Sankey figure (figures/sankey.pdf) from figures/sankey_data.csv.

Run from the repository root:  python figures/make_sankey.py

Each row is one scenario for the paper's illustrative 100-unit diversion. Columns:
  1. Before, totals: water that leaves the site (return flow) and water consumed on site.
  2. Before, by category: tailwater and seepage + percolation (return flow); crop ET and other ET (consumed).
  3. After, by category: the same categories plus freed water left in the river.
  4. After, totals: left in river, return flow, and consumed on site, each with its value before and the change.
Ribbons from column 2 to column 3 show what each category becomes: each keeps its amount with the
practice in place (`after_practice`), and the freed part follows the disposition. Local reuse is
split by the post-practice partition, as in Equation (6) of the manuscript. Colors mark where the
water ends up, not the practice.

CSV columns: scenario, title, code, part (crop|oet|quick|seep), before, after_practice,
share_protected, share_local_reuse.
"""
import csv
from collections import OrderedDict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as MPath

HERE = Path(__file__).resolve().parent
DATA = HERE / "sankey_data.csv"
OUT = HERE / "sankey.pdf"

PARTS = ["quick", "seep", "crop", "oet"]
LABEL = {"left": "Left in river", "quick": "Tailwater", "seep": "Seepage + percolation",
         "crop": "Crop ET", "oet": "Other ET"}
KIND = {"left": "early", "quick": "early", "seep": "late", "crop": "dep", "oet": "dep"}
COLOR = {"early": "#9bbbe0", "late": "#2f6db5", "dep": "#9f9a90", "ret": "#5b8fcd"}
XS = [0.16, 0.30, 0.50, 0.70]   # column positions (axes fraction)
NW = 0.011                      # node width
GAP = 5.0                       # vertical gap between nodes, in flow units
MINUS = "−"


def fmt(v):
    r = round(v, 1)
    s = f"{abs(r):g}"
    return (MINUS if r < 0 else "") + s


def sgn(v):
    return ("+" if v > 0.05 else "") + fmt(v)


def load():
    rows = list(csv.DictReader(open(DATA, encoding="utf-8")))
    sc = OrderedDict()
    for r in rows:
        s = sc.setdefault(r["scenario"], {"title": r["title"], "code": r["code"], "before": {}, "tau": {},
                                           "ls": float(r["share_protected"]), "lu": float(r["share_local_reuse"])})
        s["before"][r["part"]] = float(r["before"])
        s["tau"][r["part"]] = float(r["after_practice"])
    return sc


def compute(s):
    b, t = s["before"], s["tau"]
    F = sum(b.values()) - sum(t.values())
    wt = sum(t.values())
    frac = {k: t[k] / wt for k in PARTS}
    fin = {k: t[k] + s["lu"] * F * frac[k] for k in PARTS}
    fin["left"] = s["ls"] * F
    links = []
    for k in PARTS:  # column 2 -> column 3
        links.append(("b" + k, "a" + k, t[k], KIND[k]))
        freed = b[k] - t[k]
        links.append(("b" + k, "aleft", freed * s["ls"], "early"))
        for d in PARTS:
            links.append(("b" + k, "a" + d, freed * s["lu"] * frac[d], KIND[d]))
    fwet = (b["crop"] - t["crop"]) + (b["oet"] - t["oet"])
    return F, fwet, F - fwet, fin, links


def layout(nodes, top, height):
    """nodes: list of (id, value); returns {id: (y0, h)} stacked from the top, centred."""
    shown = [(i, v) for i, v in nodes if v > 1e-9]
    total = sum(v for _, v in shown) + GAP * (len(shown) - 1)
    y = top + (height - total) / 2
    pos = {}
    for i, v in shown:
        pos[i] = [y, v]
        y += v + GAP
    return pos


def ribbon(ax, x0, a0, x1, b0, h, color):
    xm = (x0 + x1) / 2
    verts = [(x0, a0), (xm, a0), (xm, b0), (x1, b0), (x1, b0 + h), (xm, b0 + h), (xm, a0 + h), (x0, a0 + h), (x0, a0)]
    codes = [MPath.MOVETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4, MPath.LINETO,
             MPath.CURVE4, MPath.CURVE4, MPath.CURVE4, MPath.CLOSEPOLY]
    ax.add_patch(PathPatch(MPath(verts, codes), facecolor=color, alpha=0.42, lw=0))


def draw(ax, s):
    F, fwet, fdry, fin, links = compute(s)
    b = s["before"]
    H = 100 + GAP * 4
    ret0, use0 = b["quick"] + b["seep"], b["crop"] + b["oet"]
    ret1, use1 = fin["quick"] + fin["seep"], fin["crop"] + fin["oet"]
    cols = [
        layout([("gret0", ret0), ("guse0", use0)], 0, H),
        layout([("b" + k, b[k]) for k in PARTS], 0, H),
        layout([("aleft", fin["left"])] + [("a" + k, fin[k]) for k in PARTS], 0, H),
        layout([("gleft", fin["left"]), ("gret1", ret1), ("guse1", use1)], 0, H),
    ]
    kind = {"gret0": "ret", "guse0": "dep", "gleft": "early", "gret1": "ret", "guse1": "dep", "aleft": "early"}
    for k in PARTS:
        kind["b" + k] = kind["a" + k] = KIND[k]
    # all links, in column order
    L = [("gret0", "b" + k, b[k], KIND[k]) for k in ("quick", "seep")]
    L += [("guse0", "b" + k, b[k], KIND[k]) for k in ("crop", "oet")]
    merged = OrderedDict()
    for sname, tname, v, c in links:
        key = (sname, tname)
        if key in merged:
            merged[key][2] += v
        else:
            merged[key] = [sname, tname, v, c]
    L += [tuple(x) for x in merged.values()]
    L += [("aleft", "gleft", fin["left"], "early")]
    L += [("a" + k, "gret1", fin[k], KIND[k]) for k in ("quick", "seep")]
    L += [("a" + k, "guse1", fin[k], KIND[k]) for k in ("crop", "oet")]
    L = [l for l in L if l[2] > 1e-9]
    colof = {}
    order = {}
    for ci, c in enumerate(cols):
        for ni, nid in enumerate(c):
            colof[nid], order[nid] = ci, ni
    out_y = {n: p[0] for c in cols for n, p in c.items()}
    in_y = dict(out_y)
    L.sort(key=lambda l: (colof[l[0]], order[l[0]], order[l[1]]))
    starts = {}
    for l in L:
        starts[id(l)] = out_y[l[0]]
        out_y[l[0]] += l[2]
    for l in sorted(L, key=lambda l: (order[l[1]], colof[l[0]], order[l[0]])):
        x0 = XS[colof[l[0]]] + NW
        x1 = XS[colof[l[1]]]
        ribbon(ax, x0, starts[id(l)], x1, in_y[l[1]], l[2], COLOR[l[3]])
        in_y[l[1]] += l[2]
    for ci, c in enumerate(cols):
        for nid, (y, v) in c.items():
            ax.add_patch(Rectangle((XS[ci], y), NW, max(v, 0.6), facecolor=COLOR[kind[nid]], lw=0))
    # labels: collect per column, push apart so they do not overlap, then draw
    pending = {}
    def lab(ci, nid, text, sub=None, left=False):
        y, v = cols[ci][nid]
        pending.setdefault(ci, []).append([y + v / 2, text, sub, left])
    def place():
        for ci, items in pending.items():
            items.sort(key=lambda t: t[0])
            sep = [12.0 if it[2] else 6.5 for it in items]
            for i in range(1, len(items)):
                need = (sep[i - 1] + sep[i]) / 2
                if items[i][0] < items[i - 1][0] + need:
                    items[i][0] = items[i - 1][0] + need
            over = items[-1][0] + sep[-1] / 2 - (H + 1)
            if over > 0:
                for it in items:
                    it[0] -= over
                for i in range(len(items) - 2, -1, -1):
                    need = (sep[i] + sep[i + 1]) / 2
                    if items[i][0] > items[i + 1][0] - need:
                        items[i][0] = items[i + 1][0] - need
            for yc, text, sub, left in items:
                x = XS[ci] - 0.008 if left else XS[ci] + NW + 0.008
                ha = "right" if left else "left"
                bbox = None if ci in (0, 3) else dict(facecolor="white", edgecolor="none", alpha=0.8, pad=0.5)
                if sub:
                    ax.text(x, yc - 2.6, text, ha=ha, va="center", fontsize=7.4, bbox=bbox)
                    ax.text(x, yc + 3.4, sub, ha=ha, va="center", fontsize=6.3, color="0.35")
                else:
                    ax.text(x, yc, text, ha=ha, va="center", fontsize=6.6, bbox=bbox)
    lab(0, "gret0", f"Return flow {fmt(ret0)}", "leaves the site", left=True)
    lab(0, "guse0", f"Consumed on site {fmt(use0)}", "crop and other ET", left=True)
    for k in PARTS:
        lab(1, "b" + k, f"{LABEL[k]} {fmt(b[k])}")
        if fin[k] > 1e-9:
            lab(2, "a" + k, f"{LABEL[k]} {fmt(fin[k])}")
    if fin["left"] > 1e-9:
        lab(2, "aleft", f"{LABEL['left']} {fmt(fin['left'])}")
        lab(3, "gleft", f"Left in river {fmt(fin['left'])}", f"before 0, change {sgn(fin['left'])}")
    lab(3, "gret1", f"Return flow {fmt(ret1)}",
        f"before {fmt(ret0)}, change {sgn(ret1 - ret0)}; lagged {fmt(b['seep'])} → {fmt(fin['seep'])}")
    lab(3, "guse1", f"Consumed on site {fmt(use1)}",
        f"before {fmt(use0)}, change {sgn(use1 - use0)}; " + (f"net depletion decrease {fmt(use0 - use1)}" if use0 >= use1 else f"net depletion increase {fmt(use1 - use0)}"))
    place()
    for ci, head in enumerate(["Before: totals", "Before", "After", "After: totals"]):
        ax.text(XS[ci] + NW / 2, -6, head, ha="center", va="bottom", fontsize=6.6, color="0.35")
    ax.text(0.0, -15, f"{s['title']} ({s['code']})", fontsize=8.6, fontweight="bold", va="bottom")
    ax.text(1.0, -15, f"Withdrawal decrease {fmt(F)} = depletion decrease {fmt(fwet)} + return-flow decrease {fmt(fdry)}",
            fontsize=7, ha="right", va="bottom", color="0.25")
    ax.set_xlim(0, 1)
    ax.set_ylim(H + 2, -18)
    ax.axis("off")


def main():
    plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "pdf.fonttype": 42})
    sc = load()
    fig, axes = plt.subplots(len(sc), 1, figsize=(7.2, 2.75 * len(sc)))
    for ax, s in zip(axes, sc.values()):
        draw(ax, s)
    fig.tight_layout(h_pad=1.2)
    fig.savefig(OUT, bbox_inches="tight")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
