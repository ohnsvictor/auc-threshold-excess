"""Rule-based extraction of AUC values from abstracts.

Each extracted value carries: the value, decimals as written, metric type (roc/cindex),
whether it was given as a percentage, validation context, comparator role, and flags
(range endpoint, possible CI, delta). Values that are confidence-interval bounds,
differences (delta AUC), P values or other metrics are excluded. The rules are fixed
before the analysis and are validated against double human extraction.
"""
import re

# ---------- normalisation ----------
def normalise(t):
    t = t.replace("·", ".").replace("‧", ".")          # Lancet mid-dot decimals
    t = re.sub(r"[‐-―−]", "-", t)                  # dashes / minus
    t = t.replace(" ", " ").replace(" ", " ")
    t = re.sub(r"(?<=\d),(?=\d{2,3}\b)(?![\d,]*\s*(?:patients|cases|images))", ".", t) if re.search(r"\b0,\d{2,3}\b", t) else t
    return t

# ---------- metric mentions ----------
METRIC = re.compile(
    r"(?P<m>"
    r"\bAUROCs?\b|\bAUCROC\b|\bAUC[- ]?ROCs?\b|\bROC[- ]?AUCs?\b|\bAU-?ROCs?\b|"
    r"\bAUCs?\b(?![- ]?PR\b)(?!\s*\(?\s*0?-?\s*(?:t|inf|24|48|last|\d+\s*h))|"
    r"\bareas? under (?:the )?(?:receiver[- ]operat(?:ing|or)[- ]characteristics?(?: \(ROC\))? |ROC |summary receiver[- ]operating[- ]characteristic )?curves?(?: \((?:AUC|AUROC|AUCs|ROC-AUC)\))?|"
    r"\bAUC values?\b|"
    r"\b[Cc][- ]?statistics?\b|\b[Cc][- ]?index(?:es)?\b|\bconcordance (?:index|statistic)\b|\bC-?indices\b|\bHarrell'?s C\b"
    r")"
)
EXCLUDE_METRIC = re.compile(r"\b(AUPRC|AUC[- ]?PR|PR[- ]?AUC|precision[- ]recall)\b", re.I)
PK_CONTEXT = re.compile(
    r"(pharmacokinetic|plasma concentration|serum concentration|Cmax|C\(max\)|Tmax|half-life|ng[·.]?h|mg[·.]?h|µg|ug[·.]?h|"
    r"h[·.]?ng|mmol[·.]?h|min[·.]?mg|dose[- ]normali[sz]ed|exposure|bioavailab|time[- ](?:signal[- ])?intensity curve|"
    r"enhancement curve|concentration[- ]time|glucose|insulin|tolerance test|OGTT)", re.I)

# stop words: another metric starts -> values after it no longer belong to the AUC
STOP = re.compile(
    r"\b(sensitivit|specificit|accurac|precision|recall|F1|F-score|F-measure|Dice|DSC|kappa|PPV|NPV|"
    r"positive predictive|negative predictive|ICC|intraclass|correlation|Pearson|Spearman|\br\s*=|R2|R\^2|Brier|"
    r"calibration slope|hazard ratio|odds ratio|\bHR\b|\bOR\b|MAE|RMSE|mean absolute|IoU|Jaccard|\bmAP\b|"
    r"\bAP\b|AUPRC|NRI|IDI|net reclassification|Youden|cut-?off|threshold|likelihood ratio|detection rate|"
    r"false[- ]positive|true[- ]positive|FROC|CPM|Hausdorff|error|loss|recall rate|TPR|FPR|"
    r"agreement|weighted kappa|Cohen|SUV|ADC|HU\b|Hounsfield)", re.I)

NUM = re.compile(r"(?<![\w.\d/])(?P<n>(?:0?\.\d{1,4}|1\.0{1,4}|1(?![\d.])|\d{1,3}(?:\.\d{1,3})?(?=\s?%)))(?P<pct>\s?%)?(?![\d])")
DELTA_BEFORE = re.compile(
    r"(differen\w*|increase[sd]?|improve(?:d|ment|s)?|decrease[sd]?|gain(?:ed|s)?|delta|Δ|change[sd]?|reduc\w*|drop(?:ped|s)?|rose|declin\w*|"
    r"increment\w*|ΔAUC|dAUC)\s*(?:in (?:the )?AUC\s*)?(?:of|by|was|were|=|:|,)?\s*(?:\(?\s*)?$|\bby\s*$", re.I)
P_BEFORE = re.compile(r"(\bP\s*[<=>≤≥]\s*$|\bp\s*[<=>≤≥]\s*$|\bP[- ]value\w*\s*(?:of|=|<|>)?\s*$|\bα\s*=\s*$)", re.I)
CI_KEY = re.compile(r"(\bCI\b|confidence interval|credible interval|\bIQR\b|interquartile|±|\bSD\b|standard deviation|\bSE\b)", re.I)

