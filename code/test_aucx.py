from aucx import extract
cases = [
 ("The model achieved an AUC of 0.85 (95% CI: 0.80, 0.90) in the external test set.", [0.85]),
 ("AUCs of 0.92, 0.88 and 0.81 in the training, internal validation and external test sets, respectively.", [0.92,0.88,0.81]),
 ("AUC, 0.91; 95% CI: 0.87, 0.94; P < .001", [0.91]),
 ("with an AUC of 0.91, sensitivity of 0.85 and specificity of 0.90.", [0.91]),
 ("The AUC improved from 0.75 to 0.82 (P = .02).", [0.75,0.82]),
 ("The AUC increased by 0.05 with AI assistance.", []),
 ("AUC was .87 (95% CI: .83, .91) for the model versus .79 for radiologists.", [0.87,0.79]),
 ("area under the receiver operating characteristic curve (AUC) of 0.912 [0.881-0.943]", [0.912]),
 ("The AUC0-24 was 345 ng·h/mL.", []),
 ("AUPRC of 0.45 and AUC of 0.80", [0.80]),
 ("The C-index was 0.72 (0.68-0.76) in the validation cohort.", [0.72]),
 ("AUCs ranged from 0.70 to 0.85.", [0.70,0.85]),
 ("The deep learning model (AUC = 0.93) outperformed the clinical model (AUC = 0.78; P < 0.01).", [0.93,0.78]),
 ("achieved 0.94 AUC on the test set", [0.94]),
 ("AUC of 88.5% in the test set", [0.885]),
 ("The AUC values were 0·86 and 0·79.", [0.86,0.79]),
 ("AUC 0.83 ± 0.04", [0.83]),
 ("AUCs (0.88 vs 0.81, P = .03)", [0.88,0.81]),
 ("The AUC difference was 0.04 (95% CI: 0.01, 0.07).", []),
 ("AUC of 0.80 (95% confidence interval 0.75 to 0.85) and accuracy of 0.78", [0.80]),
]
bad=0
for s,exp in cases:
    got=[round(d["value"],3) for d in extract(s)]
    ok = got==exp
    bad+= not ok
    print("OK " if ok else "BAD", got, "|", exp, "|", s[:70])
    if ok and "respectively" in s: print("    ctx:",[d["context"] for d in extract(s)])
print("bad:",bad)
ctx_cases=[("AUCs of 0.92, 0.88 and 0.81 in the training, internal validation and external test sets, respectively.",["training","internal","external"]),
("In the external validation cohort, the model yielded an AUC of 0.84.",["external"]),
("The AUC was 0.90 in the training cohort and 0.83 in the validation cohort.",["training","internal"]),
("The model achieved an AUC of 0.86 (external test set).",["external"])]
for s,exp in ctx_cases:
    got=[d["context"] for d in extract(s)]; print("OK " if got==exp else "BAD",got,exp)
more=[("In set B, SVM achieved accuracy/AUC of 0.79/0.84 respectively.",[0.84]),
("area under the curve = 0.808 +/- 0.057",[0.808]),
("The areas under the curve (AUCs) (95% CI) in the training, internal validation and external validation cohorts were 0.792 (95% CI: 0.712-0.870), 0.803 (95% CI: 0.681-0.924), and 0.762 (95% CI: 0.579-0.945), respectively.",[0.792,0.803,0.762]),
("Area under the curves of the deep learning model (0.68, 95% CI = 0.66 to 0.70) was higher compared with Tyrer-Cuzick (0.57, 95% CI = 0.54 to 0.60) or NCI (0.57).",[0.68,0.57,0.57]),
("Overall AUCs were 0.72 (95% CI: 0.65, 0.78) and 0.67 (95% CI: 0.64, 0.70) for 1-, 2-, and 3-year predictions.",[0.72,0.67]),
("a significant AUC improvement over a baseline (0.824 vs 0.752 AUC), and a scenario (0.809 AUC)",[0.824,0.752,0.809]),
("AUCs of 0.821, 0.828, 0.774, and 0.803 in the training, internal testing, external validation 1, and external validation 2 cohorts, respectively.",[0.821,0.828,0.774,0.803]),
("PR-AUC of 0.45 and ROC-AUC of 0.88",[0.88]),
]
for s,exp in more:
    got=[round(d["value"],3) for d in extract(s)]; print("OK " if got==exp else "BAD",got,exp, [d["context"][:3] for d in extract(s)])
