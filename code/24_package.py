"""Assemble the manuscript package from the result files.

  python 24_package.py

Writes, in the project root:
  Figuras/            figures with the names used in the manuscript and the supplement
  Tabelas/            one CSV per table (UTF-8 with BOM)
  Resultados/final/results.json   every number and table that the documents print
"""
import json, shutil
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "Resultados" / "final"; EXP = RES / "exploratory"
FIG = ROOT / "Figuras"; TAB = ROOT / "Tabelas"
FIG.mkdir(exist_ok=True); TAB.mkdir(exist_ok=True)
DASH, MINUS = "–", "−"

f2 = lambda x: f"{round(x + (1e-9 if x >= 0 else -1e-9), 2):.2f}".replace("-", MINUS)
def f3(x):
    t = f"{x:.3f}"; return "0.000" if t == "-0.000" else t.replace("-", MINUS)
ci2 = lambda lo, hi: f"{f2(lo)}, {f2(hi)}"
ci3 = lambda lo, hi: f"{f3(lo)}, {f3(hi)}"
n_ = lambda x: f"{int(round(x)):,}"
def pval(p): return "<.001" if p < 0.001 else (f"{p:.3f}" if p < 0.01 else f"{p:.2f}").lstrip("0")

# ---- figures --------------------------------------------------------------------------------
FIGS = {"Figure1": "Figure1_flowchart", "Figure2": "Figure2_distributions", "Figure3": "Figure3_excess_deficit",
        "Figure4": "Figure4_time_validation_sample_size", "Figure5": "Figure5_threshold_scan", "Figure6": "Figure6_subgroups",
        "FigureS1": "FigureS1_last_digit"}
for old in FIG.glob("Figure*"): old.unlink()
for src, dst in FIGS.items():
    for ext in ("png", "pdf"):
        shutil.copy(RES / "Figuras" / f"{src}.{ext}", FIG / f"{dst}.{ext}")

T, N = {}, {}

# ---- numbers --------------------------------------------------------------------------------
er = pd.read_csv(RES / "excess_ratios.csv")
N["er"] = {f"{r.group}|{r.stat}": [r.estimate, r.lo, r.hi] for r in er.itertuples()}
N["flow"] = json.load(open(ROOT / "Resultados" / "flow_counts.json"))
N["n_by_group"] = pd.read_csv(RES / "n_by_group.csv").set_index("group").to_dict("index")
N["s4"] = pd.read_csv(RES / "S4_summary.csv").iloc[0].to_dict()
m4 = pd.read_csv(RES / "S4_model.csv"); N["s4_year"] = m4[m4.term == "I(year - 2019)"].iloc[0][["estimate", "lo", "hi", "p"]].to_dict()
q5 = pd.read_csv(RES / "S5_quantile_regression.csv")
N["s5"] = {f"{r.tau}|{r.term}": [r.estimate, r.lo, r.hi] for r in q5.itertuples()}; N["s5_n"] = [int(q5.n_values[0]), int(q5.n_abstracts[0])]
N["s8"] = pd.read_csv(RES / "S8_citation_model.csv").iloc[0].to_dict()
N["s8_desc"] = pd.read_csv(RES / "S8_descriptive.csv").to_dict("records")
sens = pd.read_csv(RES / "sensitivity.csv")
N["sens"] = {f"{r.analysis}|{r.stat}": [r.estimate, r.lo, r.hi] for r in sens.itertuples()}
sc = pd.read_csv(RES / "sensitivity_context.csv"); N["sens_ctx"] = {r.stat: [r.estimate, r.lo, r.hi] for r in sc.itertuples()}
ph = pd.read_csv(EXP / "posthoc_one_decimal.csv")
N["posthoc"] = {f"{r.analysis}|{r.stat}": [r.estimate, r.lo, r.hi] for r in ph.itertuples()}
N["posthoc_n"] = {r.analysis: [int(r.values), int(r.abstracts)] for r in ph.drop_duplicates("analysis").itertuples()}
scan = pd.read_csv(EXP / "threshold_scan.csv"); ranks = pd.read_csv(EXP / "threshold_scan_ranks.csv")
N["scan"] = {f"{r.group}|{r.cut:.2f}|{r.stat}": [r.estimate, r.lo, r.hi] for r in scan.itertuples()}
N["rank"] = {f"{r.group}|{r.cut:.2f}": int(r.rank_from_top) for r in ranks.itertuples()}; N["n_cuts"] = int(ranks.n_cuts[0])
sub = pd.read_csv(EXP / "subgroup_steps.csv")
N["sub"] = {f"{r.variable}|{r.level}|{r.stat}": [r.estimate, r.lo, r.hi] for r in sub.itertuples()}
N["sub_n"] = {f"{r.variable}|{r.level}": int(r.values) for r in sub.drop_duplicates(["variable", "level"]).itertuples()}
disp = pd.read_csv(EXP / "displaced_values.csv")
N["disp"] = {f"{r.group}|{r.threshold:.2f}|{r.stat}": [r.estimate, r.lo, r.hi] for r in disp.itertuples()}
cal = pd.read_csv(RES / "caliper.csv")
ld = pd.read_csv(EXP / "last_digit.csv"); N["last_digit"] = {f"{r.group}|{r.decimals}|{r.digit}": r.prop for r in ld.itertuples()}
od = pd.read_csv(EXP / "one_decimal_values.csv"); N["one_dec"] = {f"{r.group}|{r.value:g}": int(r.N) for r in od.itertuples()}
py = pd.read_csv(RES / "prop90_by_year.csv"); N["prop90"] = {f"{r.group}|{r.year}": [r.prop, r.lo, r.hi, int(r.values)] for r in py.itertuples()}
N["one_dec_total"] = {g: int(d.N.sum()) for g, d in od.groupby("group")}

