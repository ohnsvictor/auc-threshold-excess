import sys, re, importlib.util, numpy as np, pandas as pd
sys.path.insert(0,'.')
from aucx import extract, normalise, sentences
spec=importlib.util.spec_from_file_location("s","04_samples.py");s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
ai=s.eligible("ai"); rng=np.random.default_rng(2026)
dev=ai.iloc[rng.choice(len(ai),200,replace=False)].reset_index(drop=True)
dev[["pmid","year","journal","title","abstract"]].to_parquet("../Dados/dev_sample.parquet",index=False)
BROAD=re.compile(r"AUC|area under|c-?index|c-?statistic|concordance|\bROC\b",re.I)
a,b=int(sys.argv[1]),int(sys.argv[2])
for i in range(a,b):
    r=dev.iloc[i]; print(f"\n### D{i} {r.pmid}")
    for se in sentences(normalise(r.abstract)):
        if BROAD.search(se):
            v=extract(se)
            if not v and not re.search(r"\d\.\d|\d\s?%", se): continue
            print("  S:",se[:380]); print("   ->",[(d['raw'],d['context'][:3]) for d in v])
