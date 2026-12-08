"""Rule-based extraction of AUC values from abstracts (v1).

Approach: (1) normalise the sentence; (2) mask everything that is a number but not an AUC point
estimate (CI/IQR bounds, SD/SE, P values, AUC differences, quantities with units); (3) for each AUC
metric mention, read the numbers that remain in its window (until the next metric, a stop word for
another performance measure, or 260 characters); (4) assign validation context and role.
Rules are fixed before analysis and validated against double human extraction.
"""
import re

N = r"(?:0?\.\d{1,4}|1\.0{1,4}|\d{1,3}(?:\.\d{1,3})?\s?%)"


def normalise(t):
    t = t.replace("·", ".").replace("‧", ".")
    t = re.sub(r"[‐-―−]", "-", t)
    t = t.replace(" ", " ").replace(" ", " ")
    t = re.sub(r"\+\s*/\s*-|\+-", "±", t)
    t = re.sub(r"\b0,(\d{2,4})\b", r"0.\1", t)          # decimal comma
    return t


METRIC = re.compile(
    r"\bAUROCs?\b|\bAUCROC\b|\bAUC[- ]?ROCs?\b|\bROC[- ]?AUCs?\b|\bAU-?ROCs?\b|"
    r"(?<![Pp]R[- ])(?<![Pp]R)\bAUCs?\b(?![- ]?PRs?\b)|"
    r"(?i:\bareas? under (?:the )?(?:receiver[- ]operat(?:ing|or)(?:[- ]characteristics?)?(?: \(ROC\))? |ROC |summary receiver[- ]operating[- ]characteristic )?curves?(?: \((?:AUC|AUROC|AUCs|ROC-AUC|AUC-ROC)\))?)|"
    r"\b[Cc][- ]?statistics?\b|\b[Cc][- ]?index(?:es)?\b|(?i:\bconcordance) (?:index|statistic)\b|\b[Cc]-?indices\b|\bHarrell'?s C\b"
)
PK_CONTEXT = re.compile(
    r"(pharmacokinetic|plasma concentration|serum concentration|Cmax|C\(max\)|Tmax|half-life|ng[.]?h|mg[.]?h|µg|ug[.]?h|"
    r"h[.]?ng|mmol[.]?h|min[.]?mg|dose[- ]normali[sz]ed|bioavailab|time[- ](?:signal[- ])?intensity curve|"
    r"enhancement curve|concentration[- ]time|glucose|insulin|tolerance test|OGTT|AUC\s*\(?\s*0\s*-)", re.I)
STOP_WORDS = re.compile(
    r"\b(sensitivit|specificit|accurac|precision|recall|F1|F-score|F-measure|Dice|kappa|positive predictive|negative predictive|"
    r"intraclass|correlation|Pearson|Spearman|Brier|calibration slope|hazard ratio|odds ratio|mean absolute|Jaccard|"
    r"net reclassification|Youden|cut-?off|threshold|likelihood ratio|detection rate|false[- ]positive|true[- ]positive|"
    r"Hausdorff|error|recall rate|agreement|Cohen|average precision|net benefit|decision curve|Hosmer|calibration)", re.I)
STOP_ABBR = re.compile(r"\b(BA|PRE|BACC|bACC|PR-?AUCs?|AUC-?PRs?|MCC|ICI|E50|E90|Emax|AIC|BIC|TNR|FNR|MAD|ECE|PPV|NPV|DSC|ICC|OR|HR|MAE|RMSE|IoU|mAP|AP|NRI|IDI|FROC|CPM|TPR|FPR|R2|AUPRC|ACC|SEN|SPE|r\s*=)\b")
NUM = re.compile(r"(?<![\w.\d/])(?P<n>0?\.\d{1,4}|1\.0{1,4}|\d{1,3}(?:\.\d{1,3})?(?=\s?%))(?P<pct>\s?%)?(?![\d])(?!\.\d)")
UNITS = r"(?:mm|cm|ml|mL|mg|g\b|kg|s\b|sec|min|h\b|hours?|days?|months?|years?|Gy|mSv|T\b|kV|mAs|fold|times|points?)"

