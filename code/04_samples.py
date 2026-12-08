"""Draw the development sample (rule building) and the validation sample (double human extraction).

Development: 200 eligible AI-corpus records, seed 2026.
Validation: 300 AI-corpus records (seed 2027, stratified by period x external-validation terms)
            + 100 control-corpus records (seed 2027, stratified by period); disjoint from development.
Eligible = has abstract and is not a review/guideline/case report (records where the rules found no
value are kept, so that recall can be measured).
Writes Dados/dev_sample.parquet, Dados/validation_sample.parquet and two blinded reviewer workbooks.
"""
import os, re
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

HERE = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(HERE, "..", "Dados")
VAL = os.path.join(HERE, "..", "Validacao")
os.makedirs(VAL, exist_ok=True)
EXT = re.compile(r"external|independent (?:test|validation|cohort)", re.I)


def period(y):
    return "2012-2017" if y <= 2017 else "2018-2020" if y <= 2020 else "2021-2023" if y <= 2023 else "2024-2026"


def eligible(corpus):
    rec = pd.read_parquet(os.path.join(DADOS, f"records_{corpus}.parquet"))
    flag = pd.read_parquet(os.path.join(DADOS, f"recs_{corpus}.parquet"))[["pmid", "excl"]]
    rec = rec.merge(flag, on="pmid")
    rec = rec[~rec.excl.isin(["no_abstract", "review_or_case_report"])].copy()
    rec["period"] = rec.year.map(period)
    rec["ext_terms"] = rec.abstract.str.contains(EXT)
    rec["corpus"] = corpus
    return rec


def strat_sample(df, n, by, seed):
    rng = np.random.default_rng(seed)
    groups = df.groupby(by)
    k = len(groups)
    base = n // k
    out = []
    for i, (_, g) in enumerate(groups):
        take = min(len(g), base + (1 if i < n - base * k else 0))
        out.append(g.iloc[rng.choice(len(g), take, replace=False)])
    return pd.concat(out)


def workbook(sample, path, reviewer):
    wb = Workbook()
    ws = wb.active; ws.title = "Instructions"
    text = [
        f"AUC extraction - validation sample - Reviewer {reviewer}",
        "",
        "Work independently. Do not discuss abstracts with the other reviewer until both have finished.",
        "For each abstract in the sheet 'Abstracts', list EVERY AUC point estimate in the sheet 'Extraction', one row per value.",
        "Count: AUC, AUROC, ROC-AUC, area under the (ROC) curve, C-statistic, C-index. Values given as % count (write as given).",
        "Do NOT count: confidence-interval bounds, SD/SE, differences in AUC (delta, 'increased by'), P values, AUPRC/precision-recall,",
        "pharmacokinetic AUC (drug concentration), area under time-intensity/enhancement curves.",
        "Range endpoints ('AUCs ranged from 0.70 to 0.85') DO count: enter both, and write 'range' in Notes.",
        "value_as_written: copy exactly, e.g. 0.85 / .85 / 0.850 / 85.0%.",
        "metric: AUC (any ROC-based form) or C-index (C-statistic, C-index, concordance index).",
        "context: training = training/derivation/development set; internal = internal validation, validation set, test set,",
        "  cross-validation, hold-out from the same institution/dataset; external = external/independent/other-institution or",
        "  temporal/prospective validation; unspecified = not stated.",
        "role: proposed = the new model of the study (AI, radiomics, ML); comparator = radiologists/readers, clinical model,",
        "  scoring system (PI-RADS, BI-RADS...), reader without AI; combined = model + clinical / nomogram / reader WITH AI.",
        "  In control-corpus abstracts (no AI), use 'proposed' for the index test of the study.",
        "If an abstract has no AUC point estimate, add one row with value_as_written = NONE.",
    ]
    for i, t in enumerate(text, 1):
        ws.cell(i, 1, t).font = Font(name="Arial", bold=(i == 1), size=11 if i == 1 else 10)
    ws.column_dimensions["A"].width = 140
    wa = wb.create_sheet("Abstracts")
    wa.append(["abstract_id", "pmid", "year", "journal", "title", "abstract"])
    for c in wa[1]:
        c.font = Font(name="Arial", bold=True); c.fill = PatternFill("solid", fgColor="D9D9D9")
    for r in sample.itertuples():
        wa.append([r.abstract_id, r.pmid, r.year, r.journal, r.title, r.abstract])
    for col, w in zip("ABCDEF", (12, 11, 7, 22, 50, 140)):
        wa.column_dimensions[col].width = w
    for row in wa.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top"); c.font = Font(name="Arial", size=10)
    wx = wb.create_sheet("Extraction")
    wx.append(["abstract_id", "value_as_written", "metric", "context", "role", "notes"])
    for c in wx[1]:
        c.font = Font(name="Arial", bold=True); c.fill = PatternFill("solid", fgColor="D9D9D9")
    for col, w in zip("ABCDEF", (12, 18, 10, 14, 13, 50)):
        wx.column_dimensions[col].width = w
    for rng_, opts in (("C2:C5000", "AUC,C-index"), ("D2:D5000", "training,internal,external,unspecified"),
                       ("E2:E5000", "proposed,comparator,combined")):
        dv = DataValidation(type="list", formula1=f'"{opts}"', allow_blank=True); wx.add_data_validation(dv); dv.add(rng_)
    wx.freeze_panes = "A2"
    wb.save(path)


def main():
    ai, ctrl = eligible("ai"), eligible("ctrl")
    rng = np.random.default_rng(2026)
    dev = ai.iloc[rng.choice(len(ai), 200, replace=False)]
    dev[["pmid", "year", "journal", "title", "abstract"]].to_parquet(os.path.join(DADOS, "dev_sample.parquet"), index=False)
    pool = ai[~ai.pmid.isin(dev.pmid)]
    va = strat_sample(pool, 300, ["period", "ext_terms"], 2027)
    vc = strat_sample(ctrl, 100, ["period"], 2027)
    val = pd.concat([va, vc]).sample(frac=1, random_state=2027).reset_index(drop=True)  # mix corpora, blind order
    val["abstract_id"] = [f"V{i+1:03d}" for i in range(len(val))]
    val[["abstract_id", "pmid", "corpus", "period", "ext_terms", "year", "journal", "title", "abstract"]].to_parquet(
        os.path.join(DADOS, "validation_sample.parquet"), index=False)
    for rv in ("A", "B"):
        workbook(val, os.path.join(VAL, f"Validation_AUC_Reviewer_{rv}.xlsx"), rv)
    print("dev", len(dev), "| validation", len(val), val.groupby(["corpus", "period"]).size().to_dict())


if __name__ == "__main__":
    main()