more2=[("XGBoost achieved: training AUC = 0.962 (95% CI: 0.937-0.998), test AUC = 0.861 (95% CI: 0.767-0.954), and external validation AUC = 0.926.",["training","internal","external"]),
("DERBY achieved an AUC of 0.77 and 95% confidence interval (CI) [0.67-0.87].",["unspecified"])]
for s,exp in more2:
    got=[d["context"] for d in extract(s)]; print("OK " if got==exp else "BAD",got,exp)
more3=[("AUCs of 0.912 (95% CI: 0.858-0.965) in the training set and 0.943 (0.887-0.999) in the testing set.",[0.912,0.943],["training","internal"]),
("external validation AUC of 0.747, compared with 0.636 (DeltaAUC = 0.111).",[0.747,0.636],["external","external"]),
("true-positive rate = 0.961, area under the receiver operating curve = 0.998, F1 = 0.97",[0.998],["unspecified"]),
("(AUC = 0.70, CI = 0.69).",[0.70],["unspecified"]),
("the C-index was 0.791 (95% confidence interval [CI]: 0.713-0.853), with an ICI of 0.015, E50 of 0.014",[0.791],["unspecified"]),
("AUCs were 0.87, 0.96 and 0.99 in the training set UECT and 0.87, 0.97 and 0.98 in the training set CECT, respectively.",[0.87,0.96,0.99,0.87,0.97,0.98],["training"]*6)]
for s,exp,ctx in more3:
    e=extract(s); got=[round(d["value"],3) for d in e]; gc=[d["context"] for d in e]
    print("OK " if (got==exp and gc==ctx) else "BAD",got,gc)
more4=[("the AUC was 0.84 with 1.0 sensitivity and 0.69 specificity.",[0.84]),
("CN classification accuracy, sensitivity, specificity, precision, recall, F1-score, and AUC of 98.03%, 99.04%, 97.03%, 98.00%, 99.20%, 98%, and 98.20%, respectively.",[0.982]),
("an AUC of 0.0.834 and 0.738 for the training and testing cohorts, respectively",[0.738]),
("testing AUC: 0.895 (95% CI: 0.849-0.941)], with DCA confirming 28-34% net benefit improvement",[0.895]),
("the AUC values in the training group and the validation group were 0.926 and 0.835, respectively, after building on the training cohort.",[0.926,0.835]),
("the prediction efficiency (area under the curve) in the training set and internal validation set was 0.917 [95% confidence interval (95%CI): 0.866-0.968] and 0.909 [95%CI: 0.860-0.959], respectively.",[0.917,0.909]),
("sensitivity and specificity are 92.4% and 93.8%, respectively, and the area under the ROC curve (AUC) is 98.3%.",[0.983])]
for s,exp in more4:
    e=extract(s); got=[round(d["value"],3) for d in e]; print("OK " if got==exp else "BAD",got,exp,[d["context"][:3] for d in e])
more5=[("superior performance for the combined approach (AUC: 0.928-0.934) compared to AI alone (AUC: 0.807-0.810).",[0.928,0.934,0.807,0.81]),
("BMI weakly diagnosed OA (ROC-AUC 0.57, PR-AUC 0.812) and only symptomatic OA cases.",[0.57]),
("showing AUC increases of 16%, 2%, and 20%, respectively.",[]),
("AUC improvement of up to approximately 0.10 when applied",[]),
("achieved 0.868±0.123 precision, 0.934±0.024 accuracy, and 0.969±0.022 AUC.",[0.969]),
("with DCA confirming 28-34% net benefit after AUC of 0.81",[0.81])]
for s,exp in more5:
    e=extract(s); got=[round(d["value"],3) for d in e]; print("OK " if got==exp else "BAD",got,exp)