MASKS = [
    re.compile(rf"\b[Pp]\s*(?:-?\s*values?\s*)?(?:[<=>≤≥]|of|was|were)\s*{N}(?:\s*(?:,|and)\s*(?:and\s*)?[<=>≤≥]?\s*{N})*"),                                  # P values
    re.compile(rf"(?:9[05]\s?%\s*)?(?:CI|C\.I\.|CIs|confidence intervals?|credible intervals?|IQR|interquartile range)(?:\s*[\(\[](?:CI|95\s?%\s*CI)[\)\]])?\s*[:=,]?\s*(?:of\s*)?[\[(]?\s*{N}\s*(?:-|to|,|;)\s*{N}\s*[\])]?", re.I),
    re.compile(rf"\b(?:CI|C\.I\.)\s*[:=]\s*{N}"),                                                             # 'CI = 0.69'
    re.compile(r"9[05]\s?%\s*(?:CI|C\.I\.|CIs|confidence intervals?|credible intervals?)", re.I),           # CI header
    re.compile(rf"(?<=\d)(\s*[\(\[]\s*{N}\s*(?:-|to|,)\s*{N}\s*[\)\]])"),
    re.compile(rf"(?<=\d)(\s*[\(\[]\s*range\s*[:,]?\s*{N}\s*(?:-|to|,)\s*{N}\s*[\)\]])", re.I),                                      # bare bracketed CI
    re.compile(rf"(?<=\d)(\s*,\s*{N}\s*-\s*{N}(?=\s*[\),;]))"),                                                 # '0.85, 0.80-0.90)'
    re.compile(rf"±\s*{N}|\b(?:SD|SE|s\.d\.|standard deviation|standard error)\s*(?:of|=|:|,)?\s*{N}"),
    re.compile(rf"(?:ΔAUC|delta[- ]?AUC|dAUC|Δ)\s*(?:of|was|were|=|:|,)?\s*[+-]?\s*{N}", re.I),
    re.compile(rf"(?:differen\w*|increase[sd]?|improve(?:d|ment|ments|s)?|decrease[sd]?|gain(?:ed|s)?|change[sd]?|reduc\w*|drop(?:ped|s)?|declin\w*|increment\w*|rose|fell|boost\w*)"
               rf"(?:\s+in\s+(?:the\s+)?(?:AUCs?|areas? under the curve))?\s*(?:of|by|was|were|=|:|,)?\s*(?:(?:approximately|about|up to|nearly|almost|around|over)\s*)*[+-]?\s*{N}(?:\s*(?:,|and|or)\s*(?:and\s*)?[+-]?{N})*", re.I),
    re.compile(rf"\bby\s+[+-]?{N}"),
    re.compile(rf"{N}\s*{UNITS}"),
    re.compile(rf"{N}(?:\s*(?:,|and|or)\s*{N})*\s*(?:sensitivit\w*|specificit\w*|accurac\w*|precision|recall|F1|PPV|NPV|"
               rf"positive predictive|negative predictive|kappa|Dice|agreement|net benefit|reduction|increase)", re.I),

    re.compile(r"\b\d+(?:\.\d+)?\s*-?\s*(?:year|month|day|week|fold)s?\b", re.I),
]


def mask(s):
    m = list(s)
    for rx in MASKS:
        for x in rx.finditer(s):
            a, b = x.span(1) if rx.groups and x.group(1) is not None else x.span()
            for i in range(a, b):
                if m[i] not in " ":
                    m[i] = "#"
    out = "".join(m)
    # brackets that now contain only masked material become fully masked
    out = re.sub(r"[\(\[]\s*(?:#[#\s,;:]*)?[\)\]]?(?<=[#\)\]])", lambda x: "#" * len(x.group(0)), out)
    return out


def parse_num(raw, pct):
    if pct:
        return float(raw) / 100.0, (len(raw.split(".")[1]) if "." in raw else 0) + 2
    return float("0" + raw if raw.startswith(".") else raw), len(raw.split(".")[1])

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


RIGHT_OK = re.compile(r"[\s#,;:]*(?:\(\s*(?:the\s+|an?\s+)?|\b(?:in|on|for|within|across|using|from|at)\b[^.;()]{0,30})", re.I)


