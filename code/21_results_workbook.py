"""Collect every result table of a run into one workbook (one sheet per table).

  python 21_results_workbook.py sim|real
"""
import sys
from pathlib import Path
import pandas as pd

mode = sys.argv[1] if len(sys.argv) > 1 else "sim"
RES = Path(__file__).resolve().parent.parent / "Resultados" / ("sim" if mode == "sim" else "final")
ORDER = ["Table1", "excess_ratios", "caliper", "n_by_group", "curves", "prop90_by_year", "S4_summary", "S4_model",
         "S5_quantile_regression", "S7_logistic", "S8_citation_model", "S8_descriptive", "sensitivity", "sensitivity_context",
         "spline_df_aic", "power_summary"]
out = RES / ("Resultados_simulados.xlsx" if mode == "sim" else "Resultados_finais.xlsx")
with pd.ExcelWriter(out) as xw:
    for name in ORDER:
        f = RES / f"{name}.csv"
        if f.exists():
            pd.read_csv(f).to_excel(xw, sheet_name=name[:31], index=False)
print("written:", out.name)
