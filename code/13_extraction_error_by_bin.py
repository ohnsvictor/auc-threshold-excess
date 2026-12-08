"""Sensitivity analysis: are the extractor's errors concentrated in the threshold bins?

Uses validation round 5 (frozen extractor v5). For values in the analysis range, precision and
recall of the extractor are tabulated for the bins just above a threshold, just below, and elsewhere.
If errors are not concentrated at the thresholds, extraction error cannot produce the excess.
Locked until the protocol is deposited, like the R scripts.
"""
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if not (ROOT / "Dados" / "PROTOCOL_DEPOSIT.txt").exists():
    sys.exit("Locked until the protocol is publicly deposited (Dados/PROTOCOL_DEPOSIT.txt).")
c = pd.read_parquet(ROOT / "Dados" / "compare_long_r5.parquet")
ref = pd.read_parquet(ROOT / "Dados" / "reference_standard_r5.parquet")
rows = pd.concat([ref.assign(kind=ref.status.map({"agreed": "TP", "llm_only": "FN"}))[["corpus", "value", "kind"]],
                  c[c.status == "rule_only"].assign(kind="FP")[["corpus", "value", "kind"]]])
rows = rows[(rows.value >= 0.50) & (rows.value <= 0.999)]
k = (rows.value * 1000).round().astype(int) // 10
rows["bin"] = "Other bins"
rows.loc[k.isin([70, 80, 90]), "bin"] = "Just above a threshold"
rows.loc[k.isin([69, 79, 89]), "bin"] = "Just below a threshold"
t = rows.groupby(["corpus", "bin", "kind"]).size().unstack(fill_value=0).reindex(columns=["TP", "FP", "FN"], fill_value=0)
t["precision"] = t.TP / (t.TP + t.FP); t["recall"] = t.TP / (t.TP + t.FN)
out = ROOT / "Resultados" / "final"; out.mkdir(parents=True, exist_ok=True)
t.reset_index().to_csv(out / "extraction_error_by_bin.csv", index=False)
print(t.round(3))