def classify_context(sent, pos, end=None, prev_end=0, ordered=None, msk=None):
    """Context of the value at sent[pos:end].
    1) keyword right after the value introduced by a preposition or bracket ('0.83 in the external cohort');
    2) keyword between the previous value and this one ('..., external validation AUC = 0.926');
    3) nearest keyword to the left anywhere in the sentence; 4) unspecified."""
    if ordered is not None:
        return ordered
    end = end if end is not None else pos
    hits = ctx_hits(sent)
    for h in hits:
        if h[0] >= end and h[0] - end <= 50 and RIGHT_OK.fullmatch((msk or sent)[end:h[0]]):
            return h[2]
        if h[0] >= end:
            break
    mid = [h for h in hits if h[0] >= prev_end and h[1] <= pos]
    if mid:
        return mid[-1][2]
    if len({h[2] for h in hits}) == 1:
        return hits[0][2]
    left = [h for h in hits if h[1] <= pos]
    if left:
        return left[-1][2]
    return "unspecified"


def respectively_map(sent, n_values):
    """'AUCs of a, b and c in the training, internal and external sets, respectively' -> ordered contexts."""
    if "respectively" not in sent.lower() or n_values < 2:
        return None
    hits = ctx_hits(sent)
    for cut in (0, first_metric(sent)):
        names = [h[2] for h in hits if h[0] >= cut]
        if len(names) == n_values:
            return names
    return None


def first_metric(sent):
    m = METRIC.search(sent)
    return m.start() if m else 0



