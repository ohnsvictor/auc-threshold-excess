"""Score the rule-based extractor (A) and the blinded LLM read (B) against the adjudicated reference standard,
and draw the random audit sample for the human audit of the LLM adjudication.

Reference standard per abstract = values found by both methods + discrepant values adjudicated 'yes'.
Context reference = agreed context, or adjudicated context where A and B disagreed.
Imaging-AI estimates are weighted by the inverse sampling fraction of each stratum (period x external terms);
unweighted estimates are also given. CIs: cluster bootstrap over abstracts (2,000 replicates).

Outputs: Dados/reference_standard{_r2}.parquet, Resultados/validation_metrics{_r2}.json, Validacao/Audit_Adjudication{_r2}.xlsx
usage: python 06_score.py <adjudication_dir> [round]
"""
import os, sys, json, glob, importlib.util
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

HERE = os.path.dirname(os.path.abspath(__file__))
DADOS, VAL, RES = (os.path.join(HERE, "..", d) for d in ("Dados", "Validacao", "Resultados"))
os.makedirs(RES, exist_ok=True)
ADJ_DIR = sys.argv[1] if len(sys.argv) > 1 else "llm_out/adjud"
ROUND = int(sys.argv[2]) if len(sys.argv) > 2 else 1
SUF = "" if ROUND == 1 else f"_r{ROUND}"
SAMPLE = "validation_sample.parquet" if ROUND == 1 else f"validation{ROUND}_sample.parquet"
# records already used in earlier samples are not part of the population a validation sample represents
PRIOR = {1: ["dev_sample.parquet"],
         2: ["dev_sample.parquet", "validation_sample.parquet", "dev2_sample.parquet"],
         3: ["dev_sample.parquet", "validation_sample.parquet", "dev2_sample.parquet", "validation2_sample.parquet", "dev3_sample.parquet"],
         4: ["dev_sample.parquet", "validation_sample.parquet", "dev2_sample.parquet", "validation2_sample.parquet", "dev3_sample.parquet",
             "validation3_sample.parquet", "dev4_sample.parquet"],
         5: ["dev_sample.parquet", "validation_sample.parquet", "dev2_sample.parquet", "validation2_sample.parquet", "dev3_sample.parquet",
             "validation3_sample.parquet", "dev4_sample.parquet", "validation4_sample.parquet", "dev5_sample.parquet"]}[ROUND]
AUDIT_SEED = {1: 2030, 2: 2034, 3: 2039, 4: 2044, 5: 2049}[ROUND]


def strata_weights(val):
    spec = importlib.util.spec_from_file_location("s", os.path.join(HERE, "04_samples.py"))
    s = importlib.util.module_from_spec(spec); spec.loader.exec_module(s)
    ai = s.eligible("ai")
    used = set().union(*[set(pd.read_parquet(os.path.join(DADOS, f)).pmid) for f in PRIOR])
    pop = ai[~ai.pmid.isin(used)].groupby(["period", "ext_terms"]).size()
    smp = val[val.corpus == "ai"].groupby(["period", "ext_terms"]).size()
    w = (pop / smp).dropna().rename("w").reset_index()
    return w


