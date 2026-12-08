"""Build the blinded input batches for the language-model adjudicator from the output of 05_compare.py.

Each abstract with at least one item to adjudicate becomes one JSON line: abstract_id, title, abstract, items.
Items: task "is_auc" (value found by only one method; the adjudicator is not told which) with the number of
occurrences of the same value already accepted (found by both methods), and task "context" (agreed value,
contexts differ). Abstracts are split into batches in random order.

usage: python 05b_adjudication_inputs.py <out_dir> [round] [n_batches]
"""
import os, sys, json
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(HERE, "..", "Dados")
OUT = sys.argv[1]
ROUND = int(sys.argv[2]) if len(sys.argv) > 2 else 2
NB = int(sys.argv[3]) if len(sys.argv) > 3 else 5
SUF = "" if ROUND == 1 else f"_r{ROUND}"
SAMPLE = "validation_sample.parquet" if ROUND == 1 else f"validation{ROUND}_sample.parquet"


def main():
    val = pd.read_parquet(os.path.join(DADOS, SAMPLE)).set_index("abstract_id")
    C = pd.read_parquet(os.path.join(DADOS, f"compare_long{SUF}.parquet"))
    kv = pd.read_parquet(os.path.join(DADOS, f"adjudication_key_values{SUF}.parquet"))
    kc = pd.read_parquet(os.path.join(DADOS, f"adjudication_key_context{SUF}.parquet"))
    acc = C[C.status == "agreed"].groupby(["abstract_id", "value"]).size().to_dict()
    disc = C[C.status != "agreed"].copy()
    disc["value_shown"] = disc.raw_a.fillna(disc.raw_b)
    disc = disc.sort_values(["abstract_id", "value"]).reset_index(drop=True)
    disc["row_id"] = [f"D{i+1:03d}" for i in range(len(disc))]
    assert (disc[["row_id", "abstract_id"]].values == kv[["row_id", "abstract_id"]].values).all()
    items = {}
    for r in disc.itertuples():
        items.setdefault(r.abstract_id, []).append(dict(
            row_id=r.row_id, task="is_auc", value=str(r.value_shown), sentence=r.sentence or "",
            occurrences_already_accepted=int(acc.get((r.abstract_id, r.value), 0))))
    ag = C[C.status == "agreed"]
    for r in kc.itertuples():
        m = ag[(ag.abstract_id == r.abstract_id) & (ag.value == r.value) & (ag.ctx_a == r.ctx_a) & (ag.ctx_b == r.ctx_b)].iloc[0]
        items.setdefault(r.abstract_id, []).append(dict(row_id=r.row_id, task="context", value=str(m.raw_a), sentence=m.sentence or ""))
    ids = sorted(items)
    rng = np.random.default_rng({1: 2029, 2: 2035, 3: 2040, 4: 2045, 5: 2050}[ROUND])
    ids = [ids[i] for i in rng.permutation(len(ids))]
    os.makedirs(OUT, exist_ok=True)
    for b, chunk in enumerate(np.array_split(ids, NB), 1):
        with open(os.path.join(OUT, f"adj_{b}.jsonl"), "w") as f:
            for a in chunk:
                f.write(json.dumps(dict(abstract_id=a, title=val.loc[a, "title"], abstract=val.loc[a, "abstract"], items=items[a])) + "\n")
    print("abstracts", len(ids), "| is_auc items", len(disc), "| context items", len(kc), "| batches", NB)


if __name__ == "__main__":
    main()