def extract(text):
    """Return list of dicts, one per AUC value found in text."""
    out = []
    t = normalise(text or "")
    for sent in sentences(t):
        mets = list(METRIC.finditer(sent))
        if not mets:
            continue
        msk = mask(sent)
        found = {}
        for k, mm in enumerate(mets):
            mtype = "cindex" if re.search(r"c[- ]?(?:statistic|index)|concordance|indices|Harrell", mm.group(0), re.I) else "roc"
            if mtype == "roc" and PK_CONTEXT.search(sent[max(0, mm.start() - 80): mm.end() + 60]):
                continue
            start = mm.end()
            end_next = mets[k + 1].start() if k + 1 < len(mets) else len(sent)
            stops = [x.start() for x in (STOP_WORDS.search(sent, start, end_next), STOP_ABBR.search(sent, start, end_next)) if x]
            end = min([end_next, start + 260] + stops)
            # 'accuracy/AUC of 0.79/0.84' or 'AUC/accuracy 0.84/0.79'
            back = re.search(r"((?:[\w-]+\s*/\s*)+)$", sent[:mm.start()])
            fwd = re.match(r"((?:\s*/\s*[\w-]+)+)", sent[mm.end():])
            if back or fwd:
                idx = len(re.findall(r"/", back.group(1))) if back else 0
                if fwd:
                    end = max(end, min(len(sent), mm.end() + fwd.end() + 60))
                off = mm.end() + (fwd.end() if fwd else 0)
                n_names = idx + 1 + (len(re.findall(r"/", fwd.group(1))) if fwd else 0)
                groups = [g for g in re.finditer(rf"({N})((?:\s*/\s*{N})+)", msk[off:]) if len(re.findall(N, g.group(0))) == n_names]
                if groups:
                    for g in groups:
                        parts = list(re.finditer(N, g.group(0)))
                        p = parts[idx]
                        raw = p.group(0).replace(" ", "")
                        found[off + g.start() + p.start()] = (raw.rstrip("%"), raw.endswith("%"), mtype, mm, False, off + g.end())
                    continue
            # value immediately before the metric: 'achieved 0.94 AUC', '(0.824 vs 0.752 AUC)'
            pre = re.search(r"(?<![\w.\d])(0?\.\d{1,4}|1\.0{1,4}|\d{1,3}(?:\.\d{1,3})?\s?%)[\s#]*"
                            r"(?:(?:macro|micro|mean|average|averaged|weighted|overall|pooled)[- ]?(?:averaged?|average)?\s*)?$",
                            msk[max(0, mm.start() - 45): mm.start()], re.I)
            if pre and len(pre.group(0)) - len(pre.group(1)) <= 30:
                pos = max(0, mm.start() - 45) + pre.start(1)
                rawp = pre.group(1).replace(" ", "")
                found.setdefault(pos, (rawp.rstrip("%"), rawp.endswith("%"), mtype, mm, False))
            win = msk[start:end]
            nums = list(NUM.finditer(win))
            # 'accuracy, sensitivity, ... and AUC of a, b, ..., respectively' -> take the AUC position only
            if "respectively" in sent.lower():
                seg_start = max([0] + [x.end() for x in NUM.finditer(msk[:mm.start()])])
                seg = sent[seg_start:mm.start()]
                fs = [x.start() for x in (STOP_WORDS.search(seg), STOP_ABBR.search(seg)) if x]
                first_after = NUM.search(msk, mm.end())
                seg2 = sent[mm.end(): first_after.start() if first_after else len(sent)]
                fwd_list = bool(re.match(r"\s*(?:\([^)]*\))?\s*(?:,|and)\s*", seg2)) and bool(STOP_WORDS.search(seg2) or STOP_ABBR.search(seg2))
                if fwd_list and not (fs and not re.search(r"\d\.\d|\d\s?%", seg[min(fs):])):
                    fs, seg = [0], ""
                if fs and not re.search(r"\d\.\d|\d\s?%", seg[min(fs):]):
                    lt = re.sub(r",\s*and\b", ",", seg[min(fs):])
                    idx = len(re.findall(r",|\band\b|/", lt))
                    lstart = first_after.start() if (fwd_list and first_after) else start
                    win_all = msk[lstart:min(len(sent), lstart + 300)]
                    nums_all = list(NUM.finditer(win_all))
                    if idx < len(nums_all):
                        nm = nums_all[idx]
                        found.setdefault(lstart + nm.start(), (nm.group("n"), bool(nm.group("pct")), mtype, mm, False))
                    continue
            last_pct_end = None
            for j, nm in enumerate(nums):
                raw, pct = nm.group("n"), bool(nm.group("pct"))
                if pct:
                    near_metric = j == 0 and nm.start() <= 40
                    continues = last_pct_end is not None and re.fullmatch(r"[\s#,;]*(?:and|or|vs\.?|versus|to)?[\s#,;]*", win[last_pct_end:nm.start()])
                    if not (near_metric or continues):
                        continue
                    last_pct_end = nm.end()
                before = win[:nm.start()]
                rng = bool(re.search(r"(?:rang\w*|between)\s*(?:from\s*)?$", before[-25:])) or \
                      bool(j > 0 and re.fullmatch(r"\s*(?:to|-|and)\s*", win[nums[j-1].end():nm.start()]) and re.search(r"rang\w*|between", before[-50:]))
                found.setdefault(start + nm.start(), (raw, pct, mtype, mm, rng))
        vals = []
        for pos in sorted(found):
            raw, pct, mtype, mm, rng = found[pos][:5]
            cend = found[pos][5] if len(found[pos]) > 5 else None
            v, dec = parse_num(raw, pct)
            if not (0.0 <= v <= 1.0):
                continue
            vals.append(dict(raw=raw + ("%" if pct else ""), value=v, decimals=dec, pct=pct, range_endpoint=rng, metric=mtype,
                             pos=pos, ctx_end=cend, metric_text=mm.group(0), sentence=sent))
        ordered = respectively_map(sent, len(vals))
        if ordered is None and ";" in sent:
            bounds = [0] + [m.end() for m in re.finditer(";", sent)] + [len(sent) + 1]
            ordered = [None] * len(vals)
            for a, b in zip(bounds[:-1], bounds[1:]):
                ix = [i for i, d in enumerate(vals) if a <= d["pos"] < b]
                sub = respectively_map(sent[a:b], len(ix))
                if sub:
                    for i, c in zip(ix, sub):
                        ordered[i] = c
        prev_end = 0
        for i, d in enumerate(vals):
            vend = d.pop("ctx_end") or d["pos"] + len(d["raw"])
            d["context"] = classify_context(sent, d["pos"], vend, prev_end, ordered[i] if ordered else None, msk)
            prev_end = vend
            near = sent[max(0, d["pos"] - 90): d["pos"] + 40]
            d["role"] = "combined" if COMBINED.search(near) else ("comparator" if COMPARATOR.search(near) else "proposed")
            d["leading_zero"] = not d["raw"].startswith(".")
            out.append(d)
    return out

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
