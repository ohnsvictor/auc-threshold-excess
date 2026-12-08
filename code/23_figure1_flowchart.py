"""Figure 1: flowchart of records, abstracts and AUC values (both corpora).
Reads Resultados/flow_counts.json. Style: Arial, black and white, square boxes, exclusions on the right.
"""
import json
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parent.parent
F = json.load(open(ROOT / "Resultados" / "flow_counts.json"))
OUT = ROOT / "Resultados" / "final" / "Figuras"; OUT.mkdir(parents=True, exist_ok=True)
mpl.rcParams.update({"font.family": "Arial", "font.size": 8, "pdf.fonttype": 42, "ps.fonttype": 42})
LW = 0.9
n = lambda x: f"{x:,}"

def box(ax, x, y, w, h, lines, align="center", bold_first=False):
    ax.add_patch(Rectangle((x, y), w, h, fc="white", ec="black", lw=LW))
    tx = x + w / 2 if align == "center" else x + 0.08
    if bold_first:
        ax.text(tx, y + h / 2, "\n".join(lines), ha=align, va="center", linespacing=1.45)
    else:
        ax.text(tx, y + h / 2, "\n".join(lines), ha=align, va="center", linespacing=1.45)

def arrow(ax, x0, y0, x1, y1):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", lw=LW, color="black", shrinkA=0, shrinkB=0, mutation_scale=8))

fig, ax = plt.subplots(figsize=(7, 6.2)); ax.set_xlim(0, 14); ax.set_ylim(0, 12.4); ax.axis("off")
W, WE = 3.0, 3.45
for x0, key, title in [(0.05, "ai", "Imaging AI"), (7.15, "ctrl", "Imaging without AI (control)")]:
    c = F[key]; cx = x0 + W / 2; xe = x0 + W + 0.3
    ax.text(x0 + (W + 0.3 + WE) / 2, 12.05, title, ha="center", va="center", fontweight="bold")
    box(ax, x0, 10.2, W, 1.3, ["Records retrieved", "from PubMed", f"(n = {n(c['records_retrieved'])})"])
    box(ax, x0, 5.6, W, 1.9, ["Eligible abstracts", f"(n = {n(c['eligible_abstracts'])})", "AUC values extracted", f"(n = {n(c['values_extracted'])})"])
    box(ax, x0, 0.3, W, 1.9, ["Analysis set", f"Abstracts (n = {n(c['abstracts_analysed'])})", "AUC values", f"(n = {n(c['values_analysed'])})"])
    arrow(ax, cx, 10.2, cx, 7.5); arrow(ax, cx, 5.6, cx, 2.2)
    ex1 = c["excluded_review_or_case_report"] + c["excluded_no_auc_value"]
    box(ax, xe, 7.75, WE, 2.2, [f"Records excluded (n = {n(ex1)})", "Review, meta-analysis or", f"case report (n = {n(c['excluded_review_or_case_report'])})",
                                "No AUC value in the", f"abstract (n = {n(c['excluded_no_auc_value'])})"], align="left")
    arrow(ax, cx, 8.85, xe, 8.85)
    ex2 = c["excluded_c_statistic"] + c["excluded_fewer_than_2_decimals"] + c["excluded_outside_0.50_0.999"]
    box(ax, xe, 2.45, WE, 2.9, [f"Values excluded (n = {n(ex2)})", "C statistic or C index", f"(n = {n(c['excluded_c_statistic'])})",
                                "Fewer than two decimals", f"(n = {n(c['excluded_fewer_than_2_decimals'])})",
                                "Below 0.50 or above 0.999", f"(n = {n(c['excluded_outside_0.50_0.999'])})"], align="left")
    arrow(ax, cx, 3.9, xe, 3.9)
fig.subplots_adjust(0.01, 0.01, 0.99, 0.99)
fig.savefig(OUT / "Figure1.pdf"); fig.savefig(OUT / "Figure1.png", dpi=600)
