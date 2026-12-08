"""Compare rule-based extraction (A) with the independent blinded LLM extraction (B) on the
validation sample, and build the adjudication workbook (discrepancies only).

Matching is done per abstract on numeric value (percentages converted to proportions), as multisets:
a value reported twice must be found twice. Values found by both are 'agreed'. Values found by only one
method go to the adjudicator, who decides whether each is an AUC point estimate (reference standard).
For agreed values whose validation context differs between A and B, the adjudicator decides the context.

Outputs: Validacao/Adjudication_AUC{_r2}.xlsx, Dados/compare_long{_r2}.parquet
usage: python 05_compare.py <llm_dir> [round]   (round k: frozen extractor vk on validation sample k)
"""
import os, sys, json, glob, re
from collections import Counter
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib
ROUND = int(sys.argv[2]) if len(sys.argv) > 2 else 1
_x = importlib.import_module(f"aucx_v{ROUND}_round{ROUND}")      # frozen extractor of this round
extract, normalise = _x.extract, _x.normalise
SUF = "" if ROUND == 1 else f"_r{ROUND}"
SAMPLE = "validation_sample.parquet" if ROUND == 1 else f"validation{ROUND}_sample.parquet"
SHUFFLE_SEED = {1: 2028, 2: 2033, 3: 2038, 4: 2043, 5: 2048}[ROUND]

DADOS = os.path.join(HERE, "..", "Dados")
VAL = os.path.join(HERE, "..", "Validacao")
LLM_DIR = sys.argv[1] if len(sys.argv) > 1 else "llm_out/llm_read"


def to_num(raw):
    raw = str(raw).strip().replace("·", ".").replace(",", ".")
    pct = raw.endswith("%")
    x = raw.rstrip("%").strip()
    try:
        v = float("0" + x if x.startswith(".") else x)
    except ValueError:
        return None
    if pct or 1 < v <= 100:      # '83.27' on a 0-100 scale, or range end written without '%'
        v = v / 100
    return round(v, 4)


def locate(text, raw):
    """Sentence of the abstract containing the value as written (for the adjudicator)."""
    t = normalise(text)
    core = str(raw).rstrip("%").strip()
    for s in re.split(r"(?<=[.;!?])\s+(?=[A-Z(\[])", t):
        if re.search(r"(?<![\d.])" + re.escape(core) + r"(?!\d)", s):
            return s
    return ""