# descriptive summaries of the analysis sets
def load(c):
    d = pd.read_csv(ROOT / "Dados" / "analysis" / f"values_{c}.csv.gz", dtype={"pmid": str})
    return d[(d.metric == "roc") & (d.decimals >= 2) & (d.value >= 0.50) & (d.value <= 0.999)]
N["desc"] = {}
for c in ("ai", "ctrl"):
    d = load(c); q = d.value.quantile([.25, .5, .75])
    N["desc"][c] = {"values": len(d), "abstracts": d.pmid.nunique(), "median": q[.5], "q1": q[.25], "q3": q[.75],
                    "p90": (d.value >= 0.90).mean(), "p80": (d.value >= 0.80).mean(), "p70": (d.value >= 0.70).mean(),
                    "journals": d.drop_duplicates("pmid").journal.nunique()}
    if c == "ai":
        cs = np.where(d.context_source == "sentence", d.context, "unspecified")
        for k in ("training", "internal", "external"):
            v = d.value[cs == k]; N["desc"][f"ai_{k}"] = {"values": len(v), "median": v.median(), "q1": v.quantile(.25), "q3": v.quantile(.75)}
        a = d.drop_duplicates("pmid"); N["desc"]["ai_y2027"] = int((a.year > 2026).sum())
        N["desc"]["ai_npat"] = int(a.n_patients.notna().sum())
    else:
        N["desc"]["ctrl_npat"] = int(d.drop_duplicates("pmid").n_patients.notna().sum())

# ---- Table 1 --------------------------------------------------------------------------------
t1 = pd.read_csv(RES / "Table1.csv", keep_default_na=False)
nice = {"thoracic": "Thoracic", "abdominal": "Abdominal", "neuro": "Neurologic", "breast": "Breast", "musculoskeletal": "Musculoskeletal",
        "head_neck": "Head and neck", "cardiovascular": "Cardiovascular", "gynecologic_obstetric": "Gynecologic and obstetric",
        "genitourinary": "Genitourinary", "other": "Other", "ultrasound": "US", "multiple": "More than one", "unspecified": "Not stated",
        "radiography": "Radiography", "mammography": "Mammography", "PET_nuclear": "PET or nuclear medicine", "deep_learning": "Deep learning",
        "radiomics": "Radiomics", "classical_ml": "Other machine learning", "none": "No method term", "internal": "Internal validation",
        "training": "Training or development", "external": "External validation", "proposed": "Proposed model", "combined": "Combined model",
        "comparator": "Comparator", "2": "Two", "3 or more": "Three or more"}
head1 = {"Publication period, abstracts": "Publication period", "Clinical area, abstracts": "Clinical area", "Modality, abstracts": "Imaging modality",
         "Method, abstracts": "Method", "Region of first author, abstracts": "Region of the first author",
         "Validation context, values": "Validation context of the AUC value§", "Role, values": "Role of the AUC value", "Decimals, values": "Decimal places of the AUC value"}