# ---------- context ----------
CTX = [
    ("external", re.compile(r"\b(external(?:ly)?|independent (?:external |test |validation )?(?:test|validation|cohort|data ?set|set)|"
                            r"out-of-(?:distribution|institution|sample)|multi-?(?:center|centre|institutional) (?:test|validation)|"
                            r"separate institution|other (?:hospital|center|centre|institution)s?|prospective (?:test|validation)|"
                            r"temporal(?:ly)? (?:validation|test|independent)|geographic\w* validation)", re.I)),
    ("training", re.compile(r"\b(training|train(?:ing)? set|derivation|development (?:set|cohort|dataset)|discovery (?:set|cohort)|primary cohort)\b", re.I)),
    ("internal", re.compile(r"\b(internal(?:ly)?(?: validation| test)?|validation (?:set|cohort|dataset|group)|test(?:ing)? (?:set|cohort|dataset|group)|"
                            r"hold-?out|held-?out|cross-?validat\w*|\d+-fold|bootstrap\w*|tuning set|validation\b|test\b)", re.I)),
]
COMPARATOR = re.compile(r"\b(radiologist\w*|reader\w*|resident\w*|expert\w*|clinician\w*|physician\w*|human|visual|subjective|"
                        r"clinical (?:model|factors?|variables|nomogram|score)|PI-?RADS|BI-?RADS|LI-?RADS|Lung-?RADS|TI-?RADS|O-?RADS|"
                        r"conventional|traditional|semantic|guideline|Brock|Fleischner|ASPECTS|Gleason|PSA|biomarker|"
                        r"(?:without|unaided|unassisted|before AI|no AI))", re.I)
COMBINED = re.compile(r"\b(combined|nomogram|integrat\w*|fusion|hybrid|joint|clinical-radiomic\w*|radiomics-clinical|"
                      r"with (?:AI|the model|assistance)|AI-assisted|assisted|aided)\b", re.I)


def sentences(t):
    return re.split(r"(?<=[.;!?])\s+(?=[A-Z(\[])", t)


def ctx_hits(sent):
    """Context keyword hits, merged so that 'external validation cohort' counts once as external."""
    hits = []
    for name, rx in CTX:
        for m in rx.finditer(sent):
            hits.append((m.start(), m.end(), name))
    prio = {"external": 0, "training": 1, "internal": 2}
    hits.sort(key=lambda h: (h[0], prio[h[2]]))
    clean = []
    for h in hits:
        if clean and h[0] <= clean[-1][1] + 1:
            # adjacent/overlapping: keep the higher-priority label, extend the span
            keep = clean[-1] if prio[clean[-1][2]] <= prio[h[2]] else h
            clean[-1] = (clean[-1][0], max(clean[-1][1], h[1]), keep[2])
            continue
        clean.append(h)
    return clean


def classify_context(sent, pos_in_sent, ordered=None):
    if ordered is not None:
        return ordered
    hits = ctx_hits(sent)
    right = [(h[0] - pos_in_sent, h[2]) for h in hits if h[0] >= pos_in_sent]
    if right and right[0][0] < 30:
        return right[0][1]
    left = [(pos_in_sent - h[1], h[2]) for h in hits if h[1] <= pos_in_sent and pos_in_sent - h[1] < 140]
    if left:
        return min(left)[1]
    return right[0][1] if right and right[0][0] < 60 else "unspecified"


def respectively_map(sent, n_values):
    """'AUCs of a, b and c in the training, internal and external sets, respectively' -> ordered contexts."""
    if "respectively" not in sent.lower() or n_values < 2:
        return None
    names = [h[2] for h in ctx_hits(sent)]
    return names if len(names) == n_values else None


