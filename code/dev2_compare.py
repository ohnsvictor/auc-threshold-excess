"""Development only: compare the rule-based extractor with the LLM read on a development sample
(default Dados/dev2_sample.parquet) and print every disagreement, for rule revision. Never run on a validation sample.

usage: python dev2_compare.py <llm_dir> [values|context|summary] [dev2|dev3|dev4|dev5] [ai|ctrl|all]
"""
import os, sys, json, glob, re
from collections import Counter
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from aucx import extract

def to_num(raw):
    raw = str(raw).strip().replace("·", ".")
    pct = raw.endswith("%"); x = raw.rstrip("%").strip()
    try:
        v = float("0" + x if x.startswith(".") else x)
    except ValueError:
        return None
    if pct or 1 < v <= 100:
        v = v / 100
    return round(v, 4)

llm_dir, mode = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "summary")
which = sys.argv[3] if len(sys.argv) > 3 else "dev2"
assert which.startswith("dev"), "development samples only"
corp = sys.argv[4] if len(sys.argv) > 4 else "all"
dev = pd.read_parquet(os.path.join(HERE, "..", "Dados", f"{which}_sample.parquet")).set_index("abstract_id")
if corp != "all":
    dev = dev[dev.corpus == corp]
B = []
for fn in sorted(glob.glob(os.path.join(llm_dir, "batch_*.json"))):
    B += json.load(open(fn))
B = pd.DataFrame(B)
n_ag = n_a = n_b = n_ctx = n_ctx_tot = 0
for aid, r in dev.iterrows():
    a = extract(r.abstract)
    b = [x for x in B[B.abstract_id == aid].to_dict("records") if str(x["value_as_written"]).upper() != "NONE" and to_num(x["value_as_written"]) is not None]
    ca = Counter(round(d["value"], 4) for d in a); cb = Counter(to_num(x["value_as_written"]) for x in b)
    only_a = ca - cb; only_b = cb - ca; ag = ca & cb
    n_ag += sum(ag.values()); n_a += sum(only_a.values()); n_b += sum(only_b.values())
    # context on agreed values (pair by order of appearance)
    ctx_mis = []
    for v in ag:
        xa = [d for d in a if round(d["value"], 4) == v]; xb = [x for x in b if to_num(x["value_as_written"]) == v]
        for da, db in zip(xa, xb):
            n_ctx_tot += 1
            if da["context"] != (db.get("context") or "unspecified"):
                n_ctx += 1; ctx_mis.append((v, da["context"], db.get("context"), da["sentence"]))
    if mode == "values" and (only_a or only_b):
        print(f"\n## {aid} [{r.corpus}]")
        for v in only_a.elements():
            s = next(d["sentence"] for d in a if round(d["value"], 4) == v)
            print(f"  RULE-ONLY {v}: {s[:260]}")
        for v in only_b.elements():
            s = next((x.get("sentence") or "") for x in b if to_num(x["value_as_written"]) == v)
            print(f"  LLM-ONLY  {v}: {s[:260]}")
    if mode == "context" and ctx_mis:
        print(f"\n## {aid}")
        for v, ca_, cb_, s in ctx_mis:
            print(f"  {v} rule={ca_} llm={cb_}: {s[:300]}")
print(f"\nSUMMARY agreed={n_ag} rule_only={n_a} llm_only={n_b} | context mismatches {n_ctx}/{n_ctx_tot}")