rows, seen = [], set()
for r in t1.itertuples(index=False):
    ch, lv, a, c = r; a, c = a.strip().replace("-", DASH) if "(" in a and "IQR" in ch else a.strip(), c.strip().replace("-", DASH) if "IQR" in ch else c.strip()
    if ch in head1:
        if ch not in seen: rows.append([head1[ch], "", ""]); seen.add(ch)
        if ch.startswith("Publication") and lv == "": lv = "2027 (issue date)"
        if ch.startswith("Validation") and lv == "unspecified": lv = "Not stated in the sentence"
        if ch.startswith("Method") and lv == "none" and a == "": continue
        rows.append(["   " + nice.get(lv, lv).replace("-", DASH), a, c if not (ch.startswith("Method")) else (c or "NA")])
    elif ch == "Radiology journal, abstracts":
        if lv == "TRUE": rows.append(["Published in a radiology journal†", a, c])
    elif ch == "Reports a CI, abstracts":
        if lv == "TRUE": rows.append(["Abstract mentions a CI", a, c])
    else:
        lab = {"No. of abstracts": "No. of abstracts", "No. of AUC values": "No. of AUC values",
               "AUC values per abstract, median (IQR)": "AUC values per abstract*", "No. of patients, median (IQR)": "No. of patients*‡"}[ch]
        rows.append([lab, a, c])
# median AUC row after the values-per-abstract row
d = N["desc"]; med = lambda k: f"{f2(d[k]['median'])} ({f2(d[k]['q1'])}{DASH}{f2(d[k]['q3'])})"
rows.insert(3, ["Reported AUC*", med("ai"), med("ctrl")])
# "Not stated" goes last within the modality block
i = next(k for k, r in enumerate(rows) if r[0] == "   Not stated"); j = next(k for k, r in enumerate(rows) if r[0] == "   PET or nuclear medicine")
rows.insert(j, rows.pop(i))
# method rows for the control corpus are not applicable
for r in rows:
    if r[0].strip() in ("Deep learning", "Radiomics", "Other machine learning", "No method term"): r[2] = "NA"
T["T1"] = rows

# ---- Table 2 --------------------------------------------------------------------------------
G = [("AI, all values", "Imaging AI, all values"), ("AI, development or internal", "Imaging AI, development or internal validation"),
     ("AI, external", "Imaging AI, external validation"), ("Control, all values", "Imaging without AI (control)"),
     ("Ratio AI / control", "Ratio, imaging AI to control"), ("Ratio internal / external", "Ratio, development or internal to external validation")]
ST = [("{}_0.70", "0.70"), ("{}_0.80", "0.80"), ("{}_0.90", "0.90"), ("{}_pooled", "Pooled (primary outcome)"),
      ("placebo_{}_0.75", "0.75 (placebo)"), ("placebo_{}_0.85", "0.85 (placebo)"), ("placebo_{}_pooled", "Pooled placebo")]
rows = []
for g, lab in G:
    nv = N["n_by_group"].get(g); rows.append([lab + (f" (n = {n_(nv['values'])} values)" if nv else ""), "", "", "", ""])
    for pat, sl in ST:
        e, dfc = N["er"][f"{g}|{pat.format('excess')}"], N["er"][f"{g}|{pat.format('deficit')}"]
        rows.append(["   " + (sl if not (sl.startswith("Pooled (") and g != "AI, all values") else "Pooled"), f2(e[0]), ci2(e[1], e[2]), f2(dfc[0]), ci2(dfc[1], dfc[2])])
T["T2"] = rows

# ---- supplementary tables -------------------------------------------------------------------
import importlib.util
spec = importlib.util.spec_from_file_location("q", Path(__file__).parent / "00_queries.py"); Q = importlib.util.module_from_spec(spec); spec.loader.exec_module(Q)
T["S_search"] = [["Imaging AI terms (A)", Q.AI], ["Imaging terms (B)", Q.IMG], ["AUC terms (C)", Q.AUCQ],
                 ["Publication types excluded (D)", Q.EXCL], ["Animal-only studies excluded (E)", Q.NOTHUMAN],
                 ["Imaging AI corpus", "A AND B AND C, D, E; publication years 2012 to 2026, one query per year"],
                 ["Control corpus", "B AND C NOT A, D, E; publication years 2012 to 2026, one query per year"]]