more6=[("The area under the curve, accuracy, sensitivity, and specificity of the model were 0.89 (95% confidence interval: 0.72-1.00), 0.88, 0.78, and 0.90, respectively.",[0.89],None),
("achieving AUC/accuracy/sensitivity of 0.97/0.93/0.84 (training set), 0.78/0.87/0.62 (internal test set), and 0.76/0.77/0.54 (external test set).",[0.97,0.78,0.76],["training","internal","external"]),
("for risk assessment (AUC range 0.59-0.67) and detection (AUC 0.81-0.89)",[0.59,0.67,0.81,0.89],None),
("no difference between the AUCs of the model and readers (P = 0.459, 0.469, 0.738 for radiologist 1, 2 and 3).",[],None),
("In the internal validation and external test sets, AUCs were 0.796 and 0.751, respectively; for subtype, AUCs were 0.771 and 0.738, respectively.",[0.796,0.751,0.771,0.738],["internal","external","external","external"]),
("This model performed better than Iowa regression, AUC Difference 14.4% (95% CI 5-23.7; p = 0.002).",[],None),
("accuracy was 85.3% (AUC = 0.85) and 87% (specificity = 88%, AUC = 0.86)",[0.85,0.86],None)]
for s,exp,ctx in more6:
    e=extract(s); got=[round(d["value"],3) for d in e]; gc=[d["context"] for d in e]
    print("OK " if got==exp and (ctx is None or gc==ctx) else "BAD",got,gc)
more7=[("The corresponding AUC values of SCLC, ADC, and SCC were 0.87, 0.84, and 0.76, respectively.",[0.87,0.84,0.76]),
("achieved 0.9018 ± 0.0452 accuracy, 0.8762 ± 0.0544 MCC, and 0.9463 ± 0.0056 macro area under the receiver operating characteristic curve (AUC).",[0.946]),
("98.05% accuracy (ACC), 98.24% F1 score, and 99.66% area under the curve (AUC) based on X-ray images.",[0.997]),
("The AUC was 0.85 and the mean ADC was 1.2.",[0.85])]
for s,exp in more7:
    e=extract(s); got=[round(d["value"],3) for d in e]; print("OK " if got==exp else "BAD",got,exp)
more8=[("cross-validation AUC > 0.98 in the first cohort.",[]),
("areas under the curves (AUC) of >/=0.885 in the training cohort and >/=0.896 in the validation cohort.",[]),
("The AUC was greater than 0.8, and AUC for IC were all greater than 0.9.",[]),
("a receiver operator characteristic area under the curve of 0.92 or greater across all regions.",[]),
("Partial AUC improved significantly from 0.126 (95% CI = 0.098-0.153) to 0.142 (P = 0.037).",[]),
("the difference in AUC (95% confidence interval) was 0.095 (0.0197, 0.1703) (P = 0.013).",[]),
("AUC = 0.841 with 95% confidence interval (CI: 0.758 approximately 0.925) vs. AUC = 0.682",[0.841,0.682]),
("(C-statistic 0.70, 0.59 to 0.81).",[0.70]),
("an AUC of 0.776 (range: 0.702-0.849, p< 0.0001) in the independent validation set",[0.776]),
("training (accuracy 88%, AUC 0.915, P << 0.01)",[0.915]),
("76% sensitivity and 92% specificity, 0.840 AUC, 0.680 Youden index and 0.826 F score",[0.84]),
("The random forest classifier shows the highest sensitivity, specificity, accuracy, and AUC (0.52, 0.92, 0.73, and 0.72).",[0.72]),
("(AUC, 0.946; 95% CI 0.914-0.979 vs. 0.951; 0.919-0.982, P = 0.664).",[0.946,0.951]),
("good calibration (concordance index (CI) = 0.854 and 0.857, respectively).",[0.854,0.857]),
("In the two validation cohorts, the concordance-index of the model was 0.713 and 0.694.",[0.713,0.694]),
("The AUC of the models in the test set were 0.958/0.965.",[0.958,0.965]),
("The AUC of AP Rad-score, PP Rad-score, and VP Rad-score was 0.778, 0.776, and 0.946 in the training cohort.",[0.778,0.776,0.946]),
("The radiomics model and the pharmacokinetic parameters model yielded AUC values of 0.81 (95% confidence interval [CI]: 0.72 to 0.89) and 0.77 (95% CI: 0.68 to 0.86).",[0.81,0.77]),
("ROC analysis resulted in an AUC of 0.96, 95% specificity and 88% sensitivity.",[0.96]),
("The combined model achieved AUC 0.887 (95% CI 0.846-0.928; sensitivity 87.7%, specificity 84.6%) versus radiomics-only 0.842 and clinical-only 0.723 (DeLong p < 0.001).",[0.887,0.842,0.723]),
("The AUC of CMR was 0.75; DeltaSUV(max), 0.83; RECIST, 0.71.",[0.75,0.83,0.71]),
("The 0.623 + bootstrap method and the area under the curve metric were used.",[]),
("The plasma AUC0-24 was 345 and Cmax 0.85.",[])]
for s,exp in more8:
    e=extract(s); got=[round(d["value"],3) for d in e]; print("OK " if got==exp else "BAD",got,exp, s[:60])
