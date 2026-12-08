"""Figures 2, 3 and 4 from the result tables written by the R scripts.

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
    fig.legend(handles=[Patch(color=LIGHT, label="Observed"), Patch(color=RED, label="Observed, bin just above a threshold"),
                        Line2D([], [], color=NAVY, lw=1.2, label="Expected (95% CI)")], loc="lower center", ncol=3, fontsize=7.5, handlelength=1.4)
    fig.tight_layout(rect=(0, 0.035, 1, 1), w_pad=1.5, h_pad=1.5); save(fig, "Figure2")

# ---- Figure 3: excess and deficit ratios (forest plot with the estimates printed) ---------------
def figure3():
    r = pd.read_csv(RES / "excess_ratios.csv").set_index(["group", "stat"]); n = pd.read_csv(RES / "n_by_group.csv").set_index("group")
    groups = [("AI, all values", "Imaging AI, all values"), ("AI, development or internal", "Imaging AI, development or internal"),
              ("AI, external", "Imaging AI, external"), ("Control, all values", "Imaging without AI (control)")]
    rows = [("{}_0.70", "0.70", "thr"), ("{}_0.80", "0.80", "thr"), ("{}_0.90", "0.90", "thr"), ("{}_pooled", "Pooled", "pool"),
            ("placebo_{}_pooled", "Placebo (0.75, 0.85)", "pla")]
    fig = plt.figure(figsize=(7, 6.6)); H = len(groups) * (len(rows) + 1.6)
    axes = [fig.add_axes([0.285, 0.115, 0.185, 0.825]), fig.add_axes([0.655, 0.115, 0.185, 0.825])]
    lim = (0.6, 1.45)
    for ax, kind, xl, L in zip(axes, ["excess", "deficit"], ["Excess ratio", "Deficit ratio"], "AB"):
        y = 0.0
        for g, lab in groups:
            if ax is axes[0]:
                ax.text(-1.5, y, f"{lab} (n = {n.loc[g, 'values']:,})", transform=ax.get_yaxis_transform(), fontweight="bold", va="center", ha="left")
            y += 1
            for pat, rl, typ in rows:
                x = r.loc[(g, pat.format(kind))]
                ax.plot([x.lo, x.hi], [y, y], color="black", lw=0.9, zorder=2)
                if typ == "pool":
                    ax.fill([x.lo, x.estimate, x.hi, x.estimate], [y, y - 0.3, y, y + 0.3], color=RED, zorder=3)
                else:
                    ax.plot(x.estimate, y, "s", color=NAVY if typ == "thr" else "white", mec=NAVY if typ == "thr" else GRAY, ms=5, mew=1, zorder=3)
                if ax is axes[0]:
                    ax.text(-1.42, y, rl, transform=ax.get_yaxis_transform(), va="center", ha="left")
                ax.text(1.06, y, f"{x.estimate:.2f} ({x.lo:.2f}, {x.hi:.2f})", transform=ax.get_yaxis_transform(), va="center", ha="left",
                        fontweight="bold" if typ == "pool" else "normal")
                y += 1
            y += 0.6
        ax.axvline(1, color="black", lw=0.8, ls="--", zorder=1)
        ax.set_ylim(y - 0.9, -0.9); ax.set_yticks([]); ax.spines["left"].set_visible(False)
        ax.set_xscale("log"); ax.set_xlim(*lim); ax.set_xticks([0.6, 0.8, 1, 1.25]); ax.set_xticklabels(["0.6", "0.8", "1", "1.25"])
        ax.xaxis.set_minor_locator(mpl.ticker.NullLocator()); ax.set_xlabel(f"{xl} (observed/expected)")
        ax.text(0.5, 1.012, xl, transform=ax.transAxes, ha="center", va="bottom", fontweight="bold")
        ax.text(1.06, 1.012, "Ratio (95% CI)", transform=ax.transAxes, ha="left", va="bottom", fontweight="bold")
        ax.text(-0.08 if L == "B" else -1.5, 1.012, L, transform=ax.transAxes, fontsize=12, fontweight="bold", va="bottom", ha="left")
    axes[0].text(-1.3, 1.012, "Group and threshold", transform=axes[0].transAxes, ha="left", va="bottom", fontweight="bold")
    fig.legend(handles=[Line2D([], [], color="black", marker="s", mfc=NAVY, mec=NAVY, ms=5, lw=0.9, label="Threshold"),
                        Line2D([], [], color="black", marker="D", mfc=RED, mec=RED, ms=5, lw=0.9, label="Pooled thresholds"),
                        Line2D([], [], color="black", marker="s", mfc="white", mec=GRAY, ms=5, lw=0.9, label="Pooled placebo thresholds")],
               loc="lower center", ncol=3, fontsize=7.5)
    save(fig, "Figure3")

# ---- Figure 4: time; internal vs external; AUC vs sample size ---------------------------------
def figure4():
    p = pd.read_csv(RES / "S4_pairs.csv"); pts = pd.read_csv(RES / "S5_points.csv"); ln = pd.read_csv(RES / "S5_lines.csv")
    r = pd.read_csv(RES / "excess_ratios.csv"); yr = pd.read_csv(RES / "prop90_by_year.csv")
    fig, ((c, d), (a, b)) = plt.subplots(2, 2, figsize=(7, 7))
    a.scatter(p.internal, p.external, s=4, color=LIGHT, alpha=0.6, linewidths=0)
    a.plot([0.5, 1], [0.5, 1], color="black", lw=0.8, ls="--")
    a.plot(p.internal.median(), p.external.median(), "s", color=RED, ms=5, label="Median")
    a.set_xlim(0.5, 1); a.set_ylim(0.5, 1); a.set_xlabel("AUC, internal validation"); a.set_ylabel("AUC, external validation")
    a.legend(loc="lower right", fontsize=7.5)
    s_ = pts.sample(min(len(pts), 15000), random_state=1)
    b.scatter(s_.n_patients, s_.value, s=3, color=LIGHT, alpha=0.5, linewidths=0)
    xs = np.array([max(10, pts.n_patients.quantile(0.005)), pts.n_patients.quantile(0.995)])
    for (_, q), col, ls in zip(ln.iterrows(), [NAVY, RED, NAVY], [":", "-", "--"]):
        b.plot(xs, q.intercept + q.slope * np.log10(xs), color=col, lw=1.3, ls=ls, label={0.1: "10th percentile", 0.5: "Median", 0.9: "90th percentile"}[q.tau])
    b.set_xscale("log"); b.set_xlim(*xs); b.set_ylim(0.5, 1); b.set_xlabel("No. of patients"); b.set_ylabel("Reported AUC")
    h, l = b.get_legend_handles_labels(); b.legend(h[::-1], l[::-1], loc="lower left", fontsize=7.5)
    periods = ["2012-2017", "2018-2020", "2021-2023", "2024-2026"]
    for g, lab, col, off in [("AI, ", "Imaging AI", NAVY, -0.08), ("Control, ", "Imaging without AI (control)", GRAY, 0.08)]:
        e = r[(r.stat == "excess_pooled") & r.group.isin([g + q for q in periods])].set_index("group").loc[[g + q for q in periods]]
        c.errorbar(np.arange(4) + off, e.estimate, yerr=[e.estimate - e.lo, e.hi - e.estimate], fmt="s-", color=col, ms=4, lw=1, capsize=2, label=lab)
        y2 = yr[(yr.group == g.strip(", ")) & (yr.year <= 2026)]
        d.errorbar(y2.year + off, 100 * y2.prop, yerr=[100 * (y2.prop - y2.lo), 100 * (y2.hi - y2.prop)], fmt="s-", color=col, ms=4, lw=1, capsize=2, label=lab)
    c.axhline(1, color="black", lw=0.8, ls="--"); c.set_xticks(range(4)); c.set_xticklabels([q.replace("-", "\u2013") for q in periods])
    c.set_xlim(-0.5, 3.5); c.set_xlabel("Publication period"); c.set_ylabel("Pooled excess ratio (observed/expected)"); c.legend(loc="lower right", fontsize=7.5)
    d.set_xticks(range(2012, 2027, 2)); d.set_xlim(2011.5, 2026.5); d.set_ylim(0, None)
    d.set_xlabel("Publication year"); d.set_ylabel("AUC values of 0.90 or higher (%)"); d.legend(loc="lower right", fontsize=7.5)
    for ax, L in zip((c, d, a, b), "ABCD"): ax.set_box_aspect(1); letter(ax, L)
    fig.tight_layout(w_pad=1.5, h_pad=1.5); save(fig, "Figure4")

for f in (figure2, figure3, figure4):
    try:
        f(); print(f.__name__, "ok")
    except FileNotFoundError as e:
        print(f.__name__, "skipped:", e.filename)
