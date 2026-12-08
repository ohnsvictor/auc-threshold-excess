"""Round 4 samples (round 3 met the criterion in the imaging AI corpus but not control-corpus precision, 0.917).

Development sample 4 (rule revision only): 100 AI-corpus records stratified by period x external-validation terms
  + 200 control records stratified by period, seed 2041, disjoint from all earlier samples.
  (More control records again: the round-3 failure was in the control corpus.)
Validation sample 4: 300 AI + 100 control, same design as samples 1-3, seed 2042, disjoint from all earlier samples.

usage: python 04d_samples_round4.py dev <llm_in_dir>     -> Dados/dev4_sample.parquet + blinded LLM input batches
       python 04d_samples_round4.py val <llm_in_dir>     -> Dados/validation4_sample.parquet + batches (after freezing v4)
"""
import os, sys, json, importlib.util
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(HERE, "..", "Dados")
spec = importlib.util.spec_from_file_location("b", os.path.join(HERE, "04b_samples_round2.py"))
b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
PRIOR = ["dev_sample", "validation_sample", "dev2_sample", "validation2_sample", "dev3_sample", "validation3_sample"]


def batches(df, out):
    os.makedirs(out, exist_ok=True)
    for i in range(0, len(df), 50):
        with open(os.path.join(out, f"batch_{i // 50 + 1}.jsonl"), "w") as f:
            for r in df.iloc[i:i + 50].itertuples():
                f.write(json.dumps({"abstract_id": r.abstract_id, "title": r.title, "abstract": r.abstract}) + "\n")


def main():
    what, out = sys.argv[1], sys.argv[2]
    ai, ctrl = b.s.eligible("ai"), b.s.eligible("ctrl")
    used = set().union(*[set(pd.read_parquet(os.path.join(DADOS, f + ".parquet")).pmid) for f in PRIOR])
    if what == "dev":
        d = b.draw(ai, ctrl, used, 100, 200, 2041, "G")
        d.to_parquet(os.path.join(DADOS, "dev4_sample.parquet"), index=False)
    else:
        used |= set(pd.read_parquet(os.path.join(DADOS, "dev4_sample.parquet")).pmid)
        d = b.draw(ai, ctrl, used, 300, 100, 2042, "Y")
        d.to_parquet(os.path.join(DADOS, "validation4_sample.parquet"), index=False)
    assert not (set(d.pmid) & used)
    batches(d, out)
    print(what, len(d), d.groupby(["corpus", "period"]).size().to_dict())


if __name__ == "__main__":
    main()
