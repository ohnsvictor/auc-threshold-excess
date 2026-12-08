"""Build the public repository folder (Repositorio/) from the working folders.

No abstract text, title or sentence is exported: PubMed abstracts are publisher
copyright, so samples are released as PMIDs and can be re-fetched with 01_download.py.
The corpus-wide extracted AUC values (aucs_*.parquet) are NOT exported here: they are
released only after the protocol is publicly deposited (flag --with-values).
"""
import sys, re, json, shutil, hashlib, glob, os
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "Repositorio"
SCR = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else None
WITH_VALUES = "--with-values" in sys.argv
TEXT_COLS = {"abstract", "title", "sentence"}

for sub in ["code", "prompts", "data", "results", "docs"]:
    if (OUT / sub).exists():
        shutil.rmtree(OUT / sub)
    (OUT / sub).mkdir(parents=True)

# code
for f in sorted((ROOT / "Analise").glob("*.py")):
    txt = f.read_text()
    if not f.name.startswith("aucx"):          # frozen extractors stay byte-identical
        txt = re.sub(r'"/private/tmp/[^"]*/(\w+)/out"', r'"llm_out/\1"', txt)
    (OUT / "code" / f.name).write_text(txt)
shutil.copy(ROOT / "Dados" / "extractor_hashes.txt", OUT / "code")
shutil.copytree(ROOT / "Analise" / "R", OUT / "code" / "R")
shutil.copy(ROOT / "Analise" / "run_analysis.sh", OUT / "code")

# prompts (fixed text; only file paths differed between batches)
if SCR:
    def norm(p):
        t = Path(p).read_text()
        t = re.sub(r"/private/tmp\S*/in/\S+?\.jsonl", "<INPUT_FILE>", t)
        t = re.sub(r"/private/tmp\S*/out/\S+?\.json", "<OUTPUT_FILE>", t)
        return re.sub(r"\(\d+ lines", "(N lines", t)
    (OUT / "prompts" / "reader_prompt.txt").write_text(norm(SCR / "reader_prompt_r1.txt"))
    (OUT / "prompts" / "adjudicator_prompt.txt").write_text(norm(SCR / "adjud_prompt_r1.txt"))

# data tables, text columns removed
def export(name, dest):
    p = ROOT / "Dados" / f"{name}.parquet"
    if not p.exists():
        return
    d = pd.read_parquet(p)
    d = d[[c for c in d.columns if c not in TEXT_COLS]]
    (OUT / "data" / dest).mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT / "data" / dest / f"{name}.csv", index=False)

rounds = ["", "_r2", "_r3", "_r4", "_r5"]
for s in ["dev_sample", "dev2_sample", "dev3_sample", "dev4_sample", "dev5_sample",
          "validation_sample", "validation2_sample", "validation3_sample",
          "validation4_sample", "validation5_sample"]:
    export(s, "samples")
for r in rounds:
    export(f"compare_long{r}", "comparison")
    export(f"reference_standard{r}", "reference_standard")
    export(f"adjudication_key_values{r}", "adjudication_keys")
    export(f"adjudication_key_context{r}", "adjudication_keys")
    export(f"audit_key{r}", "adjudication_keys")

# corpus = PMIDs + eligibility flag (no values)
for c in ["ai", "ctrl"]:
    d = pd.read_parquet(ROOT / "Dados" / f"recs_{c}.parquet", columns=["pmid", "year", "excl"])
    (OUT / "data" / "corpus").mkdir(exist_ok=True)
    d.to_csv(OUT / "data" / "corpus" / f"pmids_{c}.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    if WITH_VALUES:
        v = pd.read_parquet(ROOT / "Dados" / f"aucs_{c}.parquet")
        v[[k for k in v.columns if k not in TEXT_COLS]].to_csv(
            OUT / "data" / "corpus" / f"auc_values_{c}.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})

# LLM reads and adjudications (JSON written by the blinded agents, unchanged)
for d in sorted((ROOT / "Dados").glob("llm_*")):
    shutil.copytree(d, OUT / "data" / "llm" / d.name)

# human audit workbooks without the abstract text
for f in sorted((ROOT / "Validacao").glob("Audit_Adjudication*.xlsx")):
    try:
        d = pd.read_excel(f, sheet_name="Audit")
    except Exception:
        d = pd.read_excel(f, sheet_name=-1)
    d = d[[c for c in d.columns if str(c).lower() not in TEXT_COLS]]
    (OUT / "data" / "audit").mkdir(exist_ok=True)
    d.to_csv(OUT / "data" / "audit" / (f.stem + ".csv"), index=False)

for f in (ROOT / "Resultados").glob("validation_metrics*.json"):
    shutil.copy(f, OUT / "results")
if (ROOT / "Resultados" / "sim" / "power_summary.csv").exists():      # simulation only, no real values
    (OUT / "results" / "simulation").mkdir()
    for n in ["power_summary.csv", "power_replicates.csv"]:
        shutil.copy(ROOT / "Resultados" / "sim" / n, OUT / "results" / "simulation")
if WITH_VALUES and (ROOT / "Resultados" / "final").exists():
    shutil.copytree(ROOT / "Resultados" / "final", OUT / "results" / "final",
                    ignore=shutil.ignore_patterns("S5_points.csv", "*.rds"))
    shutil.copy(ROOT / "Resultados" / "flow_counts.json", OUT / "results" / "final")
    shutil.copy(ROOT / "Dados" / "PROTOCOL_DEPOSIT.txt", OUT / "docs")
shutil.copy(ROOT / "Protocol_AUC.md", OUT / "docs")

# manifest with hashes
lines = []
for f in sorted(OUT.rglob("*")):
    if f.is_file() and ".git" not in f.parts and f.name != "MANIFEST.sha256":
        lines.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(OUT)}")
(OUT / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
print(len(lines), "files")