def main():
    val = pd.read_parquet(os.path.join(DADOS, SAMPLE)).set_index("abstract_id")
    B = []
    for fn in sorted(glob.glob(os.path.join(LLM_DIR, "batch_*.json"))):
        B += json.load(open(fn))
    B = pd.DataFrame(B)
    assert set(B.abstract_id) == set(val.index), "LLM output does not cover all validation abstracts"
    rows = []
    for aid, r in val.iterrows():
        a = [dict(raw=d["raw"], v=round(d["value"], 4), ctx=d["context"], role=d["role"], sent=d["sentence"],
                  src=d.get("context_source", "sentence")) for d in extract(r.abstract)]
        b = [dict(raw=x["value_as_written"], v=to_num(x["value_as_written"]), ctx=x.get("context") or "unspecified",
                  role=x.get("role"), metric=x.get("metric"), notes=x.get("notes") or "")
             for x in B[B.abstract_id == aid].to_dict("records") if str(x["value_as_written"]).upper() != "NONE"]
        b = [x for x in b if x["v"] is not None]
        ca, cb = Counter(x["v"] for x in a), Counter(x["v"] for x in b)
        used_a, used_b = Counter(), Counter()
        for x in a:
            v = x["v"]
            if used_a[v] < cb[v]:
                # pair with the k-th occurrence in B for context comparison
                k = used_a[v]; used_a[v] += 1
                bx = [y for y in b if y["v"] == v][k]
                rows.append(dict(abstract_id=aid, pmid=r.pmid, corpus=r.corpus, value=v, raw_a=x["raw"], raw_b=bx["raw"],
                                 status="agreed", ctx_a=x["ctx"], ctx_b=bx["ctx"], role_a=x["role"], role_b=bx["role"], sentence=x["sent"], ctx_src_a=x["src"]))
            else:
                rows.append(dict(abstract_id=aid, pmid=r.pmid, corpus=r.corpus, value=v, raw_a=x["raw"], raw_b=None,
                                 status="rule_only", ctx_a=x["ctx"], ctx_b=None, role_a=x["role"], role_b=None, sentence=x["sent"], ctx_src_a=x["src"]))
        for y in b:
            v = y["v"]
            used_b[v] += 1
            if used_b[v] > ca[v]:
                rows.append(dict(abstract_id=aid, pmid=r.pmid, corpus=r.corpus, value=v, raw_a=None, raw_b=y["raw"],
                                 status="llm_only", ctx_a=None, ctx_b=y["ctx"], role_a=None, role_b=y["role"],
                                 sentence=locate(r.title + ". " + r.abstract, y["raw"]), notes=y["notes"]))
    C = pd.DataFrame(rows)
    C.to_parquet(os.path.join(DADOS, f"compare_long{SUF}.parquet"), index=False)

    # ---------- adjudication workbook ----------
    disc = C[C.status != "agreed"].copy()
    ctxd = C[(C.status == "agreed") & (C.ctx_a != C.ctx_b)].copy()
    wb = Workbook()
    ws = wb.active; ws.title = "Instructions"
    lines = [
        "AUC extraction - adjudication of discrepancies",
        "",
        "Two independent methods extracted AUC values from 400 abstracts: a rule-based algorithm and a blinded LLM read.",
        "Values found by both are already accepted. You only see the disagreements. You do not see which method found each value.",
        "",
        "Sheet 'Values': for each row, read the sentence (full abstract in sheet 'Abstracts') and answer in column 'is_auc':",
        "  yes = it is an AUC / C-index POINT ESTIMATE reported in the abstract (including range endpoints, values before/after 'improved from ... to ...')",
        "  no  = it is not (CI bound, SD, P value, AUC difference, other metric, threshold, pharmacokinetic AUC, typo...)",
        "  If 'yes', also choose its context (training / internal / external / unspecified).",
        "Sheet 'Context': values both methods agree are AUCs, but they disagree on the validation context. Choose the correct context.",
        "  training = training/derivation; internal = internal validation, validation/test set, cross-validation, same-source hold-out;",
        "  external = external/independent/other institution, temporal or prospective validation; unspecified = not stated.",
        "Use the 'comment' column for anything unclear.",
    ]
    for i, t in enumerate(lines, 1):
        ws.cell(i, 1, t).font = Font(name="Arial", bold=(i == 1), size=10)
    ws.column_dimensions["A"].width = 150

    def sheet(name, df, cols, heads, dvs):
        s = wb.create_sheet(name)
        s.append(heads)
        for c in s[1]:
            c.font = Font(name="Arial", bold=True); c.fill = PatternFill("solid", fgColor="D9D9D9")
        for r in df[cols].itertuples(index=False):
            s.append(list(r) + [None] * (len(heads) - len(cols)))
        for row in s.iter_rows(min_row=2):
            for c in row:
                c.font = Font(name="Arial", size=10); c.alignment = Alignment(wrap_text=True, vertical="top")
        for col, opts in dvs:
            dv = DataValidation(type="list", formula1=f'"{opts}"', allow_blank=True); s.add_data_validation(dv)
            dv.add(f"{col}2:{col}{len(df) + 1}")
        s.freeze_panes = "A2"
        return s

    disc["value_shown"] = disc.raw_a.fillna(disc.raw_b)
    disc = disc.sort_values(["abstract_id", "value"]).reset_index(drop=True)
    disc.insert(0, "row_id", [f"D{i+1:03d}" for i in range(len(disc))])
    s1 = sheet("Values", disc, ["row_id", "abstract_id", "value_shown", "sentence"],
               ["row_id", "abstract_id", "value", "sentence", "is_auc", "context", "comment"],
               [("E", "yes,no"), ("F", "training,internal,external,unspecified")])
    for col, w in zip("ABCDEFG", (8, 11, 9, 110, 8, 13, 30)):
        s1.column_dimensions[col].width = w
    # random order: if only the first k rows are adjudicated, they are a random sample of context disagreements
    ctxd = ctxd.sample(frac=1, random_state=SHUFFLE_SEED).reset_index(drop=True)
    ctxd.insert(0, "row_id", [f"C{i+1:03d}" for i in range(len(ctxd))])
    s2 = sheet("Context", ctxd, ["row_id", "abstract_id", "raw_a", "sentence"],
               ["row_id", "abstract_id", "value", "sentence", "context", "comment"],
               [("E", "training,internal,external,unspecified")])
    for col, w in zip("ABCDEF", (8, 11, 9, 110, 13, 30)):
        s2.column_dimensions[col].width = w
    ids = sorted(set(disc.abstract_id) | set(ctxd.abstract_id))
    s3 = wb.create_sheet("Abstracts")
    s3.append(["abstract_id", "pmid", "title", "abstract"])
    for i in ids:
        s3.append([i, val.loc[i, "pmid"], val.loc[i, "title"], val.loc[i, "abstract"]])
    for col, w in zip("ABCD", (11, 11, 45, 140)):
        s3.column_dimensions[col].width = w
    for row in s3.iter_rows():
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top"); c.font = Font(name="Arial", size=10)
    # keys for scoring (hidden from adjudicator's view: stored separately)
    disc[["row_id", "abstract_id", "value", "status"]].to_parquet(os.path.join(DADOS, f"adjudication_key_values{SUF}.parquet"), index=False)
    ctxd[["row_id", "abstract_id", "value", "ctx_a", "ctx_b"]].to_parquet(os.path.join(DADOS, f"adjudication_key_context{SUF}.parquet"), index=False)
    wb.save(os.path.join(VAL, f"Adjudication_AUC{SUF}.xlsx"))

    # ---------- summary (agreement only; no AUC distribution) ----------
    for corp in ("ai", "ctrl"):
        c = C[C.corpus == corp]
        n_ag, n_a, n_b = (c.status == "agreed").sum(), (c.status == "rule_only").sum(), (c.status == "llm_only").sum()
        print(f"{corp}: agreed {n_ag} | rule-only {n_a} | LLM-only {n_b} | "
              f"abstracts with any discrepancy {c[c.status != 'agreed'].abstract_id.nunique()} / {val[val.corpus == corp].shape[0]}")
    ag = C[C.status == "agreed"]
    print("context agreement on agreed values:", round((ag.ctx_a == ag.ctx_b).mean(), 3), f"({(ag.ctx_a != ag.ctx_b).sum()} to adjudicate)")
    print("rows to adjudicate: values", len(disc), "| context", len(ctxd), "| abstracts involved", len(ids))


if __name__ == "__main__":
    main()
