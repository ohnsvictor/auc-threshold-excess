"""Run AUC extraction and record-level classification on one corpus.

Outputs (Dados/):
  aucs_<corpus>.parquet     one row per extracted AUC value
  recs_<corpus>.parquet     one row per record with covariates and exclusion reason
No distributional summaries are printed here (analysis is locked until the protocol is publicly deposited).
"""
import os, re, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aucx import extract, sample_size

HERE = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(HERE, "..", "Dados")

AREAS = {
    "breast": r"\bbreast|mammogra|\bDBT\b|tomosynthesis",
    "thoracic": r"\blung|pulmonary|chest|thorac|nodule|pneumon|COVID|tubercul|pleura|bronch|emphysema|interstitial lung",
    "neuro": r"\bbrain|stroke|intracranial|cerebr|glioma|glioblastoma|alzheimer|dementia|multiple sclerosis|parkinson|epilep|neuro|aneurysm|meningioma|hemorrhage|haemorrhage",
    "cardiovascular": r"cardiac|coronary|heart|myocard|aort|ventric|atrial|vascular|carotid|plaque",
    "abdominal": r"\bliver|hepat|pancrea|kidney|renal|colorectal|colon|rectal|gastric|stomach|bowel|abdom|esophag|oesophag|biliary|gallbladder|spleen|adrenal|crohn",
    "genitourinary": r"prostat|bladder|urothelial|testic|ureter",
    "gynecologic_obstetric": r"ovar|cervical cancer|cervix|endometri|uter|fetal|foetal|pregnan|placent|obstet",
    "head_neck": r"thyroid|nasopharyn|head and neck|oral|laryn|parotid|salivary|sinus|orbit",
    "musculoskeletal": r"fracture|musculoskeletal|\bbone|osteo|knee|hip\b|spine|spinal|vertebr|sarcoma|cartilage|tendon|muscle|sarcopenia|scoliosis|joint",
}
MODALITIES = {
    "MRI": r"\bMRI\b|\bMR\b|magnetic resonance|\bDWI\b|diffusion[- ]weighted|T2-weighted|T1-weighted|\bADC\b|mpMRI|bpMRI",
    "CT": r"\bCT\b|computed tomography|\bCTA\b|\bCECT\b|\bNCCT\b|\bLDCT\b",
    "ultrasound": r"ultrasound|ultrasonograph|sonograph|\bUS\b|echocardiogra|doppler|elastograph|\bCEUS\b",
    "radiography": r"radiograph|x-ray|\bCXR\b|chest film|plain film",
    "mammography": r"mammogra|tomosynthesis|\bDBT\b",
    "PET_nuclear": r"\bPET\b|positron|SPECT|scintigra|\bFDG\b|PSMA",
}
METHODS = [
    ("deep_learning", r"deep learning|deep-learning|convolutional|\bCNNs?\b|neural network|transformer|U-?Net|ResNet|DenseNet|"
                      r"EfficientNet|\bViT\b|vision transformer|foundation model|self-supervised|large language model|\bLLM|GPT"),
    ("radiomics", r"radiomic|texture analysis|texture features"),
    ("classical_ml", r"machine learning|random forest|support vector|\bSVM\b|XGBoost|gradient boost|LightGBM|logistic regression|"
                     r"\bLASSO\b|naive bayes|k-nearest|decision tree|artificial intelligence|\bAI\b"),
]
EXCL_PT = r"Review|Systematic Review|Meta-Analysis|Practice Guideline|Guideline|Consensus Development Conference|Case Reports"
# journals with mass retractions of AI/imaging papers (Hindawi/Wiley 2022-2024 special issues)
MASS_RETRACTION_JOURNALS = {"J Healthc Eng", "Comput Math Methods Med", "Comput Intell Neurosci", "Contrast Media Mol Imaging",
                            "Biomed Res Int", "J Oncol", "Evid Based Complement Alternat Med", "Oxid Med Cell Longev",
                            "Scanning", "Sci Program", "Wirel Commun Mob Comput", "Comput Math Methods Med",
                            "Mob Inf Syst", "J Environ Public Health", "Dis Markers", "Emerg Med Int", "J Healthc Eng"}


def first_area(text):
    hits = {k: len(re.findall(v, text, re.I)) for k, v in AREAS.items()}
    hits = {k: v for k, v in hits.items() if v}
    return (max(hits, key=hits.get) if hits else "other"), "|".join(sorted(hits))


def modality(text):
    hits = [k for k, v in MODALITIES.items() if re.search(v, text)]
    if "mammography" in hits and "radiography" in hits:
        hits.remove("radiography")
    return hits[0] if len(hits) == 1 else ("multiple" if hits else "unspecified"), "|".join(hits)


def method(text):
    for k, v in METHODS:
        if re.search(v, text, re.I):
            return k
    return "none"


def main(corpus):
    recs = pd.read_parquet(os.path.join(DADOS, f"records_{corpus}.parquet"))
    rows, rrows = [], []
    for r in recs.itertuples():
        text = f"{r.title} {r.abstract}"
        excl = ""
        if not r.abstract.strip():
            excl = "no_abstract"
        elif re.search(EXCL_PT, r.pub_types):
            excl = "review_or_case_report"
        elif "Retracted Publication" in r.pub_types:
            excl = ""  # kept, flagged; removed only in sensitivity analysis
        vals = extract(r.abstract) if not excl else []
        if not excl and not vals:
            excl = "no_auc_value"
        area, areas = first_area(text + " " + r.mesh)
        mod, mods = modality(text)
        pts, imgs = sample_size(r.abstract)
        rrows.append(dict(pmid=r.pmid, year=r.year, journal=r.journal, excl=excl, n_values=len(vals),
                          area=area, areas=areas, modality=mod, modalities=mods,
                          method=method(text) if corpus == "ai" else "none",
                          n_patients=pts, n_images=imgs,
                          retracted="Retracted Publication" in r.pub_types,
                          mass_retraction_journal=r.journal in MASS_RETRACTION_JOURNALS,
                          reports_ci=bool(re.search(r"\b95\s?%|\bCI\b|confidence interval", r.abstract)),
                          affil_first=r.affil_first))
        for k, d in enumerate(vals):
            rows.append(dict(pmid=r.pmid, idx=k, raw=d["raw"], value=d["value"], decimals=d["decimals"], pct=d["pct"],
                             leading_zero=d["leading_zero"], range_endpoint=d["range_endpoint"], metric=d["metric"],
                             context=d["context"], context_source=d.get("context_source", "sentence"), role=d["role"], sentence=d["sentence"]))
    R = pd.DataFrame(rrows); A = pd.DataFrame(rows)
    R.to_parquet(os.path.join(DADOS, f"recs_{corpus}.parquet"), index=False)
    A.to_parquet(os.path.join(DADOS, f"aucs_{corpus}.parquet"), index=False)
    # counts only (flow diagram); no distribution of values
    print(corpus, "records:", len(R), "| exclusions:", R.excl.value_counts().to_dict(), "| values extracted:", len(A))


if __name__ == "__main__":
    main(sys.argv[1])
