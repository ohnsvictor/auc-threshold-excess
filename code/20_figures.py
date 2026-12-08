"""Figures 2-5 from the result tables written by the R scripts.

  python 20_figures.py sim|real

Style: Arial, square panels of identical size, one chart type per figure, three colours with
fixed meaning (navy = imaging AI or expected curve, red = just above a threshold / internal,
gray = observed counts or control corpus), no text under the panels.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

mode = sys.argv[1] if len(sys.argv) > 1 else "sim"
ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "Resultados" / ("sim" if mode == "sim" else "final")
FIG = RES / "Figuras"; FIG.mkdir(exist_ok=True)
NAVY, RED, GRAY, LIGHT = "#0b1f4d", "#c1121f", "#8c8c8c", "#c9c9c9"
mpl.rcParams.update({"font.family": "Arial", "font.size": 8, "pdf.fonttype": 42, "ps.fonttype": 42,
                     "axes.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
                     "xtick.major.width": 0.8, "ytick.major.width": 0.8, "legend.frameon": False})
THR = [0.70, 0.80, 0.90]

def letter(ax, s):
    ax.text(-0.17, 1.04, s, transform=ax.transAxes, fontsize=12, fontweight="bold", va="bottom", ha="left")

def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf"); fig.savefig(FIG / f"{name}.png", dpi=600); plt.close(fig)

# ---- Figure 2: histograms with the expected curve --------------------------------------------
def figure2():
    cur = pd.read_csv(RES / "curves.csv"); n = pd.read_csv(RES / "n_by_group.csv").set_index("group")
    titles = {"AI, all values": "Imaging AI, all values", "AI, development or internal": "Imaging AI, development or internal",
              "AI, external": "Imaging AI, external", "Control, all values": "Imaging without AI (control)"}
    fig, axes = plt.subplots(2, 2, figsize=(7, 7))
    for ax, (g, title), L in zip(axes.ravel(), titles.items(), "ABCD"):
        d = cur[cur.group == g]
        above = d.lo.round(2).isin(THR)
        ax.bar(d.lo[~above], d.observed[~above], width=0.01, align="edge", color=LIGHT, edgecolor="white", linewidth=0.3)
        ax.bar(d.lo[above], d.observed[above], width=0.01, align="edge", color=RED, edgecolor="white", linewidth=0.3)
        for t in THR:                              # one local fit per threshold
            k = (d.lo >= t - 0.05 - 1e-9) & (d.lo < t + 0.05 - 1e-9)
            ax.fill_between(d.mid[k], d.exp_lo[k], d.exp_hi[k], color=NAVY, alpha=0.25, linewidth=0)
            ax.plot(d.mid[k], d.expected[k], color=NAVY, lw=1.2)
        ax.set_xlim(0.5, 1.0); ax.set_xticks(np.arange(0.5, 1.01, 0.1)); ax.set_ylim(0, max(d.observed.max(), np.nanmax(d.exp_hi)) * 1.08)
        ax.set_box_aspect(1); ax.set_xlabel("Reported AUC"); ax.set_ylabel("No. of AUC values")
        ax.set_title(f"{title} (n = {n.loc[g, 'values']:,})", fontsize=8, fontweight="bold")
        ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
        letter(ax, L)
    axes[0, 0].legend(handles=[Patch(color=LIGHT, label="Observed"), Patch(color=RED, label="Observed, bin just above a threshold"),
                               Line2D([], [], color=NAVY, lw=1.2, label="Expected (95% CI)")], loc="upper left", bbox_to_anchor=(0.0, 0.62), fontsize=7, handlelength=1.4)
    fig.tight_layout(w_pad=1.5, h_pad=1.5); save(fig, "Figure2")

# ---- Figure 3: excess and deficit ratios ------------------------------------------------------
def figure3():
    r = pd.read_csv(RES / "excess_ratios.csv")
    groups = [("AI, all values", "Imaging AI, all values", NAVY, "o", NAVY), ("AI, development or internal", "Imaging AI, development or internal", RED, "s", RED),
              ("AI, external", "Imaging AI, external", RED, "s", "white"), ("Control, all values", "Imaging without AI (control)", GRAY, "D", GRAY)]
    rows = [("{}_0.70", "0.70"), ("{}_0.80", "0.80"), ("{}_0.90", "0.90"), ("{}_pooled", "Pooled"),
            ("placebo_{}_0.75", "Placebo 0.75"), ("placebo_{}_0.85", "Placebo 0.85")]
    sel = r[r.group.isin([g[0] for g in groups])]
    lim = (min(0.6, sel.lo.min() * 0.97), max(1.5, sel.hi.max() * 1.03))
    fig, axes = plt.subplots(1, 2, figsize=(7, 4.1), sharex=True)
    for ax, kind, xl, L in zip(axes, ["excess", "deficit"], ["Excess ratio, bin just above (observed/expected)",
                                                             "Deficit ratio, bin just below (observed/expected)"], "AB"):
        for i, (pat, lab) in enumerate(rows):
            for k, (g, _, col, mk, face) in enumerate(groups):
                x = sel[(sel.group == g) & (sel.stat == pat.format(kind))].iloc[0]
                y = i + (k - 1.5) * 0.19
                ax.plot([x.lo, x.hi], [y, y], color=col, lw=1); ax.plot(x.estimate, y, mk, color=col, mfc=face, ms=4, mew=1)
        ax.axvline(1, color="black", lw=0.8, ls="--"); ax.axhline(3.5, color="black", lw=0.5)
        ax.set_yticks(range(len(rows))); ax.set_yticklabels([lab for _, lab in rows]); ax.set_ylim(len(rows) - 0.5, -0.5)
        ax.set_xscale("log"); ax.set_xlim(*lim); ticks = [t for t in [0.6, 0.8, 1, 1.25, 1.5, 2] if lim[0] <= t <= lim[1]]
        ax.set_xticks(ticks); ax.set_xticklabels([f"{t:g}" for t in ticks]); ax.xaxis.set_minor_locator(mpl.ticker.NullLocator())
        ax.set_xlabel(xl); ax.set_box_aspect(1); ax.set_ylabel("Threshold"); letter(ax, L)
    fig.legend(handles=[Line2D([], [], color=c, marker=m, mfc=f, ms=4, lw=1, label=l) for _, l, c, m, f in groups],
               loc="upper center", ncol=2, fontsize=7.5, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.93), w_pad=2); save(fig, "Figure3")

# ---- Figure 4: internal vs external; AUC vs sample size --------------------------------------
def figure4():
    p = pd.read_csv(RES / "S4_pairs.csv"); pts = pd.read_csv(RES / "S5_points.csv"); ln = pd.read_csv(RES / "S5_lines.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(7, 3.7))
    a.scatter(p.internal, p.external, s=4, color=GRAY, alpha=0.35, linewidths=0)
    a.plot([0.5, 1], [0.5, 1], color="black", lw=0.8, ls="--")
    a.plot(p.internal.median(), p.external.median(), "o", color=RED, ms=5, label="Median")
    a.set_xlim(0.5, 1); a.set_ylim(0.5, 1); a.set_xlabel("AUC, internal validation"); a.set_ylabel("AUC, external validation")
    a.legend(loc="upper left", fontsize=7.5); a.set_box_aspect(1); letter(a, "A")
    s = pts.sample(min(len(pts), 15000), random_state=1)
    b.scatter(s.n_patients, s.value, s=3, color=GRAY, alpha=0.2, linewidths=0)
    xs = np.array([max(10, pts.n_patients.quantile(0.005)), pts.n_patients.quantile(0.995)])
    for (_, r), col, ls in zip(ln.iterrows(), [NAVY, RED, NAVY], [":", "-", "--"]):
        b.plot(xs, r.intercept + r.slope * np.log10(xs), color=col, lw=1.3, ls=ls, label={0.1: "10th percentile", 0.5: "Median", 0.9: "90th percentile"}[r.tau])
    b.set_xscale("log"); b.set_xlim(*xs); b.set_ylim(0.5, 1); b.set_xlabel("No. of patients"); b.set_ylabel("Reported AUC")
    h, l = b.get_legend_handles_labels(); b.legend(h[::-1], l[::-1], loc="lower left", fontsize=7.5); b.set_box_aspect(1); letter(b, "B")
    fig.tight_layout(w_pad=2); save(fig, "Figure4")

# ---- Figure 5: time ---------------------------------------------------------------------------
def figure5():
    r = pd.read_csv(RES / "excess_ratios.csv"); y = pd.read_csv(RES / "prop90_by_year.csv")
    periods = ["2012-2017", "2018-2020", "2021-2023", "2024-2026"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7, 3.7))
    for g, lab, col, mk, off in [("AI, ", "Imaging AI", NAVY, "o", -0.08), ("Control, ", "Imaging without AI (control)", GRAY, "D", 0.08)]:
        d = r[(r.stat == "excess_pooled") & r.group.isin([g + p for p in periods])].set_index("group").loc[[g + p for p in periods]]
        x = np.arange(4) + off
        a.errorbar(x, d.estimate, yerr=[d.estimate - d.lo, d.hi - d.estimate], fmt=mk + "-", color=col, ms=4, lw=1, capsize=2, label=lab)
        d2 = y[y.group == g.strip(", ")]
        b.errorbar(d2.year + off, 100 * d2.prop, yerr=[100 * (d2.prop - d2.lo), 100 * (d2.hi - d2.prop)], fmt=mk + "-", color=col, ms=4, lw=1, capsize=2, label=lab)
    a.axhline(1, color="black", lw=0.8, ls="--"); a.set_xticks(range(4)); a.set_xticklabels([p.replace("-", "–") for p in periods])
    a.set_xlim(-0.5, 3.5); a.set_xlabel("Publication period"); a.set_ylabel("Pooled excess ratio (observed/expected)")
    a.legend(loc="upper left", fontsize=7.5); a.set_box_aspect(1); letter(a, "A")
    b.set_xticks(range(2012, 2027, 2)); b.set_xlim(2011.5, 2026.5); b.set_ylim(0, None)
    b.set_xlabel("Publication year"); b.set_ylabel("AUC values of 0.90 or higher (%)"); b.set_box_aspect(1); letter(b, "B")
    fig.tight_layout(w_pad=2); save(fig, "Figure5")

for f in (figure2, figure3, figure4, figure5):
    try:
        f(); print(f.__name__, "ok")
    except FileNotFoundError as e:
        print(f.__name__, "skipped:", e.filename)
