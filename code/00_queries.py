"""Search strategies (fixed; reported verbatim in Supplement)."""
AI = ('("Artificial Intelligence"[MeSH] OR "Deep Learning"[MeSH] OR "Machine Learning"[MeSH] OR '
      '"Neural Networks, Computer"[MeSH] OR "artificial intelligence"[tiab] OR "deep learning"[tiab] OR '
      '"machine learning"[tiab] OR "neural network*"[tiab] OR "radiomic*"[tiab] OR "random forest"[tiab] OR '
      '"support vector machine*"[tiab] OR "gradient boosting"[tiab] OR "XGBoost"[tiab] OR "transformer"[tiab])')
IMG = ('("Radiography"[MeSH] OR "Tomography, X-Ray Computed"[MeSH] OR "Magnetic Resonance Imaging"[MeSH] OR '
       '"Ultrasonography"[MeSH] OR "Mammography"[MeSH] OR "Positron-Emission Tomography"[MeSH] OR '
       '"Radiology"[MeSH] OR "Diagnostic Imaging"[MeSH:noexp] OR radiolog*[tiab] OR "computed tomography"[tiab] OR '
       '"CT"[tiab] OR "magnetic resonance"[tiab] OR "MRI"[tiab] OR mammogra*[tiab] OR radiograph*[tiab] OR '
       '"chest x-ray"[tiab] OR ultrasound[tiab] OR ultrasonograph*[tiab] OR "PET"[tiab] OR "positron emission"[tiab])')
AUCQ = ('("AUC"[tiab] OR "AUCs"[tiab] OR "AUROC"[tiab] OR "area under the curve"[tiab] OR "area under the receiver"[tiab] OR '
        '"area under the ROC"[tiab] OR "c-statistic"[tiab] OR "c statistic"[tiab] OR "c-index"[tiab] OR "concordance index"[tiab])')
EXCL = ('NOT (Comment[pt] OR Editorial[pt] OR Letter[pt] OR Erratum[pt] OR News[pt] OR "Retraction of Publication"[pt] OR '
        '"Published Erratum"[pt])')
NOTHUMAN = 'NOT (animals[mh] NOT humans[mh])'
AI_CORPUS = f'{AI} AND {IMG} AND {AUCQ} {EXCL} {NOTHUMAN}'
CTRL_CORPUS = f'{IMG} AND {AUCQ} NOT {AI} {EXCL} {NOTHUMAN}'
YEARS = range(2012, 2027)