# round 2, development sample 2: values
more9=[("When data were merged through soft voting, DBT key slice image performed best (AUC = 0.89, SE = 0.04).",[0.89]),
("CRP > 10 mg/L had an AUC of 0.78.",[0.78]),
("The AUC of 1234 ng.h/mL was higher.",[]),
("The AUC was 0.94 for active changes, 0.89 for chronic changes and 0.88 for all inflammatory changes.",[0.94,0.89,0.88]),
("The difference in AUC, 0.05, was significant (AUC 0.81 vs 0.76).",[0.81,0.76]),
("The model showed good calibration in the training and test sets (concordance index (CI) = 0.854 and 0.857, respectively).",[0.854,0.857]),
("with an area under receiver operating characteristic curve (AUC), sensitivity, specificity, and accuracy of 0.956 (95% confidence interval [CI], 0.918-0.990), 90.6% (95% CI, 80.5-100), 85.0% (95% CI, 75.0-95.0), and 88.0% (95% CI, 80.0-96.0).",[0.956]),
("our model obtained an accuracy of 78.07%, and AUC, sensitivity, and specificity of 0.8597, 78.80%, and 76.08%, respectively.",[0.86]),
("had an area under the curve (AUC), sensitivity, and specificity of 79.5 %, 93.8 %, 65.2 % on non-expert-TVS; 85.5 %, 84.4 %, 86.5 % on expert-TVS, and 85.4 %, 80.0 %, 88.9 % on MRI.",[0.795,0.855,0.854]),
("Our approach had a sensitivity, a specificity, and an area under the curve (AUC), respectively, of 61.1% (151/247), 93.0% (1053/1132), and 0.898 for 3-h radiographs and 63.4% (196/309), 93.5% (954/1020), and 0.905 for 1-day radiographs.",[0.898,0.905]),
("AUC values of 0.937 (95% Conf. Interval: 0.898-0.975) and 0.876 (0.810-0.943) in internal and external validation sets.",[0.937,0.876]),
("Mengzi achieved the highest AUC of 0.878 (F1-0.764).",[0.878]),
("when varies SI value from 1.0 to 3.0, the maximal area under the curve was 0.81.",[0.81]),
("can improve the AUC score by 7.3%, 0.42% and 3.0% for the spectral images.",[]),
("Our SVM classifier achieved an area under the curve score of 97.04 on the test set.",[0.97]),
("led to good performing models with average 0.82-0.83 area under the curve (AUC) when trained.",[0.82,0.83])]
for s,exp in more9:
    e=extract(s); got=[round(d["value"],3) for d in e]; print("OK " if got==exp else "BAD",got,exp, s[:60])
# round 2: context
ctx9=[("ROC AUC for models A and B were 0.91 and 0.94 in training and 0.82 and 0.72 in validation cohorts.",["training","training","internal","internal"]),
("AUC values of 0.937 (95% CI: 0.898-0.975) and 0.876 (0.810-0.943) in internal and external validation sets, compared to clinical models.",["internal","external"]),
("The integrated FASS achieved high performance (C-index 0.78 and 0.76 in test and external validation cohorts).",["internal","external"]),
("We used internal validation (IV) and external validation (EV). ROC AUC of 0.72 (95% CI: 0.61-0.83) based on IV, and 0.76 (95% CI: 0.70, 0.82) based on EV.",["internal","external"]),
("The AUC in the train group was 0.79 (95% CI: 0.72-0.88).",["training"]),
("We used 5-fold cross-validation. The best AUC was 0.911.",["internal"]),
("Models were trained on 300 patients and tested in an external validation cohort of 100 patients. In the validation cohort, the AUC was 0.81.",["external"]),
("The training cohort had 200 and the validation cohort 100 patients. Results in an external test set are needed. The AUC was 0.81.",["unspecified"]),
("Data from four different institutions were analyzed. The AUC was 0.90.",["unspecified"]),
("Mann-Whitney test was used. The AUC was 0.75.",["unspecified"])]
for s,exp in ctx9:
    got=[d["context"] for d in extract(s)]; print("OK " if got==exp else "BAD",got,exp, s[:60])