# validation rounds
VR = []; samples = {1: "300 + 100", 2: "300 + 100", 3: "300 + 100", 4: "300 + 100", 5: "300 + 200"}
crit = {1: "Not met (imaging AI precision)", 2: "Not met (control precision)", 3: "Not met (control precision)", 4: "Not met (control recall)", 5: "Met"}
N["val"] = {}
for r in range(1, 6):
    m = json.load(open(ROOT / "Resultados" / f"validation_metrics{'' if r == 1 else f'_r{r}'}.json"))["metrics"]
    a = m["all_values|ai|weighted"]; c = m.get("all_values|ctrl|unweighted") or m["all_values|ctrl"]
    cell = lambda x: [f3(x[0]), f"{f3(x[1][0])}, {f3(x[1][1])}"]
    VR.append([str(r), samples[r], *cell(a["A_precision"]), *cell(a["A_recall"]), *cell(c["A_precision"]), *cell(c["A_recall"]), crit[r]])
    if r == 5:
        N["val"] = {"ai_p": a["A_precision"], "ai_r": a["A_recall"], "c_p": c["A_precision"], "c_r": c["A_recall"],
                    "ctx_acc": m["context|ai"]["accuracy_A"], "ctx_kappa": m["context|ai"]["kappa_A"], "ctx_n": m["context|ai"]["n"],
                    "ctx_sentence_only_acc": m["context|ai|sentence_only"]["accuracy_A"], "ctx_sentence_only_kappa": m["context|ai|sentence_only"]["kappa_A"],
                    "ctx_sentence_acc": m["context|ai|by_source"]["sentence"]["accuracy_A"], "ctx_sentence_n": m["context|ai|by_source"]["sentence"]["n"]}
T["S_validation"] = VR

# simulation
pw = pd.read_csv(ROOT / "Resultados" / "sim" / "power_summary.csv"); pw = pw[pw.group == "all"]
mlab = {"local": "Local quadratic, window of 0.07 (primary)", "local_wide": "Local quadratic, window of 0.08, wider exclusion zone", "spline": "Global natural cubic spline"}
rows = []
for h, dd in pw.groupby("hack"):
    rows.append([{0: "No planted excess", 0.25: "Planted excess, scale 0.25", 0.5: "Planted excess, scale 0.50", 1: "Planted excess, scale 1.00"}[h], "", "", "", ""])
    for r in dd.itertuples():
        rows.append(["   " + mlab[r.model], f3(r.mean_excess_ratio), f"{100 * r.power:.1f}", f3(r.mean_placebo_ratio), f"{100 * r.placebo_positive:.1f}"])
T["S_sim"] = rows
N["sim"] = {f"{r.model}|{r.hack:g}": [r.mean_excess_ratio, r.power, r.mean_placebo_ratio, r.placebo_positive] for r in pw.itertuples()}

# extraction error by bin
eb = pd.read_csv(RES / "extraction_error_by_bin.csv")
rows = []
for c, lab in (("ai", "Imaging AI"), ("ctrl", "Imaging without AI (control)")):
    rows.append([lab, "", "", "", "", ""])
    for r in eb[eb.corpus == c].itertuples():
        rows.append(["   " + r.bin, str(r.TP), str(r.FP), str(r.FN), f3(r.precision), f3(r.recall)])
T["S_error"] = rows
N["err"] = {f"{r.corpus}|{r.bin}": {"precision": r.precision, "recall": r.recall, "TP": int(r.TP), "FN": int(r.FN)} for r in eb.itertuples()}

# caliper
rows = []
for g, lab in (("AI, all values", "Imaging AI"), ("Control, all values", "Imaging without AI (control)")):
    rows.append([lab, "", "", "", "", "", ""])
    for r in cal[cal.group == g].itertuples():
        rows.append([f"   {r.threshold:.2f}, width {r.delta:.2f}", n_(r.n_above), n_(r.n_below), f3(r.prop_above), ci3(r.lo, r.hi), f3(r.null_prop), pval(r.p)])
T["S_caliper"] = rows
N["caliper"] = {f"{r.group}|{r.threshold:.2f}|{r.delta:.2f}": [r.n_above, r.n_below, r.prop_above, r.null_prop, r.p] for r in cal.itertuples()}

