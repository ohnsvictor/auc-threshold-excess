"""Build the analysis files read by the R scripts (Dados/analysis/values_<corpus>.csv.gz).

One row per extracted value of eligible abstracts, with the record covariates attached.
The script writes files and flow counts only: it prints no distribution of AUC values.
"""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "Dados"; OUT = D / "analysis"; OUT.mkdir(exist_ok=True)
flow = {}
ic = pd.read_parquet(D / "icite.parquet") if (D / "icite.parquet").exists() else pd.DataFrame(columns=["pmid", "citation_count", "rcr"])

for c in ("ai", "ctrl"):
    recs = pd.read_parquet(D / f"recs_{c}.parquet")
    vals = pd.read_parquet(D / f"aucs_{c}.parquet").drop(columns=["sentence", "raw"])
    cov = pd.read_parquet(D / f"covars_{c}.parquet")
    elig = recs[recs.excl == ""]
    d = vals.merge(elig[["pmid", "year", "journal", "area", "modality", "method", "n_patients", "n_images", "reports_ci",
                         "retracted", "mass_retraction_journal"]], on="pmid", how="inner")
    d = d.merge(cov[["pmid", "region", "radiology_journal"]], on="pmid", how="left").merge(ic, on="pmid", how="left")
    d["corpus"] = c
    roc = d.metric == "roc"; dec = d.decimals >= 2; d["value"] = d.value.round(6)                      # removes floating-point noise from percentages (99.9% -> 0.999)
    rng = (d.value >= 0.50) & (d.value <= 0.999)
    final = d[roc & dec & rng]
    flow[c] = {
        "records_retrieved": int(len(recs)),
        "excluded_review_or_case_report": int((recs.excl == "review_or_case_report").sum()),
        "excluded_no_auc_value": int((recs.excl == "no_auc_value").sum()),
        "eligible_abstracts": int(len(elig)),
        "values_extracted": int(len(d)),
        "excluded_c_statistic": int((~roc).sum()),
        "excluded_fewer_than_2_decimals": int((roc & ~dec).sum()),
        "excluded_outside_0.50_0.999": int((roc & dec & ~rng).sum()),
        "values_analysed": int(len(final)),
        "abstracts_analysed": int(final.pmid.nunique()),
    }
    d.to_csv(OUT / f"values_{c}.csv.gz", index=False)
json.dump(flow, open(ROOT / "Resultados" / "flow_counts.json", "w"), indent=1)
print("written:", {c: flow[c]["values_extracted"] for c in flow})
