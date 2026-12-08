# Excess AUC values at conventional thresholds in imaging AI abstracts

Materials for a meta-research study that asks whether area under the receiver operating characteristic curve (AUC) values reported in medical-imaging artificial intelligence (AI) abstracts pile up just above 0.70, 0.80 and 0.90.

**Status (December 8, 2026).** Extraction is validated. The study is not yet registered and no AUC distribution has been examined. This repository therefore holds the search, the extractor and the full validation record. The corpus-wide extracted values and the analysis results will be added after registration on the Open Science Framework.

## What is here

| Folder | Content |
|---|---|
| `code/` | Scripts in run order (`00_queries.py` to `06_score.py`), the rule-based extractor `aucx.py`, its five frozen versions, unit tests, and `extractor_hashes.txt` (SHA-256 of each frozen version) |
| `prompts/` | The fixed prompts given to the blinded language-model reader and to the blinded adjudicator (identical in every round; only file paths changed) |
| `data/corpus/` | PubMed identifiers (PMIDs) of the AI corpus and the non-AI imaging control corpus, with year and exclusion flag |
| `data/samples/` | Development and validation samples of each round (PMID, stratum; no text) |
| `data/llm/` | Raw output of every language-model read and adjudication, unedited |
| `data/comparison/`, `data/reference_standard/` | Value-by-value comparison of extractor and reader, and the reference standard after adjudication |
| `data/adjudication_keys/` | Keys that link the blinded adjudication and audit items to their source |
| `data/audit/` | Human audit sheets of 50 random adjudications per round (abstract text removed) |
| `results/` | Precision and recall of each validation round, with cluster-bootstrap 95% CIs |
| `docs/` | Draft preregistration |
| `MANIFEST.sha256` | SHA-256 of every file |

Abstract texts, titles and sentences are not redistributed. Fetch them from PubMed with `code/01_download.py` and the PMIDs given here.

## Validation design

Two independent methods read each sampled abstract: the rule-based extractor (method A) and a language model that read the abstract without seeing A's output (method B). Disagreements went to a second language model that was not told which method proposed each value. A human investigator audits 50 random adjudications per round. The reference standard is the set of values on which A and B agree plus the adjudicated disagreements, so the metrics of method B are optimistic by construction and only method A is evaluated.

The extractor was revised only on development samples. Each validation sample was drawn after the extractor version was frozen and hashed, and was used once. The acceptance criterion (precision at least 0.95 and recall at least 0.85 in each corpus) was fixed before round 1.

| Round | Version | AI corpus: precision | AI corpus: recall | Control corpus: precision | Control corpus: recall | Criterion |
|---|---|---|---|---|---|---|
| 1 | v1 | 0.945 | 0.879 | 0.950 | 0.893 | Not met |
| 2 | v2 | 0.958 | 0.926 | 0.910 | 0.933 | Not met |
| 3 | v3 | 0.983 | 0.938 | 0.917 | 0.946 | Not met |
| 4 | v4 | 0.978 | 0.942 | 0.969 | 0.846 | Not met |
| 5 | v5 | 0.964 | 0.960 | 0.974 | 0.930 | Met |

All five rounds are reported. Exact estimates, CIs and counts are in `results/`. One deviation is disclosed in the preregistration: a fix in version 4 (confidence intervals written with a tilde) was informed by false-positive values seen in validation sample 3.

## Reproduce

Python 3.11 or later with pandas, pyarrow, openpyxl, numpy and scikit-learn.

```
python code/test_aucx.py                 # unit tests of the extractor
shasum -a 256 code/aucx_v*_round*.py     # compare with code/extractor_hashes.txt
python code/01_download.py ai && python code/01_download.py ctrl   # re-fetch PubMed records (needs network)
python code/02_parse.py ai && python code/02_parse.py ctrl
python code/03_extract.py ai && python code/03_extract.py ctrl
```

## License

Code: MIT. Data tables: CC BY 4.0.
