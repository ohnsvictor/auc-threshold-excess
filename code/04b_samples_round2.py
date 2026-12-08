"""Round 2 samples (the round-1 validation did not meet the precision criterion; see OSF preregistration).

Development sample 2 (rule revision only): 200 AI-corpus records stratified by period x external-validation terms
  + 50 control records stratified by period, seed 2031, disjoint from development sample 1 and validation sample 1.
Validation sample 2: 300 AI-corpus records stratified by period x external-validation terms + 100 control records
  stratified by period, seed 2032, disjoint from all previous samples. Same design as validation sample 1.

Also writes the blinded input batches for the independent LLM read (title + abstract only; no corpus, no rule output).
Writes Dados/dev2_sample.parquet, Dados/validation2_sample.parquet and <scratch>/val2_read/in/batch_*.jsonl
"""
import os, sys, json, importlib.util
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(HERE, "..", "Dados")
OUT_IN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "Validacao", "round2_llm_input")
COLS = ["abstract_id", "pmid", "corpus", "period", "ext_terms", "year", "journal", "title", "abstract"]

spec = importlib.util.spec_from_file_location("s", os.path.join(HERE, "04_samples.py"))
s = importlib.util.module_from_spec(spec); spec.loader.exec_module(s)


def draw(ai, ctrl, used, n_ai, n_ctrl, seed, prefix):
    pa, pc = ai[~ai.pmid.isin(used)], ctrl[~ctrl.pmid.isin(used)]
    d = pd.concat([s.strat_sample(pa, n_ai, ["period", "ext_terms"], seed), s.strat_sample(pc, n_ctrl, ["period"], seed)])
    d = d.sample(frac=1, random_state=seed).reset_index(drop=True)          # mix corpora: blind order
    d["abstract_id"] = [f"{prefix}{i+1:03d}" for i in range(len(d))]
    return d[COLS]


def main():
    ai, ctrl = s.eligible("ai"), s.eligible("ctrl")
    used = set(pd.read_parquet(os.path.join(DADOS, "dev_sample.parquet")).pmid) | \
           set(pd.read_parquet(os.path.join(DADOS, "validation_sample.parquet")).pmid)
    dev2 = draw(ai, ctrl, used, 200, 50, 2031, "E")
    old = pd.read_parquet(os.path.join(DADOS, "dev2_sample.parquet"))
    assert list(old.pmid) == list(dev2.pmid), "development sample 2 is not reproduced"
    used |= set(dev2.pmid)
    val2 = draw(ai, ctrl, used, 300, 100, 2032, "W")
    assert not (set(val2.pmid) & used)
    val2.to_parquet(os.path.join(DADOS, "validation2_sample.parquet"), index=False)
    os.makedirs(OUT_IN, exist_ok=True)
    for b in range(0, len(val2), 50):
        with open(os.path.join(OUT_IN, f"batch_{b // 50 + 1}.jsonl"), "w") as f:
            for r in val2.iloc[b:b + 50].itertuples():
                f.write(json.dumps({"abstract_id": r.abstract_id, "title": r.title, "abstract": r.abstract}) + "\n")
    print("dev2", len(dev2), dev2.corpus.value_counts().to_dict(), "| validation 2", len(val2),
          val2.groupby(["corpus", "period"]).size().to_dict())
    print("AI strata:", val2[val2.corpus == "ai"].groupby(["period", "ext_terms"]).size().to_dict())


if __name__ == "__main__":
    main()
