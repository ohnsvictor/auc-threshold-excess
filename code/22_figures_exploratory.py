"""Exploratory figures (post hoc): Figure 5 (threshold scan), Figure 6 (subgroup heat map), Figure S1 (last digit).

  python 22_figures_exploratory.py sim|real
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.lines import Line2D

mode = sys.argv[1] if len(sys.argv) > 1 else "sim"
RES = Path(__file__).resolve().parent.parent / "Resultados" / ("sim" if mode == "sim" else "final")
EXP = RES / "exploratory"; FIG = RES / "Figuras"; FIG.mkdir(exist_ok=True)
NAVY, RED, GRAY, LIGHT = "#0b1f4d", "#c1121f", "#8c8c8c", "#c9c9c9"
mpl.rcParams.update({"font.family": "Arial", "font.size": 8, "pdf.fonttype": 42, "ps.fonttype": 42, "axes.linewidth": 0.8,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
def letter(ax, s, x=-0.17): ax.text(x, 1.04, s, transform=ax.transAxes, fontsize=12, fontweight="bold", va="bottom")
def save(fig, name): fig.savefig(FIG / f"{name}.pdf"); fig.savefig(FIG / f"{name}.png", dpi=600); plt.close(fig)

def scan():
    d = pd.read_csv(EXP / "threshold_scan.csv"); d = d[d.stat == "step"]
    titles = {"Imaging AI, all values": "Imaging AI, all values", "Imaging AI, three or more decimals": "Imaging AI, three or more decimals",
              "Control, all values": "Imaging without AI, all values", "Control, three or more decimals": "Imaging without AI, three or more decimals"}
    lim = (min(0.7, d.lo.min() * 0.97), max(1.4, d.hi.max() * 1.03))
    fig, axes = plt.subplots(2, 2, figsize=(7, 7))
    for ax, (g, t), L in zip(axes.ravel(), titles.items(), "ABCD"):
        x = d[d.group == g]
        for thr, col, ms in [(False, GRAY, 3.2), (True, RED, 4.6)]:
            k = x[x.threshold == thr]
            ax.errorbar(k.cut, k.estimate, yerr=[k.estimate - k.lo, k.hi - k.estimate], fmt="s", color=col, ms=ms, lw=0.9, capsize=0)
        ax.axhline(1, color="black", lw=0.8, ls="--")
        ax.set_yscale("log"); ax.set_ylim(*lim); ticks = [t_ for t_ in [0.7, 0.8, 0.9, 1, 1.1, 1.2, 1.3, 1.4, 1.5] if lim[0] <= t_ <= lim[1]]
        ax.set_yticks(ticks); ax.set_yticklabels([f"{v:g}" for v in ticks]); ax.yaxis.set_minor_locator(mpl.ticker.NullLocator())
        ax.set_xlim(0.585, 0.965); ax.set_xticks([0.6, 0.7, 0.8, 0.9]); ax.set_box_aspect(1)
        ax.set_xlabel("Cut point tested"); ax.set_ylabel("Step ratio (just above / just below)")
        ax.set_title(f"{t} (n = {int(x['values'].iloc[0]):,})", fontsize=8, fontweight="bold"); letter(ax, L)
    fig.legend(handles=[Line2D([], [], color=RED, marker="s", ms=4.6, lw=0.9, label="Threshold (0.70, 0.80, 0.90)"),
                        Line2D([], [], color=GRAY, marker="s", ms=3.2, lw=0.9, label="Other cut points")], loc="lower center", ncol=2, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.035, 1, 1), w_pad=1.5, h_pad=1.5); save(fig, "Figure5")

def heat():
    d = pd.read_csv(EXP / "subgroup_steps.csv")
    nice = {"classical_ml": "Other machine learning", "neuro": "Neurologic", "ultrasound": "US", "2 decimals": "Two decimals", "3 or more decimals": "Three or more decimals", "deep_learning": "Deep learning", "radiomics": "Radiomics", "proposed": "Proposed model",
            "combined": "Combined model", "comparator": "Comparator", "head_neck": "Head and neck", "gynecologic_obstetric": "Gynecologic and obstetric",
            "PET_nuclear": "PET or nuclear", "none": "No method term", "unspecified": "Not stated", "multiple": "More than one"}
    d["label"] = d.level.map(lambda s: nice.get(s, s[0].upper() + s[1:])).str.replace("-", "–")
    cols = ["0.70", "0.80", "0.90", "Pooled"]; rows = d.drop_duplicates(["variable", "level"])[["variable", "level", "label", "values"]].reset_index(drop=True)
    cmap = LinearSegmentedColormap.from_list("nwr", [NAVY, "white", RED]); norm = TwoSlopeNorm(vmin=0.6, vcenter=1, vmax=1.6)
    fig, ax = plt.subplots(figsize=(7, 9.2)); y = 0; yt, yl = [], []
    for v, grp in rows.groupby("variable", sort=False):
        ax.text(-0.08, y - 0.02, v, fontweight="bold", ha="right", va="center", transform=ax.get_yaxis_transform()); y += 1
        for _, r in grp.iterrows():
            for j, c in enumerate(cols):
                x = d[(d.variable == r.variable) & (d.level == r.level) & (d.stat == c)].iloc[0]
                ax.add_patch(plt.Rectangle((j, y - 0.5), 1, 1, fc=cmap(norm(np.clip(x.estimate, 0.6, 1.6))), ec="white", lw=1))
                sig = (x.lo > 1) or (x.hi < 1)
                ax.text(j + 0.5, y, f"{x.estimate:.2f} ({x.lo:.2f}, {x.hi:.2f})", ha="center", va="center", fontsize=7,
                        fontweight="bold" if sig else "normal", color="white" if abs(norm(np.clip(x.estimate, 0.6, 1.6)) - 0.5) > 0.3 else "black")
            yt.append(y); yl.append(f"{r.label} (n = {int(r['values']):,})"); y += 1
    ax.set_yticks(yt); ax.set_yticklabels(yl); ax.set_ylim(y - 0.5, -0.6); ax.set_xlim(0, 4)
    ax.set_xticks([0.5, 1.5, 2.5, 3.5]); ax.set_xticklabels(["Threshold 0.70", "Threshold 0.80", "Threshold 0.90", "Pooled"], fontweight="bold")
    ax.xaxis.tick_top(); ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)
    cb = fig.colorbar(mpl.cm.ScalarMappable(norm=norm, cmap=cmap), ax=ax, orientation="horizontal", fraction=0.025, pad=0.02, ticks=[0.6, 0.8, 1, 1.2, 1.4, 1.6])
    cb.set_label("Step ratio (just above / just below)"); cb.outline.set_linewidth(0.5)
    fig.tight_layout(); save(fig, "Figure6")

def digits():
    d = pd.read_csv(EXP / "last_digit.csv")
    fig, axes = plt.subplots(2, 2, figsize=(7, 7))
    panels = [("Imaging AI", 2), ("Imaging AI", 3), ("Control", 2), ("Control", 3)]
    for ax, (g, k), L in zip(axes.ravel(), panels, "ABCD"):
        x = d[(d.group == g) & (d.decimals == k)]
        ax.bar(x.digit, 100 * x.prop, color=[RED if i == 0 else LIGHT for i in x.digit], width=0.8)
        ax.axhline(10, color="black", lw=0.8, ls="--"); ax.set_xticks(range(10)); ax.set_ylim(0, 12.5); ax.set_box_aspect(1)
        ax.set_xlabel("Last digit of the reported AUC"); ax.set_ylabel("Values (%)")
        ax.set_title(f"{'Imaging AI' if g == 'Imaging AI' else 'Imaging without AI'}, {k} decimals (n = {int(x.N.sum()):,})", fontsize=8, fontweight="bold"); letter(ax, L)
    fig.tight_layout(w_pad=1.5, h_pad=1.5); save(fig, "FigureS1")

for f in (scan, heat, digits):
    f(); print(f.__name__, "ok")
