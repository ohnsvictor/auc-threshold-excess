# Study protocol: Excess of reported AUC values at conventional thresholds in imaging artificial intelligence research: a meta-research study

> Version 3, 2026-12-08 (v1, 2026-12-05; v2, 2026-12-07). This protocol and the analysis code were deposited in a public repository (https://github.com/ohnsvictor/auc-threshold-excess, tag `protocol-v1`) before the extracted AUC values were analysed. The study is not registered in a registry: the public commit is the time stamp. The structure follows the OSF template for secondary data.

## 1. Study information

**Title.** Excess of reported area under the receiver operating characteristic curve values at conventional thresholds in imaging artificial intelligence research: a meta-research study.

**Authors.** Listed in the manuscript.

**Background.** The AUC is often interpreted against the thresholds 0.70, 0.80 and 0.90. A study of 306,888 AUC values in PubMed abstracts across all of medicine found excesses just above these thresholds and shortfalls just below them (White et al., BMC Med 2023;21:339). That study did not separate the validation setting, specialty or model type. Imaging artificial intelligence (AI) is the largest single source of published diagnostic and prognostic models. It is also the field in which development and external validation results are most often reported side by side.

**Research questions and hypotheses.**
- **H1 (primary).** In abstracts of imaging AI studies, AUC values in the bins just at or above 0.70, 0.80 and 0.90 are more frequent than expected from a smooth distribution.
- **H2.** The excess is larger for development or internal validation AUC values than for external validation AUC values.
- **H3.** The excess is larger in imaging AI abstracts than in imaging abstracts without AI (control corpus).
- **H4.** There is no excess at the placebo thresholds 0.75 and 0.85.
- **H5.** Reported AUC values are inversely associated with sample size.
- **H6.** The excess did not decrease after publication of the Checklist for Artificial Intelligence in Medical Imaging (CLAIM, 2020).
- **H7 (exploratory).** The excess is smaller for comparator AUC values (readers, clinical models) than for the proposed models.

## 2. Design plan

**Study type.** Observational meta-research study of published abstracts (secondary data).

**Blinding.** Not applicable. The analysts did not examine the distribution of extracted AUC values before this protocol was deposited (see section 3, "Prior knowledge of the data").

## 3. Sampling plan

**Data source.** PubMed (MEDLINE format), via NCBI E-utilities. Searched on 2026-12-05.

**Imaging AI corpus.** (AI terms) AND (imaging terms) AND (AUC terms), publication years 2012–2026. Comments, editorials, letters, errata, news, retraction notices and animal-only studies were excluded. The full strategy is in `Analise/00_queries.py` and the supplement. Retrieved: 26,115 records.

**Control corpus.** (imaging terms) AND (AUC terms) NOT (AI terms), with the same filters. Retrieved: 52,148 records.

**Record-level exclusions.** The following are excluded, and the reasons are counted for the flow diagram:
- no abstract
- review, systematic review, meta-analysis, guideline or case report
- no extractable AUC value

Retracted publications are kept and flagged.

**Existing data / prior knowledge of the data.** Before this protocol was deposited, the investigators:
1. ran count-only feasibility searches
2. downloaded both corpora
3. developed the extraction rules (version 1) on a development sample of 200 imaging AI abstracts (random, seed 2026)
4. checked recall on 25 random records with no extracted value, drawn outside the development and validation samples
5. validated version 1 on validation sample 1 (round 1, below). The precision criterion was not met.
6. revised the rules (version 2) on a second development sample of 228 abstracts (178 imaging AI, stratified by period and external-validation terms, and 50 control, stratified by period; seed 2031), disjoint from all earlier samples. Revision used only this sample: no rule was changed in response to a validation-sample discrepancy.
7. validated version 2 on validation sample 2 (round 2, below). The control-corpus precision criterion was not met.
8. ran three further rounds (3–5). In each, the rules were revised on a new development sample disjoint from all earlier samples, frozen, and validated on a new disjoint validation sample:
   - development sample 3: 100 imaging AI + 150 control abstracts (seed 2036); validation sample 3 (seed 2037)
   - development sample 4: 100 imaging AI + 200 control abstracts (seed 2041); validation sample 4 (seed 2042)
   - development sample 5: 100 imaging AI + 200 control abstracts (seed 2046); validation sample 5 (seed 2047)
9. kept a suite of constructed and development-sample test sentences covering known pitfalls (`Analise/test_aucx.py`; 113 cases at the version 2 freeze, 165 at the version 5 freeze)
10. applied the accepted version (5) to both corpora and recorded only record counts and the number of extracted values (imaging AI: 26,115 records, 23,104 eligible, 77,033 values; control: 52,148 records, 43,448 eligible, 106,103 values)
11. wrote and tested all analysis code on simulated data only (`Analise/R/sim_data.R`), and changed the model of the expected distribution on the basis of those simulations (section 5). The analysis scripts cannot read the real values before this protocol was deposited: they stop unless a file recording the public deposit (commit and date) exists
12. assembled the analysis files and recorded flow counts only (for example, the number of values excluded for having fewer than 2 decimals). No histogram, quantile or other summary of the values was produced

**One deviation from the revision rule.** The rules were meant to be revised only on development samples. After round 3, the investigators inspected the control-corpus false positives in validation sample 3 to describe the cause of the failure: half came from one abstract that wrote confidence intervals as "95% CI: ~0.70–0.86". Version 4 handles a tilde before CI bounds. This change was therefore informed by a validation sample. It was tested only on later, independent samples (development sample 4 and validation samples 4 and 5). No other rule change was made in response to a validation-sample discrepancy.

Individual extractions in the development samples were inspected to check correctness. In the validation samples, only agreement statistics and the adjudication of discrepancies (one value at a time, in its sentence) were examined. **No histogram, summary statistic or other distributional summary of AUC values was produced or examined before this protocol was deposited.**

**Sample size.** All eligible records; there is no sampling. The imaging AI corpus has 23,104 eligible abstracts and 77,033 extracted values. In simulation (section 5), this size gives 57% power for a pooled excess ratio of 1.03 and 100% for 1.07. Power is lower for external values alone (about one eighth of the values), which is a stated limitation of S1.

## 4. Variables

**Extraction (rule-based, `Analise/aucx.py`, frozen when this protocol was deposited).** Version 1 (round 1): SHA-256 4c106e8e…211d. Version 2: b872852c…12be. Version 3: 9a74f45a…59a. Version 4: 9afbf04a…019. **Version 5 (accepted, applied to both corpora): SHA-256 975a2b68…5b67.** Full hashes are in `Dados/extractor_hashes.txt`. For each AUC point estimate the rules record:
- the value
- decimals as written
- percentage format
- leading zero
- metric type (AUC/AUROC vs C-statistic/C-index)
- validation context (training, internal, external, unspecified), and whether the context was read from the sentence that reports the value or inferred from the abstract. The abstract-level rule applies only when the sentence gives no context: if the whole abstract mentions exactly one validation type in unambiguous terms (for example, only cross-validation, or only an external validation cohort, ignoring negated or hypothetical mentions such as "external validation is needed"), that type is assigned. Otherwise the value stays unspecified.
- role (proposed, comparator, combined)
- whether it is a range endpoint

Confidence interval bounds, standard deviations, AUC differences, P values, other metrics and pharmacokinetic AUCs are excluded.

**Record-level covariates.**
- publication year
- journal
- imaging radiology journal vs other (Scimago category "Radiology, Nuclear Medicine and Imaging")
- clinical area
- modality
- method (deep learning, radiomics, other machine learning)
- largest reported number of patients and of images
- country of the first author's affiliation
- whether the abstract reports a confidence interval
- retraction status
- journal with mass retractions (prespecified list)
- iCite relative citation ratio

**Validation of extraction.** There were no human reviewers with time for full double extraction. Validation therefore compares two independent methods and resolves their disagreements by blinded adjudication, with a human audit of the adjudication:
- **Method A:** the rule-based extractor (frozen version).
- **Method B:** an independent read of each abstract by a large language model (Claude, Anthropic), instructed to read as a human reviewer would, without code. The prompt is fixed and published. The reader sees only the title and abstract: not the corpus, not the rule output. Abstracts are given in random order, in batches of 50.
- **Reference standard:** values found by both methods are accepted. Each value found by only one method, and each agreed value with a different context, is adjudicated by a separate blinded language-model adjudicator. The adjudicator sees the sentence and the full abstract, but not which method found the value. It decides whether the value is an AUC point estimate and, if so, its context.
- **Human audit:** one investigator (V.O.) independently answers 50 randomly drawn adjudication decisions (25 value, 25 context) without seeing the adjudicator's answer. The audit of round 5 was not complete when this protocol was deposited; its agreement is reported with the results. It concerns the validation only and cannot change the frozen extractor.

Validation samples 1–4 have 400 abstracts each:
- 300 imaging AI abstracts, stratified by period and by presence of external validation terms
- 100 control abstracts, stratified by period

Validation sample 5 has 500 abstracts: 300 imaging AI and 200 control. The control part was doubled before any round-5 data were seen, because the control estimates, based on about 220 values, swung between rounds 3 and 4.

Seeds: 2027, 2032, 2037, 2042 and 2047. Each sample is disjoint from all earlier development and validation samples. From sample 2 onwards, the stratum 2012–2017 with external validation terms was exhausted by earlier samples (0.2% of the imaging AI corpus) and is not represented.

Metrics: value-level precision and recall of method A against the reference standard. Because method B contributes to the reference standard, its metrics are optimistic and are reported only descriptively. Context: accuracy and kappa of method A, overall and by context source (sentence vs abstract). Abstracts with external validation terms are oversampled, so precision and recall in the imaging AI part are weighted by the inverse sampling fraction of each stratum. Unweighted estimates are also reported. CIs come from a cluster bootstrap over abstracts.

**Acceptance criterion:** precision ≥0.95 and recall ≥0.85 for values, assessed separately in each corpus (weighted point estimate in the imaging AI corpus). If either is not met, the rules are revised using a new development sample only, and validation is repeated on a new disjoint sample of the same size. All rounds are reported.

**Results by round** (method A; imaging AI corpus weighted, control corpus unweighted; 95% cluster-bootstrap CIs):

| Round | Version | Imaging AI precision | Imaging AI recall | Control precision | Control recall | Criterion |
|---|---|---|---|---|---|---|
| 1 | 1 | 0.945 (0.912–0.972) | 0.879 (0.816–0.939) | 0.950 (0.886–0.995) | 0.893 (0.818–0.965) | Not met (AI precision) |
| 2 | 2 | 0.958 (0.931–0.980) | 0.926 (0.881–0.967) | 0.910 (0.815–0.979) | 0.933 (0.879–0.977) | Not met (control precision) |
| 3 | 3 | 0.983 (0.964–0.996) | 0.938 (0.890–0.976) | 0.917 (0.827–0.982) | 0.946 (0.885–0.990) | Not met (control precision) |
| 4 | 4 | 0.978 (0.962–0.991) | 0.942 (0.911–0.970) | 0.969 (0.927–1.000) | 0.846 (0.756–0.938) | Not met (control recall) |
| 5 | 5 | 0.964 (0.936–0.983) | 0.960 (0.905–0.992) | 0.974 (0.951–0.993) | 0.930 (0.885–0.969) | **Met** |

In round 5 the adjudicators left 4 of 379 items unanswered. These were sent, with the same prompt, to a new blinded adjudicator before scoring.

**Context (round 5, imaging AI corpus, values agreed by both methods, n = 837).** Accuracy of method A: 0.78 (kappa 0.70). Accuracy when the context comes from the reporting sentence: 0.78 (n = 720). Accuracy when it is inferred from the abstract: 0.76 (n = 117). Purity of the "external" label (the proportion of values labelled external whose reference context is external) is 0.86 with sentence-level context only and 0.83 when abstract-level inference is added. Abstract-inferred "external" labels were correct in 15 of 24 values in round 5 (and 13 of 31 in round 3). H2 contrasts external with development or internal values, so label purity matters more than coverage. **The primary context variable is therefore sentence-level context only. Context with abstract-level inference is a sensitivity analysis.**

## 5. Analysis plan

**Analysis set.** AUC/AUROC point estimates (metric type AUC; C-statistic and C-index are excluded from the primary analysis) with at least 2 decimals and values from 0.50 to 0.999.

**Binning.** Values are assigned to bins of width 0.01, closed on the left: [0.50, 0.51), …, [0.99, 1.00). A 2-decimal value is assigned to its own bin.

**Expected distribution.** For each threshold, a local quadratic Poisson regression of bin counts on bin midpoint, fitted to the bins within ±0.07 of that threshold. The fit leaves out 10 bins, which are then predicted:
- threshold bins [0.69, 0.70), [0.70, 0.71), [0.79, 0.80), [0.80, 0.81), [0.89, 0.90), [0.90, 0.91)
- placebo bins [0.74, 0.75), [0.75, 0.76), [0.84, 0.85), [0.85, 0.86)

The same model, centred on 0.75 and 0.85, gives the expected counts for the placebo thresholds.

*Why not one global spline.* An earlier draft of this plan used a single Poisson model with a natural cubic spline over 0.50–1.00 (degrees of freedom 4–12 by AIC), as in White et al. Before this protocol was deposited we tested both models on simulated data with no excess at any threshold (`Analise/R/sim_power.R`; no real value was used). With about 68,000 values in 23,000 abstracts and 200 simulated data sets, the global spline gave a mean pooled excess ratio of 1.03 and a 95% CI lower bound above 1 in 54% of data sets, because it cannot follow the bend of the distribution near its mode. The local quadratic model gave a mean of 0.995 and a lower bound above 1 in 1% of data sets. With a planted excess, the local model detected a mean pooled excess ratio of 1.03 in 57% of data sets and of 1.07 in 100%. When the planted deficit reached two bins below a threshold, the placebo thresholds were flagged in 10% of data sets under the local model, so a small placebo excess can also reflect a deficit wider than one bin (see sensitivity analysis 8). The global spline is kept as a sensitivity analysis for comparability with White et al.

**Primary outcome.** The pooled excess ratio: the sum of observed counts in [0.70, 0.71), [0.80, 0.81) and [0.90, 0.91) divided by the sum of expected counts. Threshold-specific excess ratios, and deficit ratios for the bins just below, are reported alongside.

**Inference.** 95% CIs come from a cluster bootstrap with abstracts as the resampling unit (2,000 replicates, percentile intervals, expected distribution refitted in each replicate). H1 is supported if the lower bound of the pooled excess ratio's 95% CI is >1.

**Complementary caliper test.** At each threshold t, the number of values in [t, t+δ) is compared with [t−δ, t) for δ = 0.01 and 0.02. The test is binomial, with the null proportion adjusted for the local slope of the fitted expected distribution.

**Secondary analyses.**
- **S1 (H2).** Excess ratios by context: development or internal (training + internal) vs external. Unspecified context is excluded from S1. The primary analysis uses sentence-level context only. A sensitivity analysis adds abstract-level inference (see section 4). The contrast is the ratio of the pooled excess ratios (development or internal / external), with a bootstrap CI in which the same resampled abstracts feed both groups.
- **S2 (H3).** The same pipeline applied to the control corpus. Ratio of pooled excess ratios (AI / control) with bootstrap CIs.
- **S3 (H4).** Excess ratios at 0.75 and 0.85.
- **S4.** Within-abstract internal-to-external difference among abstracts reporting both. For each abstract, the mean of its internal-validation values minus the mean of its external values (sentence-level context; values of the proposed or combined model, comparators excluded). Median and IQR, with trend by year and area (linear mixed model with a journal random intercept).
- **S5 (H5).** Quantile regression (τ = 0.1, 0.5, 0.9) of AUC on log10 of the number of patients, adjusted for context, area, method and year. CIs from a cluster bootstrap of abstracts (500 replicates).
- **S6 (H6).** Pooled excess ratio by period: 2012–2017, 2018–2020, 2021–2023, 2024–2026. The proportion of values ≥0.90 by publication year is described for both corpora.
- **S7.** Among values within ±0.02 of a threshold: multilevel logistic regression (journal random intercept) for lying at or above the threshold. Covariates: context, role, area, modality, method, radiology vs other journal, region of the first author, log sample size, reporting of a CI, and period.
- **S8.** Citations: abstracts whose highest AUC lies in the bin just above a threshold vs the bin just below it. The outcome of the model is the citation count (iCite), in a negative binomial model adjusted for publication year and area, with a journal random intercept. The relative citation ratio is not a count and is missing for recent articles, so it is described by group (median, IQR) and not modelled.
- **H7 (exploratory).** Excess ratio by role.

**Sensitivity analyses.**
1. 3-decimal values only
2. 2-decimal values only
3. one value per abstract: the highest, the first reported, and a random one
4. proposed-model values only
5. excluding 2026 (partial year)
6. excluding retracted publications and the mass-retraction journals
7. including the C-statistic and C-index
8. other specifications of the expected distribution: local windows of ±0.06 and ±0.08; local cubic fit (±0.08); a wider exclusion zone (bins within 0.02 of a threshold left out of the fit, window ±0.08), in case the deficit below a threshold extends beyond one bin; the global spline (df 4–12 by AIC); a kernel density estimate; and bins of 0.005 (values with 3 or more decimals)
9. excluding range endpoints
10. the method of White et al. applied to our data, if their code is available
11. extraction error by bin: in validation sample 5, precision and recall of the extractor for values in the bins just above a threshold, just below a threshold, and elsewhere (descriptive; it shows whether extraction errors could produce an excess)

**Multiplicity.** H1 is the single confirmatory test. All other analyses are secondary or exploratory and are reported with 95% CIs, without adjustment, and are interpreted as such.

**Inference criteria and interpretation.** An excess at the thresholds is consistent with, but does not prove, selective analysis or reporting. Results will be described as such.

## 6. Other

**Software.** Python 3 (extraction, data assembly, figures) and R 4.5 (analysis: splines, quantreg, lme4, glmmTMB). The analysis scripts refuse to read the real values until a file recording the public deposit (commit and date) exists.

**Data and code sharing.** Code, PMIDs, extracted values and validation data are deposited at https://github.com/ohnsvictor/auc-threshold-excess. The repository holds the code, PMIDs and validation data when this protocol was deposited; the extracted values and results are added after the deposit.

**Deviations.** Any deviation from this plan will be reported in the manuscript with its reason.