# round 3, development sample 3 (control-corpus false positives and lists)
more10=[("AUC, sensitivity, and specificity were compared using Analysis of Variance at a significance level of 5%.",[]),
("(area under the curve: 0.854, 95% confidential interval: 0.767-0.941, P < 0.001)",[0.854]),
("with a change in C index of 0.0 (95% confidence interval: -1.8, 0.5) or of emphysema score",[]),
("difference in C index compared with the GAP gender, age, and physiology model of -0.4 (95% confidence interval: -2.2, 3.4).",[]),
("only slightly improved discrimination (c-statistic = 0.724; delta 0.008).",[0.724]),
("The AUC of FA was 0.970 (95% CI: 0.924, 1.0), respectively. sNfL was correlated with MTRasym (P = 0.043, R = 0.38).",[0.97]),
("higher accuracy (AUC 0.88, 95% CrI 0.77-0.95 vs 0.76, 95% CrI 0.60-0.86)",[0.88,0.76]),
("The 2011 appropriate use criteria (AUC) addressed most studies (98%), more than prior AUC (89%).",[]),
("test AUC of .85 [.73; .97], sensitivity 78%",[0.85]),
("(C-index: 0.26 and 0.26, CI: 0.18-0.34 and 0.18-0.35, respectively)",[0.26,0.26]),
("slightly better (i.e. AUC values: 0.02 units higher) than that of the observer",[]),
("strong performance (area under the receiver operating characteristics curve only varied 4%).",[]),
("For the MMG measurement, the area under the receiver operating characteristic was 0.835.",[0.835]),
("ROC analysis showed that the cutoff point and AUC of M/S value were 1.94 and 0.709, respectively.",[0.709]),
("the accuracy, area under the curve, and geometric mean values were 92.1%, 93.2%, and 76.8% for Model 1, 91.3%, 93%, and 77.6% for Model 2, respectively.",[0.932,0.93]),
("KEY POINTS: * The area under the receiver operating characteristic (AUROC) curve, sensitivity, and specificity of our model were 0.914, 83.2%, and 89.2%, respectively.",[0.914])]
for s,exp in more10:
    e=extract(s); got=[round(d["value"],3) for d in e]; print("OK " if got==exp else "BAD",got,exp, s[:60])
# round 4: cases from development sample 4 only
more11=[("EDT [area under the ROC curve (AUC), 0.85; CI: 0.76-0.94; p 0.001], BNP (AUC, 0.83; CI: 0.75-0.91; p 0.001) and age",[0.85,0.83]),
("SYNTAX and GRACE score presented similar C-statistic of 0.80 (95% IC: 0.70 - 0.92) and 0.89 (95% IC 0.81 - 0.96), respectively - p = 0.19.",[0.8,0.89]),
("The AUC mSCORE was 0.798 (CI 95%: 0.752 to 0.844) and AUC mREGICOR 0.741 (95% CI; 0.691 to 0.792).",[0.798,0.741]),
("The area under the curve (AUC) per patient/examination/lesion was 0.947 [0.927-1]/0.965 [0.917-1]/0.957 [0.928-0.987] for PET/MRI",[0.947,0.965,0.957]),
("associated with an area under the receiver operating characteristic (AUROC) of 0.845 (0.797-0.892, p < 0.001)",[0.845]),
("The difference in AUC between the two modalities was not statistically significant (Z=0.82; P=0.68).",[]),
("superior to breast PD% (AUC: 0.59, STD: 0.03), their combination has better performance (AUC: 0.85, STD: 0.02, p < 0.001).",[0.59,0.85]),
("model trained on the discovery cohort, with an AUC of 0.833 (0.693-0.973; 95% CI) and a sensitivity of 0.894",[0.833]),
("the model showed area under the receiver operating characteristic curve (AUC) values of 0.987 (accuracy = 0.939), 0.969 (accuracy = 0.914), and 0.959 (accuracy = 0.912) for the training, validation, and test sets, respectively",[0.987,0.969,0.959]),
("The combined model outperformed both (AUC gain + 2.4% [vs radiomics], p < 0.001; + 1.7% [vs human reading], p = 0.0025).",[]),
("AUC values of the combined model were 0.88 (95% confidence interval [CI]: 0.74, 1) for RTK",[0.88]),
("best aggregated area under the curve (AUC) with a 20% improvement upon the SAE and SDAE (AUC: 0.78 to 0.94, AP: 0.66 to 0.86)",[0.78,0.94]),
("with a cross-validation AUC and success rate of 79.84% and 80.19% respectively",[0.798]),
("Taking BI-RADS 4B as a cutoff value, the sensitivity, specificity, area under the receiver operating characteristic curve (AUC), positive and negative predictive values, and odds ratio were 82.98%,41.67%,0.62,84.78%,38.46% and 3.48, respectively.",[0.62]),
("the AUC value and average precision of the final model were 0.903 and 0.911 in the testing cohort, respectively.",[0.903]),
("worse than 2D for microcalcification detection (AUC2D = 0.974, AUCDBT = 0.838, p < 0.0001)",[0.974,0.838]),
("with an area under the ROC of 0.87 for F3 or above and of 0.96 for F4.",[0.87,0.96]),
("achieving concordance indexes of 0.729, 0.718, and 0.731 in the training, internal, and external validation",[0.729,0.718,0.731])]
for s,exp in more11:
    e=extract(s); got=[round(d["value"],3) for d in e]; print("OK " if got==exp else "BAD",got,exp, s[:60])