def main():
    val = pd.read_parquet(os.path.join(DADOS, SAMPLE))
    C = pd.read_parquet(os.path.join(DADOS, f"compare_long{SUF}.parquet"))
    kv = pd.read_parquet(os.path.join(DADOS, f"adjudication_key_values{SUF}.parquet"))
    kc = pd.read_parquet(os.path.join(DADOS, f"adjudication_key_context{SUF}.parquet"))
    adj = []
    for fn in sorted(glob.glob(os.path.join(ADJ_DIR, "adj_*.json"))):
        adj += json.load(open(fn))
    adj = pd.DataFrame(adj).set_index("row_id")
    assert set(kv.row_id) | set(kc.row_id) <= set(adj.index), "adjudication incomplete"

    # ---- attach decisions to compare rows (same ordering as in 05_compare) ----
    disc = C[C.status != "agreed"].copy()
    disc["value_shown"] = disc.raw_a.fillna(disc.raw_b)
    disc = disc.sort_values(["abstract_id", "value"]).reset_index(drop=True)
    disc["row_id"] = [f"D{i+1:03d}" for i in range(len(disc))]
    assert (disc[["row_id", "abstract_id"]].values == kv[["row_id", "abstract_id"]].values).all()
    disc["is_auc"] = disc.row_id.map(adj.is_auc).eq("yes")
    disc["ctx_ref"] = disc.row_id.map(adj.context)
    agr = C[C.status == "agreed"].copy()
    kc2 = kc.set_index(["abstract_id", "value", "ctx_a", "ctx_b"]).row_id
    agr["ctx_ref"] = agr.ctx_a.where(agr.ctx_a == agr.ctx_b)
    for i, r in agr[agr.ctx_a != agr.ctx_b].iterrows():
        rid = kc[(kc.abstract_id == r.abstract_id) & (kc.value == r.value) & (kc.ctx_a == r.ctx_a) & (kc.ctx_b == r.ctx_b)].row_id
        agr.at[i, "ctx_ref"] = adj.loc[rid.iloc[0], "context"]
    agr["is_auc"] = True
    ref = pd.concat([agr, disc[disc.is_auc]], ignore_index=True)
    ref.to_parquet(os.path.join(DADOS, f"reference_standard{SUF}.parquet"), index=False)

    # ---- per-abstract counts ----
    allrows = pd.concat([agr, disc], ignore_index=True)
    allrows["in_analysis_range"] = allrows.value.between(0.5, 0.9999)
    W = strata_weights(val)
    meta = val[["abstract_id", "corpus", "period", "ext_terms"]].merge(W, on=["period", "ext_terms"], how="left").fillna({"w": 1.0})

    def counts(df):
        g = pd.DataFrame({
            "tpA": (df.status.eq("agreed") | (df.status.eq("rule_only") & df.is_auc)),
            "fpA": df.status.eq("rule_only") & ~df.is_auc,
            "fnA": df.status.eq("llm_only") & df.is_auc,
            "tpB": (df.status.eq("agreed") | (df.status.eq("llm_only") & df.is_auc)),
            "fpB": df.status.eq("llm_only") & ~df.is_auc,
            "fnB": df.status.eq("rule_only") & df.is_auc,
            "abstract_id": df.abstract_id}).groupby("abstract_id").sum()
        return meta.set_index("abstract_id").join(g).fillna(0)

    def metrics(T, weighted):
        w = T.w if weighted else 1.0
        s = lambda c: float((T[c] * w).sum())
        out = {}
        for m in ("A", "B"):
            tp, fp, fn = s("tp" + m), s("fp" + m), s("fn" + m)
            out[m] = {"precision": tp / (tp + fp) if tp + fp else None, "recall": tp / (tp + fn) if tp + fn else None}
        return out

    def boot(T, weighted, n=2000, seed=2029):
        rng = np.random.default_rng(seed)
        res = {k: [] for k in ("A_precision", "A_recall", "B_precision", "B_recall")}
        idx = np.arange(len(T))
        for _ in range(n):
            m = metrics(T.iloc[rng.choice(idx, len(idx))], weighted)
            for k in res:
                a, b = k.split("_"); res[k].append(m[a][b])
        return {k: [round(float(np.nanpercentile(v, 2.5)), 4), round(float(np.nanpercentile(v, 97.5)), 4)] for k, v in res.items()}

    out = {"counts": {}, "metrics": {}}
    for scope, df in (("all_values", allrows), ("analysis_range_0.50-0.999", allrows[allrows.in_analysis_range])):
        for corp in ("ai", "ctrl"):
            T = counts(df[df.corpus == corp]); T = T[T.corpus == corp]
            for weighted in ((True, False) if corp == "ai" else (False,)):
                key = f"{scope}|{corp}|{'weighted' if weighted else 'unweighted'}"
                m = metrics(T, weighted); ci = boot(T, weighted)
                out["metrics"][key] = {f"{a}_{b}": [round(m[a][b], 4), ci[f'{a}_{b}']] for a in ("A", "B") for b in ("precision", "recall")}
            out["counts"][f"{scope}|{corp}"] = {k: int(T[k].sum()) for k in ("tpA", "fpA", "fnA", "tpB", "fpB", "fnB")}

    # ---- context accuracy of A (values in the reference standard that A found) ----
    from sklearn.metrics import cohen_kappa_score
    ra = ref[ref.status.isin(["agreed", "rule_only"]) & ref.ctx_ref.notna()]
    for corp in ("ai", "ctrl"):
        x = ra[ra.corpus == corp]
        out["metrics"][f"context|{corp}"] = {"n": int(len(x)), "accuracy_A": round(float((x.ctx_a == x.ctx_ref).mean()), 4),
                                             "kappa_A": round(float(cohen_kappa_score(x.ctx_a, x.ctx_ref)), 4),
                                             "confusion_A": pd.crosstab(x.ctx_a, x.ctx_ref).to_dict()}
        if "ctx_src_a" in x:
            src = x.ctx_src_a.fillna("sentence")
            out["metrics"][f"context|{corp}|by_source"] = {k: {"n": int((src == k).sum()),
                                                              "accuracy_A": round(float((x.ctx_a[src == k] == x.ctx_ref[src == k]).mean()), 4)}
                                                          for k in ("sentence", "abstract") if (src == k).any()}
            sent_only = x.ctx_a.where(src == "sentence", "unspecified")      # abstract-inferred context set to unspecified
            out["metrics"][f"context|{corp}|sentence_only"] = {"accuracy_A": round(float((sent_only == x.ctx_ref).mean()), 4),
                                                               "kappa_A": round(float(cohen_kappa_score(sent_only, x.ctx_ref)), 4)}
    rb = ref[ref.status.isin(["agreed", "llm_only"]) & ref.ctx_ref.notna()]
    out["metrics"]["context|ai|B"] = {"accuracy_B": round(float((rb[rb.corpus == "ai"].ctx_b == rb[rb.corpus == "ai"].ctx_ref).mean()), 4)}
    json.dump(out, open(os.path.join(RES, f"validation_metrics{SUF}.json"), "w"), indent=1)
    print(json.dumps(out["metrics"], indent=1, default=str)[:4000])

    # ---- audit sample: 25 value decisions + 25 context decisions, random; adjudicator's answers hidden ----
    rng = np.random.default_rng(AUDIT_SEED)
    av = kv.iloc[rng.choice(len(kv), 25, replace=False)].assign(task="is_auc")
    ac = kc.iloc[rng.choice(len(kc), 25, replace=False)].assign(task="context")
    aud = pd.concat([av, ac]).sample(frac=1, random_state=AUDIT_SEED).reset_index(drop=True)
    sent = pd.concat([disc.set_index("row_id").sentence, agr.assign(row_id=None).set_index("row_id").sentence])
    vs = val.set_index("abstract_id")
    wb = Workbook(); ws = wb.active; ws.title = "Instructions"
    for i, t in enumerate([
        "Audit of the automated adjudication - 50 random decisions", "",
        "For each row read the sentence (full abstract in column F) and answer independently.",
        "is_auc rows: is this value reported as an AUC / C-index point estimate (not a CI bound, SD, difference, P value, other metric, threshold)?",
        "   If the same value appears more than once, the question is whether there is an occurrence not already counted (column 'already_counted').",
        "   If yes, choose its context.",
        "context rows: the value is an AUC; choose its validation context.",
        "training = training/derivation; internal = internal validation, validation/test set, cross-validation, random split of the same source;",
        "external = other institution/dataset, temporal or prospective validation; unspecified = cannot tell from the abstract."], 1):
        ws.cell(i, 1, t).font = Font(name="Arial", bold=(i == 1), size=10)
    ws.column_dimensions["A"].width = 140
    s = wb.create_sheet("Audit")
    s.append(["audit_id", "task", "abstract_id", "value", "already_counted", "abstract", "is_auc", "context", "comment"])
    for c in s[1]:
        c.font = Font(name="Arial", bold=True); c.fill = PatternFill("solid", fgColor="D9D9D9")
    acc = C[C.status == "agreed"].groupby(["abstract_id", "value"]).size().to_dict()
    for i, r in aud.iterrows():
        already = int(acc.get((r.abstract_id, r.value), 0)) if r.task == "is_auc" else None
        s.append([f"A{i+1:02d}", r.task, r.abstract_id, r.value, already, vs.loc[r.abstract_id, "title"] + "\n\n" + vs.loc[r.abstract_id, "abstract"]])
    for col, w in zip("ABCDEFGHI", (8, 9, 11, 8, 10, 120, 8, 13, 30)):
        s.column_dimensions[col].width = w
    for row in s.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top"); c.font = Font(name="Arial", size=10)
    for col, opts in (("G", "yes,no"), ("H", "training,internal,external,unspecified")):
        dv = DataValidation(type="list", formula1=f'"{opts}"', allow_blank=True); s.add_data_validation(dv); dv.add(f"{col}2:{col}51")
    s.freeze_panes = "A2"
    wb.save(os.path.join(VAL, f"Audit_Adjudication{SUF}.xlsx"))
    aud[["task", "row_id", "abstract_id", "value"]].assign(audit_id=[f"A{i+1:02d}" for i in range(len(aud))]).to_parquet(
        os.path.join(DADOS, f"audit_key{SUF}.parquet"), index=False)
    print("audit workbook: 50 rows")


if __name__ == "__main__":
    main()