def extract(text):
    """Return list of dicts, one per AUC value found in text."""
    out = []
    t = normalise(text)
    if not t:
        return out
    for sent in sentences(t):
        if EXCLUDE_METRIC.search(sent) and not METRIC.search(EXCLUDE_METRIC.sub("", sent)):
            continue
        mets = list(METRIC.finditer(sent))
        if not mets:
            continue
        sent_vals = []
        for k, mm in enumerate(mets):
            mtype = "cindex" if re.search(r"c[- ]?(?:statistic|index)|concordance|indices|Harrell", mm.group(0), re.I) else "roc"
            ctx_before = sent[max(0, mm.start() - 80): mm.start()]
            ctx_after = sent[mm.end(): mm.end() + 60]
            if mtype == "roc" and (PK_CONTEXT.search(ctx_before) or PK_CONTEXT.search(ctx_after)):
                continue
            if re.match(r"\s*(?:\(?\s*0?\s*-\s*(?:t|inf|∞|\d+)|\s*\d+\s*(?:h|hr|min))", ctx_after):  # AUC0-24h etc
                continue
            start = mm.end()
            end_next = mets[k + 1].start() if k + 1 < len(mets) else len(sent)
            stop = STOP.search(sent, start, end_next)
            end = min(end_next, stop.start() if stop else len(sent), start + 260)
            window = sent[start:end]
            # value written immediately before the metric: "achieved 0.92 AUC"
            pre = re.search(r"(?<![\w.\d])(0?\.\d{1,4}|1\.0{1,4})\s*$", sent[max(0, mm.start() - 12): mm.start()].rstrip(" (="))
            cands = []
            if pre and not NUM.search(window[:25]):
                cands.append((mm.start() - (len(sent[:mm.start()].rstrip(" (=")) - pre.start() - max(0, mm.start() - 12)) , pre.group(1), None, True))
            nums = list(NUM.finditer(window))
            skip = 0          # number of following values to skip as CI bounds
            prev_end = 0
            for j, nm in enumerate(nums):
                s_abs = start + nm.start()
                raw, pct = nm.group("n"), nm.group("pct")
                inter = window[prev_end:nm.start()]
                before = sent[max(0, s_abs - 40): s_abs]
                after = window[nm.end(): nm.end() + 25]
                prev_end = nm.end()
                # '95% CI' / '95% confidence interval' -> not a value; next two numbers are bounds
                if pct and re.match(r"\s*(?:CI|C\.I\.|confidence|credible|Bayesian)", after, re.I):
                    skip = 2; continue
                if CI_KEY.search(inter):
                    skip = 1 if re.search(r"±|\bSD\b|standard deviation|\bSE\b", inter) else 2
                if skip:
                    skip -= 1
                    if re.search(r"[)\];]|\bvs\b|versus", inter) and not CI_KEY.search(inter):
                        skip = 0
                    else:
                        continue
                # bare bracketed range right after a value: 'AUC 0.85 (0.80-0.90)' / '[0.80, 0.90]'
                if j > 0 and re.fullmatch(r"\s*[\(\[]\s*", inter) and re.match(r"\s*(?:-|to|,)\s*\.?\d", after):
                    skip = 1; continue
                if P_BEFORE.search(before):
                    continue
                if DELTA_BEFORE.search(before[-30:]):
                    continue
                if pct:
                    v = float(raw) / 100.0
                    dec = (len(raw.split(".")[1]) if "." in raw else 0) + 2
                elif raw == "1":
                    v, dec = 1.0, 0
                else:
                    v = float("0" + raw if raw.startswith(".") else raw)
                    dec = len(raw.split(".")[1])
                if not (0.0 <= v <= 1.0) or (pct and v < 0.3):
                    continue
                if re.match(r"\s*(?:mm|cm|ml|mL|mg|g\b|kg|s\b|sec|min|h\b|hours?|days?|years?|Gy|mSv|T\b|kV|mAs|fold|times)", after):
                    continue
                rng = bool(re.search(r"(?:rang\w*|between)\s*(?:from\s*)?(?:of\s*)?$", window[:nm.start()][-25:])) or \
                      bool(j > 0 and re.fullmatch(r"\s*(?:to|-|and)\s*", inter) and re.search(r"rang\w*|between", window[:nm.start()][-45:]))
                cands.append((s_abs, raw + (pct or ""), (v, dec, bool(pct), rng), False))
            for s_abs, raw, info, is_pre in cands:
                if is_pre:
                    v = float(raw if not raw.startswith(".") else "0" + raw); dec = len(raw.split(".")[1]); pct = False; rng = False
                else:
                    v, dec, pct, rng = info
                sent_vals.append(dict(raw=raw, value=v, decimals=dec, pct=pct, range_endpoint=rng, metric=mtype,
                                      pos=s_abs, metric_text=mm.group(0), sentence=sent))
        # contexts
        ordered = respectively_map(sent, len(sent_vals))
        for i, d in enumerate(sent_vals):
            d["context"] = classify_context(sent, d["pos"], ordered[i] if ordered else None)
            near = sent[max(0, d["pos"] - 90): d["pos"] + 40]
            d["role"] = "combined" if COMBINED.search(near) else ("comparator" if COMPARATOR.search(near) else "proposed")
            d["leading_zero"] = not d["raw"].startswith(".")
            out.append(d)
    # de-duplicate identical value at identical position
    seen, res = set(), []
    for d in out:
        key = (d["pos"], d["raw"], d["sentence"][:40])
        if key in seen:
            continue
        seen.add(key); res.append(d)
    return res


SAMPLE_RX = re.compile(r"(?<![\d.])(\d{1,3}(?:,\d{3})+|\d+)\s+(?:consecutive\s+|eligible\s+|adult\s+|pediatric\s+|female\s+|male\s+)?"
                       r"(patients|participants|subjects|individuals|women|men|children|cases|lesions|nodules|tumou?rs|"
                       r"images|scans|examinations|exams|radiographs|studies|slices|mammograms|volumes)\b", re.I)


def sample_size(text):
    pts, imgs = 0, 0
    for m in SAMPLE_RX.finditer(normalise(text)):
        n = int(m.group(1).replace(",", ""))
        if m.group(2).lower() in ("images", "scans", "examinations", "exams", "radiographs", "slices", "mammograms", "volumes", "studies"):
            imgs = max(imgs, n)
        else:
            pts = max(pts, n)
    return pts or None, imgs or None