# periods and role
rows = []
blocks = [("Imaging AI, by publication period", [f"AI, {p}" for p in ("2012-2017", "2018-2020", "2021-2023", "2024-2026")]),
          ("Imaging without AI (control), by publication period", [f"Control, {p}" for p in ("2012-2017", "2018-2020", "2021-2023", "2024-2026")]),
          ("Imaging AI, by role of the value", ["AI, role: proposed", "AI, role: combined", "AI, role: comparator"])]
for title, gs in blocks:
    rows.append([title, "", "", "", "", "", ""])
    for g in gs:
        e, dfc, p = N["er"][f"{g}|excess_pooled"], N["er"][f"{g}|deficit_pooled"], N["er"][f"{g}|placebo_excess_pooled"]
        lab = g.split(", ", 1)[1].replace("role: ", "").replace("-", DASH); lab = nice.get(lab, lab)
        rows.append(["   " + lab, f2(e[0]), ci2(e[1], e[2]), f2(dfc[0]), ci2(dfc[1], dfc[2]), f2(p[0]), ci2(p[1], p[2])])
T["S_period"] = rows

# sensitivity analyses
order = ["Primary analysis"] + sorted([a for a in sens.analysis.unique() if a != "Primary analysis"], key=lambda s: (int(s.split(".")[0].rstrip("abcde")), s))
rows = []
for a in order:
    dd = sens[sens.analysis == a]; g = lambda s: N["sens"][f"{a}|{s}"]
    e, dfc, p = g("excess_pooled"), g("deficit_pooled"), g("placebo_excess_pooled")
    lab = (a.replace("df = 12 by AIC", "degrees of freedom chosen by Akaike information criterion: 12").replace("5. Excluding 2026", "5. Excluding 2026 and 2027 (incomplete years)")
           .replace("8e. Bins of 0.005 (values with three or more decimals)", "8e. Expected distribution fitted on bins of 0.005 (values with three or more decimals; same window of 0.01)")
           .replace("C-statistic and C-index", "C statistic and C index"))
    rows.append([lab, n_(dd["values"].iloc[0]), f2(e[0]), ci2(e[1], e[2]), f2(dfc[0]), ci2(dfc[1], dfc[2]), f2(p[0]), ci2(p[1], p[2])])
T["S_sens"] = rows
# excess ratios by threshold according to the number of decimals (prespecified and post hoc)
def dec_row(lab, nv, get):
    return ["   " + lab, n_(nv), *sum(([f2(get(s)[0]), ci2(*get(s)[1:])] for s in ("excess_0.70", "excess_0.80", "excess_0.90", "excess_pooled")), [])]
sv = lambda a: sens[sens.analysis == a]["values"].iloc[0]
A3, A1, C3, C1 = "Imaging AI, three or more decimals", "Imaging AI, including one-decimal values", "Control, three or more decimals", "Control, including one-decimal values"
T["S_dec"] = [["Imaging AI"] + [""] * 9,
    dec_row("Two or more decimals (primary analysis)", sv("Primary analysis"), lambda s: N["sens"][f"Primary analysis|{s}"]),
    dec_row("Three or more decimals", sv("1. Three or more decimals only"), lambda s: N["sens"][f"1. Three or more decimals only|{s}"]),
    dec_row("Two decimals", sv("2. Two decimals only"), lambda s: N["sens"][f"2. Two decimals only|{s}"]),
    dec_row("One or more decimals*", N["posthoc_n"][A1][0], lambda s: N["posthoc"][f"{A1}|{s}"]),
    ["Imaging without AI (control)"] + [""] * 9,
    dec_row("Two or more decimals", N["n_by_group"]["Control, all values"]["values"], lambda s: N["er"][f"Control, all values|{s}"]),
    dec_row("Three or more decimals*", N["posthoc_n"][C3][0], lambda s: N["posthoc"][f"{C3}|{s}"]),
    dec_row("One or more decimals*", N["posthoc_n"][C1][0], lambda s: N["posthoc"][f"{C1}|{s}"])]
T["S_onedec"] = [[f"{v:.1f}", n_(N["one_dec"].get(f"Imaging AI|{v:g}", 0)), n_(N["one_dec"].get(f"Control|{v:g}", 0))] for v in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0)]

# threshold scan: the three thresholds and their ranks
rows = []
for g in ranks.group.unique():
    rows.append([g.replace("Control", "Imaging without AI"), "", "", "", "", ""])
    for t in ("0.70", "0.80", "0.90"):
        a, b, s = (N["scan"][f"{g}|{t}|{k}"] for k in ("above", "below", "step"))
        rows.append(["   " + t, f2(a[0]), f2(b[0]), f2(s[0]), ci2(s[1], s[2]), f"{N['rank'][f'{g}|{t}']} of {N['n_cuts']}"])
