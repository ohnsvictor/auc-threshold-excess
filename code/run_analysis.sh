#!/bin/sh
# Full analysis, in order. Usage: sh run_analysis.sh sim|real
# "real" is refused until Dados/OSF_REGISTRATION.txt exists (see R/functions.R).
set -e
MODE=${1:-sim}
RS=${RSCRIPT:-Rscript}; PY=${PYTHON:-python3}
cd "$(dirname "$0")"
if [ "$MODE" = "sim" ]; then $RS R/sim_data.R 1; else $PY 08_analysis_set.py; fi
$RS R/09_table1.R "$MODE"
$RS R/10_primary.R "$MODE"
$RS R/11_secondary.R "$MODE"
$RS R/12_sensitivity.R "$MODE"
$PY 20_figures.py "$MODE"
$PY 21_results_workbook.py "$MODE"
