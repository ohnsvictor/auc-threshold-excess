"""Round 5 samples (round 4 met the criterion in the imaging AI corpus and control precision, but control recall was 0.846).

Development sample 5 (rule revision only): 100 AI-corpus records stratified by period x external-validation terms
  + 200 control records stratified by period, seed 2046, disjoint from all earlier samples.
  (Control-heavy again: the round-4 failure was control recall.)
Validation sample 5: 300 AI + 200 control (control doubled, decided before any round-5 data were seen, because the 100-record control estimate swung between rounds), seed 2047, disjoint from all earlier samples.

usage: python 04e_samples_round5.py dev <llm_in_dir>     -> Dados/dev5_sample.parquet + blinded LLM input batches
       python 04e_samples_round5.py val <llm_in_dir>     -> Dados/validation5_sample.parquet + batches (after freezing v5)
"""
import os, sys, json, importlib.util
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(HERE, "..", "Dados")
spec = importlib.util.spec_from_file_location("b", os.path.join(HERE, "04b_samples_round2.py"))
b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
PRIOR = ["dev_sample", "validation_sample", "dev2_sample", "validation2_sample", "dev3_sample", "validation3_sample", "dev4_sample", "validation4_sample"]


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
        d = b.draw(ai, ctrl, used, 100, 200, 2046, "H")
        d.to_parquet(os.path.join(DADOS, "dev5_sample.parquet"), index=False)
    else:
        used |= set(pd.read_parquet(os.path.join(DADOS, "dev5_sample.parquet")).pmid)
        d = b.draw(ai, ctrl, used, 300, 200, 2047, "Z")
        d.to_parquet(os.path.join(DADOS, "validation5_sample.parquet"), index=False)
    assert not (set(d.pmid) & used)
    batches(d, out)
    print(what, len(d), d.groupby(["corpus", "period"]).size().to_dict())


if __name__ == "__main__":
    main()