T["S_scan"] = rows
# full scan for the imaging AI corpus and control
cuts = sorted(scan.cut.unique()); rows = []
for c in cuts:
    r = [f"{c:.2f}"]
    for g in ("Imaging AI, all values", "Control, all values"):
        s = N["scan"][f"{g}|{c:.2f}|step"]; r += [f2(s[0]), ci2(s[1], s[2])]
    rows.append(r)
T["S_scan_full"] = rows

# displaced values
rows = []
for g in disp.group.unique():
    rows.append([g.replace("Control", "Imaging without AI") + f" (n = {n_(disp[disp.group == g]['values'].iloc[0])})", "", "", "", ""])
    for t in ("0.70", "0.80", "0.90"):
        a, b = N["disp"][f"{g}|{t}|missing_below"], N["disp"][f"{g}|{t}|excess_above"]
        rows.append(["   " + t, n_(a[0]), f"{n_(a[1])}, {n_(a[2])}".replace("-", MINUS), n_(b[0]).replace("-", MINUS), f"{n_(b[1])}, {n_(b[2])}".replace("-", MINUS)])
T["S_disp"] = rows

# rounding (post hoc): position of three-decimal values within the 0.01 bin, and counts in 0.005 intervals
ru = pd.read_csv(EXP / "rounding_upper_half.csv"); rh = pd.read_csv(EXP / "rounding_half_bin_counts.csv")
N["round"] = {f"{r.group}|{r.stat}": [r.estimate, r.lo, r.hi] for r in ru.itertuples()}
N["round_n"] = {f"{r.group}|{r.stat[-2:]}": int(r.values) for r in ru.itertuples() if r.stat.startswith("share_")}
N["half"] = {f"{r.group}|{r.threshold:.2f}|{r.lower:.3f}": int(r.values) for r in rh.itertuples()}
p1 = lambda x: f"{round(100 * x + (1e-9 if x >= 0 else -1e-9), 1):.1f}".replace("-", MINUS)
rows = []
for g in ("Imaging AI", "Control"):
    o = N["round"][f"{g}|other"]
    rows.append([g.replace("Control", "Imaging without AI (control)"), "", "", "", ""])
    for b in ("69", "79", "89"):
        sh, d = N["round"][f"{g}|share_{b}"], N["round"][f"{g}|diff_{b}"]
        rows.append([f"   0.{b}0{DASH}0.{b}9", n_(N["round_n"][f"{g}|{b}"]), f"{p1(sh[0])} ({p1(sh[1])}, {p1(sh[2])})", f"{p1(o[0])} ({p1(o[1])}, {p1(o[2])})", f"{p1(d[0])} ({p1(d[1])}, {p1(d[2])})"])
T["S_round"] = rows
rows = []
for g in ("Imaging AI", "Control"):
    rows.append([g.replace("Control", "Imaging without AI (control)")] + [""] * 8)
    for t in (0.70, 0.80, 0.90):
        rows.append([f"   {t:.2f}"] + [n_(N["half"][f"{g}|{t:.2f}|{t + k * 0.005:.3f}"]) for k in range(-4, 4)])
T["S_half"] = rows

# quantile regression
tl = {"logn": "No. of patients (per 10-fold increase)", "ctxtraining": "Training or development (vs not stated)", "ctxinternal": "Internal validation (vs not stated)",
      "ctxexternal": "External validation (vs not stated)", "methoddeep_learning": "Deep learning (vs other machine learning)",
      "methodradiomics": "Radiomics (vs other machine learning)", "yr": "Publication year (per year)"}
rows = []
for term, lab in tl.items():
    r = [lab]
    for tau in (0.1, 0.5, 0.9):
        e = N["s5"][f"{tau}|{term}"]; r += [f3(e[0]), ci3(e[1], e[2])]
    rows.append(r)
T["S_quant"] = rows