# round 5: cases from development sample 5 only
more12=[("docetaxel led to a diminution of vascular parameters at W (+6) (-46 % for peak, -55 % for AUC -31 % compared to W (0))",[]),
("Medullary PI (OR = 0.78) and AUC (OR = 1.00) predicted CKD progression.",[]),
("The AUC for all metrics was close to 0.5, and no threshold could be extracted.",[]),
("with an area under the curve (AUC) of 0.860 and a 95% confidence interval (CI) ranging from 0.788 to 0.926",[0.86]),
("The AUC and PI in CEUS were significantly correlated with US (rAUC=0.832, rPI=0.809, P<0.01).",[]),
("the area under the curve value of WHR was significantly larger than those of BMI (difference between area: 0.102, 95% confidence interval: 0.031, 0.173)",[]),
("[pooled AUC difference: 2.0 vs. 0.5 mSv, 0.017 (95% CI: -0.016, 0.050)].",[]),
("to test the null hypothesis that the area under the curve is less than or equal to 0.65, with a one-sided type I error rate of 10%.",[]),
("Diagnostic performance was assessed using the area under the ROC curve (AUC) with 95% confidence interval (95%-CI).",[]),
("Model A yielded a sensitivity, specificity, and AUC of 35.90% (21.20,52.80), 94.44% (84.60, 98.80), and 0.731 (0.629, 0.818).",[0.731]),
("using a score called the concordance index (C-index): 0.50 means that the model is no better than a coin toss, 1.00 means it is always right",[]),
("the models showed consistent improvements in AUC ranging from 0.02 to 0.05 (all P > 0.05)",[]),
("The individualized CNN with an AUC of mean (SD) 0.85(0.04) outperformed the generalized one [ AUC = 0.78(0.06) , p = 0.004 ].",[0.85,0.78]),
("The AUC for s and k in venous phase MRI was 0.76 (cutoff = 0.35, sensitivity = 0.71, specificity = 0.85) (p > 0.05)",[0.76]),
("a minimum 3.2% improvement in METEOR and a 4.22% AUC gain over classification SOTA are achieved",[]),
("C-reactive protein >/=13 mg/ dL (c=0.82 in the development cohort, c=0.93 in the validation cohort).",[0.82,0.93]),
("The time-dependent receiver operating characteristic for the CN2 subtype was 0.80 (95% CI: 0.74-0.85) for survival at 1 year",[0.8]),
("The AUC improved from 0.75 to 0.82 (P = .02).",[0.75,0.82])]
for s,exp in more12:
    e=extract(s); got=[round(d["value"],3) for d in e]; print("OK " if got==exp else "BAD",got,exp, s[:60])