# logistic model
s7 = pd.read_csv(RES / "S7_logistic.csv"); N["s7"] = {f"{r.model}|{r.term}": [r.estimate, r.lo, r.hi, r.p] for r in s7.itertuples()}
N["s7_n"] = {r.model: int(r.n_values) for r in s7.drop_duplicates("model").itertuples()}
M1, M2 = "without sample size (all values)", "with sample size (complete cases)"
secs = [("Validation context (vs external validation)", [("ctxtraining", "Training or development"), ("ctxinternal", "Internal validation"), ("ctxunspecified", "Not stated in the sentence")]),
        ("Role (vs combined model)", [("roleproposed", "Proposed model"), ("rolecomparator", "Comparator")]),
        ("Method (vs other machine learning)", [("methoddeep_learning", "Deep learning"), ("methodradiomics", "Radiomics"), ("methodnone", "No method term")]),
        ("Clinical area (vs abdominal)" if "areaabdominal" not in set(s7.term) else "Clinical area (vs other)", [(t, nice[t[4:]]) for t in sorted(set(s7.term)) if t.startswith("area")]),
        ("Imaging modality (vs CT)", [(t, nice.get(t[8:], t[8:])) for t in sorted(set(s7.term)) if t.startswith("modality")]),
        ("Region of the first author (vs East Asia)", [("regionEurope", "Europe"), ("regionNorth America", "North America"), ("regionOther", "Other"), ("regionUnknown", "Unknown")]),
        ("Publication period (vs 2012–2017)", [(f"period{p}", p.replace("-", DASH)) for p in ("2018-2020", "2021-2023", "2024-2026")]),
        ("Other", [("radiology_journalTRUE", "Radiology journal"), ("reports_ciTRUE", "Abstract mentions a CI"), ("logn", "No. of patients (per 10-fold increase)")])]
rows = []
for title, terms in secs:
    rows.append([title, "", "", "", "", "", ""])
    for t, lab in terms:
        r = ["   " + lab]
        for m in (M1, M2):
            x = N["s7"].get(f"{m}|{t}"); r += [f2(x[0]), ci2(x[1], x[2]), pval(x[3])] if x else ["NA", "NA", "NA"]
        rows.append(r)
T["S_logit"] = rows

# citations
sd = {int(r["above"]): r for r in N["s8_desc"]}
T["S_cit"] = [[lab, n_(sd[k]["abstracts"]), f"{sd[k]['median_citations']:g}", f"{f2(sd[k]['median_rcr'])} ({f2(sd[k]['q1_rcr'])}{DASH}{f2(sd[k]['q3_rcr'])})"]
              for k, lab in ((0, "Highest AUC in the bin just below a threshold"), (1, "Highest AUC in the bin just above a threshold"))]

# ---- write ----------------------------------------------------------------------------------
HEAD = {"T1": ["Characteristic", "Imaging AI", "Imaging without AI (control)"],
        "T2": ["Threshold", "Excess ratio", "95% CI", "Deficit ratio", "95% CI"]}
names = {"T1": "Table1_corpus_characteristics", "T2": "Table2_excess_deficit_ratios", "S_search": "TableS1_search_strategy", "S_validation": "TableS2_validation_rounds",
         "S_sim": "TableS3_simulation", "S_error": "TableS5_extraction_error_by_bin", "S_caliper": "TableS6_caliper", "S_period": "TableS7_period_role",
         "S_sens": "TableS8_sensitivity", "S_dec": "TableS9_excess_by_decimals", "S_onedec": "TableS10_one_decimal_values",
         "S_quant": "TableS11_quantile_regression", "S_logit": "TableS12_logistic_model", "S_cit": "TableS13_citations",
         "S_scan": "TableS14_threshold_scan", "S_scan_full": "TableS15_threshold_scan_all_cut_points", "S_disp": "TableS16_expected_minus_observed",
         "S_round": "TableS17_rounding_upper_half", "S_half": "TableS18_counts_half_bins"}
for old in TAB.glob("Table*.csv"): old.unlink()
for k, name in names.items():
    pd.DataFrame([[c.strip() if i else c for i, c in enumerate(r)] for r in T[k]], columns=HEAD.get(k)).to_csv(TAB / f"{name}.csv", index=False, header=k in HEAD, encoding="utf-8-sig")

def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating, float)): return None if np.isnan(o) else float(o)
    if isinstance(o, np.bool_): return bool(o)
    return o
json.dump(clean({"num": N, "tables": T}), open(RES / "results.json", "w"), indent=1, ensure_ascii=False)
print("figures:", len(list(FIG.glob("*.png"))), "| tables:", len(names), "| results.json written")
