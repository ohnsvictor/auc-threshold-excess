"""Rule-based extraction of AUC values from abstracts (v1).

Approach: (1) normalise the sentence; (2) mask everything that is a number but not an AUC point
estimate (CI/IQR bounds, SD/SE, P values, AUC differences, quantities with units); (3) for each AUC
metric mention, read the numbers that remain in its window (until the next metric, a stop word for
another performance measure, or 260 characters); (4) assign validation context and role.
Rules are fixed before analysis and validated against double human extraction.
"""
import re

N = r"(?:\d{1,3}(?:\.\d{1,3})?\s?%|0?\.\d{1,4}|1\.0{1,4})"


def normalise(t):
    t = t.replace("·", ".").replace("‧", ".")
    t = re.sub(r"[‐-―−]", "-", t)
    t = t.replace(" ", " ").replace(" ", " ")
    t = re.sub(r"\+\s*/\s*-|\+-", "±", t)
    t = re.sub(r"\b0,(\d{2,4})\b", r"0.\1", t)          # decimal comma
    return t


METRIC = re.compile(
    r"\bAUROCs?\b|\bAUCROC\b|\bAUC[- ]?ROCs?\b|\bROC[- ]?AUCs?\b|\bAU-?ROCs?\b|"
    r"(?<![Pp]R[- ])(?<![Pp]R)\bAUCs?\b(?![- ]?PRs?\b)|\bAUC(?!PR)[A-Za-z0-9]{1,5}(?=\s*=\s*0?\.\d)|(?i:\bareas? under (?:the )?ROC\b(?! curve))|"
    r"(?i:\bareas? under (?:the )?(?:receiver[- ]operat(?:ing|or)(?:[- ]characteristics?)?(?: \(ROC\))? |ROC |summary receiver[- ]operating[- ]characteristic )?curves?(?: \((?:AUC|AUROC|AUCs|ROC-AUC|AUC-ROC)\))?|"
    r"\bareas? under (?:the )?receiver[- ]operat(?:ing|or)[- ]characteristics?(?: \((?:AUC|AUROC|ROC)\))?(?: curves?)?)|"
    r"\b[Cc][- ]?statistics?\b|\b[Cc][- ]?index(?:es)?\b|(?i:\bconcordance)[- ](?:index(?:es)?|indices|statistics?)\b|\bAz\b(?=\s*(?:=|of|was|values?)?\s*0?\.\d)|\b[Cc]-?indices\b|\bc\s*=(?=\s*0?\.\d)|(?i:\btime-dependent (?:receiver operating characteristics?|ROC)(?! curves?)\b)|\bHarrell'?s C\b"
)
PK_CONTEXT = re.compile(
    r"(plasma concentration|serum concentration|Cmax|C\(max\)|Tmax|half-life|"
    r"(?<![A-Za-z])(?:ng|mg|µg|ug|mmol)\s*[.·*×]?\s*h(?:r|our)?\b|(?<![A-Za-z])h\s*[.·*×]?\s*(?:ng|mg|µg)\b|"
    r"(?<![A-Za-z])min\s*[.·*×]?\s*mg\b|µg|"
    r"dose[- ]normali[sz]ed|bioavailab|time[- ](?:signal[- ])?intensity curve|"
    r"enhancement curve|concentration[- ]time|glucose|insulin|tolerance test|OGTT|AUC\s*\(?\s*0\s*-)", re.I)
STOP_WORDS = re.compile(
    r"\b(sensitivit|specificit|accurac|precision|recall|F1|F-score|F-measure|Dice|kappa|positive predictive|negative predictive|"
    r"intraclass|correlation|Pearson|Spearman|Brier|calibration slope|hazard ratio|odds ratio|mean absolute|Jaccard|"
    r"net reclassification|Youden|success rate|cut-?off|threshold|likelihood ratio|detection rate|false[- ]positive|true[- ]positive|"
    r"Hausdorff|error|recall rate|agreement|Cohen|average precision|net benefit|decision curve|Hosmer|calibration)", re.I)
STOP_ABBR = re.compile(r"\b(BA|PRE|BACC|bACC|PR-?AUCs?|AUC-?PRs?|MCC|ICI|E50|E90|Emax|AIC|BIC|TNR|FNR|MAD|ECE|PPV|NPV|DSC|ICC|OR|HR|MAE|RMSE|IoU|mAP|NRI|IDI|FROC|CPM|TPR|FPR|R2|AUPRC|ACC|SEN|SPE|r\s*=)\b")
LIST_WORDS = re.compile(r"\b(?:cut-?off(?: point| value)?s?|thresholds?|optimal cut-?off|geometric mean|G-mean|AUPRC|log-?loss)\b", re.I)
ANYDEC = re.compile(r"(?<![\w.\d])(?:\d*\.\d+|\d+(?=\s?%))(?:\s?%)?(?![\d.])")
NUM = re.compile(r"(?<![\w.\d])(?P<n>0?\.\d{1,4}|1\.0{1,4}|\d{1,3}(?:\.\d{1,3})?(?=\s?%))(?P<pct>\s?%)?(?![\d])(?!\.\d)")
UNITS = r"(?:mm|cm|ml|mL|mg|g\b|kg|s\b|sec|min|h\b|hours?|days?|months?|years?|Gy|mSv|T\b|kV|mAs|fold|times|points?)"
# 0-100 scale written without % right after the metric: 'area under the curve score of 97.04'
NB = rf"(?:{N}|1(?![\d.%]))"    # upper CI bound printed as 1
SCALE100 = re.compile(r"\s*(?:\([^)]*\)\s*)?(?:score|value)?\s*(?:of|was|=|:)\s*([5-9]\d\.\d{1,2})(?![\d.])(?!\s*(?:%|" + UNITS + r"))")

MASKS = [
    re.compile(rf"\b[Pp]\s*(?:-?\s*values?\s*)?(?:range\s*[:,]?|[<=>≤≥]+|of|was|were|(?=\s+0?\.\d))\s*{N}(?:\s*-\s*{N})?(?:\s*(?:,|and)\s*(?:and\s*)?[<=>≤≥]?\s*{N})*"),                                  # P values
    re.compile(rf"(?:9[05]\s?%\s*)?(?:CI|\bIC\b|C\.I\.|CIs|CrI|confiden(?:ce|tial) intervals?|credible intervals?|Conf\.?\s*Intervals?|IQR|interquartile range)(?:\s*[\(\[](?:CI|95\s?%\s*CI)[\)\]])?(?:\s*9[05]\s?%)?\s*[:=,;]?\s*(?:of\s*)?(?:ranging\s+)?(?:from\s+)?[\[(]?\s*~?\s*{N}\s*(?:-|to|,|;|~|approximately)\s*~?\s*{NB}\s*[\])]?", re.I),
    re.compile(rf"\b(?:CI|C\.I\.)\s*[:=]\s*{N}"),                                                             # 'CI = 0.69'
    re.compile(r"9[05]\s?%\s*-?\s*(?:CI|\bIC\b|C\.I\.|CIs|CrI|confiden(?:ce|tial) intervals?|credible intervals?|Conf\.?\s*Intervals?)", re.I),           # CI header
    re.compile(rf"(?<=\d)(\s*[\(\[]\s*{N}\s*(?:-|to|,|;)\s*{NB}\s*[\)\]])"),
    re.compile(rf"(?<=\d)(\s*[\(\[]\s*{N}\s*(?:-|to)\s*{NB})(?=\s*[,;]\s*(?:[Pp]\b|9[05]\s?%|CI\b))"),     # (0.797-0.892, p < 0.001)
    re.compile(rf"(?<=\d)(\s*[\(\[]\s*range\s*[:,]?\s*{N}\s*(?:-|to|,)\s*{N}\s*[\)\]])", re.I),                                      # bare bracketed CI
    re.compile(rf"(?<=\d)(\s*[,;]\s*{N}\s*(?:-|to)\s*{N}(?=\s*[\),;]))"),
    re.compile(rf"(?<=\d)(\s*[\(\[]\s*range\s*[:,]?\s*{N}\s*(?:-|to)\s*{N})", re.I),                                                 # '0.85, 0.80-0.90)'
    re.compile(rf"±\s*{N}|\b(?:SD|STD|SE|s\.d\.|standard deviation|standard error)\s*(?:of|=|:|,)?\s*{N}"),
    re.compile(rf"(?:ΔAUC|delta[- ]?AUC|dAUC|Δ)\s*(?:of|was|were|=|:|,)?\s*[+-]?\s*{N}", re.I),
    re.compile(rf"(?:differen\w*|increase[sd]?|improve(?:d|ment|ments|s)?|decrease[sd]?|gain(?:ed|s)?|change[sd]?|reduc\w*|drop(?:ped|s)?|declin\w*|increment\w*|rose|fell|boost\w*|var(?:ied|ies|y))"
               rf"(?:\s+between\s+(?:the\s+)?areas?)?(?:\s+in\s+(?:the\s+)?(?:AUCs?|areas? under the curve|C[- ]?(?:index|statistic)|concordance(?: index)?)\s*(?:compared with[^;()]{{0,90}}?)?(?:\([^)]*\)\s*)?(?:of|by|was|were|=|:|,)?|\s*(?:\([^)]*\)\s*)?(?:of|by|was|were|=|:)?)\s*(?:ranging\s+from\s+)?(?:(?:approximately|about|up to|nearly|almost|around|over)\s*)*[+-]?\s*{N}(?:\s*(?:,|and|or|to)\s*(?:and\s*)?[+-]?{N})*", re.I),
    re.compile(rf"\bby\s+[+-]?{N}(?:\s*(?:,|and)\s*(?:and\s*)?[+-]?{N})*"),
    re.compile(rf"{N}\s*{UNITS}"),
    re.compile(rf"(?:[<>≤≥]\s*/?\s*=?|(?:greater|higher|more|larger|lower|less|smaller)\s+than(?:\s+or\s+equal\s+to)?|close\s+to|\bover|\babove|\bbelow|\bunder|exceed\w*|at least|at most|up to|\bthan)\s*(?:the\s+)?(?:a[n]?\s+)?(?:AUC\s+(?:of\s+)?)?{N}(?:\s*(?:-|to|and|or)\s*{N})?", re.I),
    re.compile(rf"{N}\s*(?:or|and)\s+(?:greater|higher|more|above|better|less|lower|below)", re.I),
    re.compile(rf"\b(?:partial|p)\s*-?\s*(?:AUCs?|areas? under the (?:ROC )?curves?)\s*(?:\([^)]*\)\s*)?(?:of|was|were|=|:|,|from|improved from)?\s*{N}(?:\s*(?:to|and|vs\.?)\s*{N})?", re.I),
    re.compile(rf"{N}\s*\+\s*bootstrap", re.I),
    # CI / CrI with negative or >1 bounds: '(95% confidence interval: -1.8, 0.5)'
    re.compile(r"(?:9[05]\s?%\s*)?(?:CI|CrI|confiden(?:ce|tial) intervals?|credible intervals?)\s*[:=,]?\s*[\[(]?\s*-?\d+(?:\.\d+)?\s*%?\s*(?:,|;|to|-)\s*-?\d+(?:\.\d+)?\s*%?", re.I),
    re.compile(rf"\bdelta\s*(?:of|=|:|,)?\s*[+-]?\s*{N}", re.I),
    re.compile(rf"\b(?:CIs?|CrI|confidence intervals?)\s*[:=,]?\s*{N}\s*-\s*{N}(?:\s*(?:,|and|,\s*and)\s*{N}\s*-\s*{N})+", re.I),
    re.compile(rf"{N}\s*(?:units?|points?|percentage points?)?\s*(?:higher|lower|greater|better|worse|smaller|larger)\b", re.I),                                   # 'delta 0.008'
    re.compile(rf"\b[rR](?:\s*2|²)?\s*=\s*-?\s*{N}"),                                             # correlation 'R = 0.38'
    re.compile(rf"(?:significance|alpha|α)\s*(?:level\s*)?(?:of|=|:|was|set at)?\s*(?:at\s*)?{N}|{N}\s*(?:level of )?significance(?: level)?", re.I),
    re.compile(r"(?<![\d.])\d{1,3}(?:\.\d+)?\s*(?:-|to)\s*(?:[2-9]|\d{2,})(?:\.\d+)?(?![\d.])(?!\s?%)"),      # scales: 1.0 to 3.0
    PREFIX_METRIC := re.compile(rf"(?<!/)(?<!/ )(?:sensitivit\w*|specificit\w*|accurac\w*|PPV|NPV|F1(?:-score)?|F[- ]?score|precision|recall|kappa|Youden(?:'s)?(?: index)?|Brier(?: score)?|Dice(?: score| coefficient)?|SE|SEN|SPE|ACC)\s*(?:\([^)]*\)\s*)?(?:of|was|were|=|:|-(?=0?\.\d))?\s*{N}"),
    re.compile(rf"{N}(?:\s*(?:and|-)\s*{N})?\s*(?:sensitivit\w*|specificit\w*|accurac\w*|precision|recall|F1|F[- ]?score|PPV|NPV|"
               rf"positive predictive|negative predictive|kappa|Dice|agreement|net benefit|reduction|increase|Youden)", re.I),

    re.compile(r"\b\d+(?:\.\d+)?\s*-?\s*(?:year|month|day|week|fold)s?\b", re.I),
    re.compile(rf"(?<![\w.])(?:[ZztU]|χ2|chi2)\s*[=:]\s*-?\s*{N}"),                                       # test statistics: Z=0.82
    re.compile(rf"(?<![\w.\d])\+\s*{N}"),                                                                 # signed differences: + 2.4%
    re.compile(rf"[\(\[]\s*(?:sensitivit\w*|specificit\w*|accurac\w*|PPV|NPV|F1(?:-score)?|precision|recall|kappa)\s*[=:]\s*{N}(?:\s*-\s*{N})?\s*[\)\]]", re.I),
    re.compile(rf"\bm?AP\s*[=:]\s*{N}(?:\s*(?:-|to)\s*{N})?"),                                            # average precision
    re.compile(rf"{N}\s*(?:\(\s*{N}\s*\)\s*)?(?:AUC\s+)?(?:improvement|gain|increase|decrease|rise|drop)\b", re.I),
    re.compile(rf"(?<![\w.\d])-\s*\d{{1,3}}(?:\.\d+)?\s?%"),                                                  # signed negative change: -31 %
    re.compile(rf"\b(?:OR|HR|RR|odds ratio|hazard ratio)\s*[=:]\s*{N}|\b(?:OR|HR|RR)\s*[=:]\s*1\.\d+"),
    re.compile(rf"(?<![\w])r(?:AUC|PI|US|[A-Z]{{1,5}})\s*=\s*{N}"),                                                 # correlation coefficients 'rAUC=0.832'
    re.compile(rf"\bAUC differences?\b[^\]\[;]{{0,200}}", re.I),                                                    # '[pooled AUC difference: 2.0 vs. 0.5 mSv, 0.017 (...)]'
    re.compile(rf"{N}\s+means\b"),                                                                                  # '0.50 means that ...' (definition)
    re.compile(rf"(?<=%)\s*\(\s*\d{{1,3}}(?:\.\d+)?\s*,\s*\d{{1,3}}(?:\.\d+)?\s*\)"),                                # '35.90% (21.20,52.80)'
    re.compile(rf"(?<=\d)\((?:0?\.\d+)\)|(?<=\d)\s\(\s*0?\.0\d+\s*\)"),                                              # SD in brackets: 0.85(0.04)
    re.compile(rf"\b(?:cut-?off|threshold)(?:\s+value)?\s*[=:]\s*{N}", re.I),
    re.compile(rf"\b(?:Se|Sen|Spec|Sp)\s*{N}"),
]


def mask(s, prefix=True):
    m = list(s)
    for rx in MASKS:
        if not prefix and rx is PREFIX_METRIC:
            continue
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
    return float("0" + raw if raw.startswith(".") else raw), (len(raw.split(".")[1]) if "." in raw else 0)

CTX = [
    ("external", re.compile(r"\b(external(?:ly)?|independent (?:external |test |validation )?(?:test|validation|cohort|data ?set|set)|"
                            r"out-of-(?:distribution|institution|sample)|multi-?(?:center|centre|institutional) (?:test|validation)|"
                            r"separate institution|other (?:hospital|center|centre|institution)s?|prospective (?:test|validation)|"
                            r"temporal(?:ly)? (?:validation|test|independent)|geographic\w* validation)", re.I)),
    ("training", re.compile(r"\b(training|train(?:ing)?\s+(?:set|group|cohort|data ?set)|derivation|development (?:set|cohort|dataset)|discovery (?:set|cohort)|primary cohort)\b", re.I)),
    ("internal", re.compile(r"\b(internal(?:ly)?(?: validation| test)?|validation (?:set|cohort|dataset|group)|test(?:ing)? (?:set|cohort|dataset|group)|"
                            r"hold-?out|held-?out|cross-?validat\w*|\d+-fold|leave-(?:one|\w+)-(?:\w+-)?out|bootstrap\w*|tuning set|validation\b|test\b)", re.I)),
]
CTX_ANY = re.compile("|".join(rx.pattern for _, rx in CTX), re.I)
COMPARATOR = re.compile(r"\b(radiologist\w*|reader\w*|resident\w*|expert\w*|clinician\w*|physician\w*|human|visual|subjective|"
                        r"clinical (?:model|factors?|variables|nomogram|score)|PI-?RADS|BI-?RADS|LI-?RADS|Lung-?RADS|TI-?RADS|O-?RADS|"
                        r"conventional|traditional|semantic|guideline|Brock|Fleischner|ASPECTS|Gleason|PSA|biomarker|"
                        r"(?:without|unaided|unassisted|before AI|no AI))", re.I)
COMBINED = re.compile(r"\b(combined|nomogram|integrat\w*|fusion|hybrid|joint|clinical-radiomic\w*|radiomics-clinical|"
                      r"with (?:AI|the model|assistance)|AI-assisted|assisted|aided)\b", re.I)


def sentences(t):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z(\[]|[a-z]{1,4}[A-Z])", t)
    out = []
    for p in parts:      # re-join splits after abbreviations (Conf., vs., e.g., i.e., et al., Fig., approx.)
        if out and re.search(r"(?:\bConf|\bvs|\be\.g|\bi\.e|\bal|\bFig|\bapprox|\bNo|\bRef)\.$", out[-1]):
            out[-1] += " " + p
        else:
            out.append(p)
    return out


_ALIAS = set()        # per abstract: bare 'validation'/'test' cohorts that the abstract itself calls external
NEG_EXT = re.compile(r"(?:without|lack\w*|absence of|no|future|further|need\w*|requir\w*|warrant\w*|before|prior to|await\w*|"
                     r"such as|facilitate|enable|allow|should|would|could|may|might)\s+(?:\w+\s+){0,3}$", re.I)
HYPO_AFTER = re.compile(r"^[^.;]{0,40}?\b(?:may|might|could|would|should|is needed|are needed|is required|are required|warranted)\b", re.I)


def ctx_hits(sent, alias=None):
    """Context keyword hits, merged so that 'external validation cohort' counts once as external."""
    alias = _ALIAS if alias is None else alias
    hits = []
    for name, rx in CTX:
        for m in rx.finditer(sent):
            if name == "internal" and alias and re.match(r"(validation|test(?:ing)?)\s+(?:set|cohort|data ?set|group)", m.group(0), re.I) \
                    and re.match(r"(validation|test)", m.group(0), re.I).group(1).lower() in alias \
                    and not re.search(r"internal\w*\s*$", sent[max(0, m.start() - 12): m.start()], re.I):
                name = "external"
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


RIGHT_OK = re.compile(r"[\s#,;:]*(?:\(\s*(?:the\s+|an?\s+)?|\b(?:based\s+on|in|on|for|within|across|using|from|at)\b[^.;()]{0,30})", re.I)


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


ABBR_DEF = re.compile(r"\b((?:internal|external|independent|training|train|test(?:ing)?|validation|derivation|development)"
                      r"(?:\s+(?:validation|test(?:ing)?|cohort|set|data ?set|group)){0,2})\s*\(\s*([A-Z]{2,5})s?\s*\)")


def expand_abbreviations(t):
    """'internal validation (IV) ... based on IV' -> 'based on internal validation' (context terms only)."""
    for m in list(ABBR_DEF.finditer(t)):
        ab, long = m.group(2), m.group(1)
        if not CTX_ANY.search(long) or ab in ("AUC", "CI", "ROC"):
            continue
        t = re.sub(rf"(?<![\w(]){ab}s?\b(?!\s*\))", long, t)
    return t


STRONG = {
    "external": re.compile(r"\b(?:external(?:ly)?\s+(?:\w+\s+)?(?:validat\w*|test(?:ing)?|cohorts?|data ?sets?|sets?)|"
                           r"independent\s+(?:external\s+)?validation\s+(?:sets?|cohorts?|data ?sets?)|"
                           r"(?:prospective|temporal(?:ly)?|geographic\w*)\s+(?:independent\s+)?(?:validation|test))", re.I),
    "internal": re.compile(r"\b(?:internal(?:ly)?\s+(?:and\s+external\s+)?(?:validat\w*|test\w*)|cross-?validat\w*|\d+-fold|leave-(?:one|\w+)-(?:\w+-)?out|hold-?out|held-?out|"
                           r"0\.632\+?|optimism[- ]corrected|bootstrap(?:ped|-)?\s*(?:validat\w*|corrected)|"
                           r"train(?:ing)?[-/ ](?:test|validation)\s+split|\d{2}\s*:\s*\d{2}\s+(?:\w+[- ])?split|random(?:ly)?\s+(?:split|partition\w*|divid\w*)|"
                           r"data\s+partition\w*|split[- ]sample|"
                           r"(?:validation|test(?:ing)?|tuning)\s+(?:sets?|cohorts?|data(?: ?sets?)?|groups?|samples?))", re.I),
    "training": re.compile(r"\b(?:training|train|derivation|development|discovery|primary)\s+(?:sets?|cohorts?|data ?sets?|groups?|samples?)", re.I),
}


def abstract_context(t):
    """Validation context types mentioned anywhere in the abstract with unambiguous terms (negated mentions ignored)."""
    kinds = set()
    for k, rx in STRONG.items():
        for m in rx.finditer(t):
            if k == "external" and (NEG_EXT.search(t[max(0, m.start() - 40): m.start()]) or HYPO_AFTER.search(t[m.end(): m.end() + 60])):
                continue
            if k == "internal" and re.match(r"(validation|test)", m.group(0), re.I) and \
                    re.search(r"(?:external(?:ly)?|independent)\s+(?:\w+\s+)?$", t[max(0, m.start() - 25): m.start()], re.I):
                continue          # 'external validation cohort' is not an internal mention
            if k == "internal" and _ALIAS:
                hd = re.match(r"(validation|test)", m.group(0), re.I)
                if hd and hd.group(1).lower() in _ALIAS:
                    k = "external"            # the abstract's own 'validation cohort' is its external cohort
            kinds.add(k)
    return kinds


def external_aliases(t):
    """Bare 'validation cohort' / 'test set' refers to an external cohort if the abstract only ever qualifies it as external."""
    out = set()
    for head in ("validation", "test"):
        ext = [m for m in re.finditer(rf"external(?:ly)?\s+(?:\w+\s+)?{head}(?:ing)?\s+(?:set|cohort|data ?set|group)", t, re.I)
               if not (NEG_EXT.search(t[max(0, m.start() - 40): m.start()]) or HYPO_AFTER.search(t[m.end(): m.end() + 60]))]
        intl = re.search(rf"internal(?:ly)?\s+(?:\w+\s+){{0,2}}{head}|{head}\w*\s+(?:set|cohort)s?\s*\(\s*internal|"
                         rf"(?:training|derivation|development)\s*(?:\w+\s*)?(?:,|and)\s*(?:the\s+)?{head}", t, re.I)
        if ext and not intl:
            out.add(head)
    return out


def group_context(sent, vals, msk):
    """'0.91, 0.94 and 0.93 in training and 0.82 ... in validation cohorts' -> label each run of values;
    '0.937 (CI) and 0.876 (CI) in internal and external validation sets' -> implicit 'respectively'."""
    out = [None] * len(vals)
    i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and re.fullmatch(r"[\s#,;()\[\]]*(?:and|or|vs\.?|versus)?[\s#,()\[\]]*",
                                                  msk[vals[j]["pos"] + len(vals[j]["raw"]): vals[j + 1]["pos"]]):
            j += 1
        tail_start = vals[j]["pos"] + len(vals[j]["raw"])
        m = re.match(r"[\s#,()\[\]]*(?:respectively\s*,?\s*)?(?:in|for|on|at|across|within)\s+(?:the\s+|both\s+|all\s+)?", msk[tail_start:])
        if m:
            seg_end = tail_start + m.end()
            stop = re.search(r"[;.]|\d\.\d|\d\s?%|\bwhile\b|\bwhereas\b|,\s*(?:and|but)\b|\b(?:AUC|C-index)\b", sent[seg_end:seg_end + 90])
            lab_txt = sent[seg_end: seg_end + (stop.start() if stop else 90)]
            labs = [h for h in ctx_hits(lab_txt)]
            joins_ok = all(re.fullmatch(r"[\s,]*(?:and|or|,)?[\s,]*(?:the\s+)?(?:\w+\s+)?", lab_txt[a[1]:b[0]]) for a, b in zip(labs, labs[1:]))
            if labs and labs[0][0] <= 12 and joins_ok:
                n = j - i + 1
                if len(labs) == n:
                    for k in range(n):
                        out[i + k] = labs[k][2]
                elif len(labs) == 1:
                    for k in range(n):
                        out[i + k] = labs[0][2]
        i = j + 1
    return out


def first_metric(sent):
    m = METRIC.search(sent)
    return m.start() if m else 0



def first_stop(sent, start, end):
    """First stop word that is not inside parentheses opened after the metric."""
    cands = sorted([m.start() for rx in (STOP_WORDS, STOP_ABBR) for m in rx.finditer(sent, start, end)])
    for p in cands:
        seg = sent[start:p]
        if seg.count("(") + seg.count("[") <= seg.count(")") + seg.count("]"):
            return p
    return end


def extract(text):
    """Return list of dicts, one per AUC value found in text."""
    out = []
    t = normalise(text or "")
    if re.search(r"concordance[- ]index\s*\(\s*CI\s*\)|\(CI\)\s*,?\s*(?:which|a)?\s*(?:is\s+)?(?:the\s+)?concordance", t, re.I):
        t = re.sub(r"\bCI\b(?=\s*(?:\)\s*)?(?:=|:|of|was|were)\s*0?\.\d)", "C-index", t)
    if re.search(r"appropriate use criteria|appropriateness criteria", t, re.I):
        t = re.sub(r"\bAUCs?\b(?!\s*\(?\s*(?:of\s+)?(?:the\s+)?ROC)", "criteria", t)   # 'AUC' here is not an area under a curve
    t = expand_abbreviations(t)
    global _ALIAS
    _ALIAS = external_aliases(t)
    abs_ctx = abstract_context(t)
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
            if re.search(r"(?:\bpartial\s*|\bp-?)$", sent[max(0, mm.start() - 10): mm.start()], re.I):
                continue                       # partial AUC is a different quantity
            start = mm.end()
            end_next = mets[k + 1].start() if k + 1 < len(mets) else len(sent)
            end = min(end_next, start + 400, first_stop(sent, start, end_next))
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
                lo = re.search(r"(?<![\w.\d])(0?\.\d{1,4})\s*(?:-|to)\s*$", msk[max(0, pos - 15): pos])
                if lo:                         # '0.82-0.83 area under the curve' -> both range endpoints
                    found.setdefault(max(0, pos - 15) + lo.start(1), (lo.group(1), False, mtype, mm, True))
                found.setdefault(pos, (rawp.rstrip("%"), rawp.endswith("%"), mtype, mm, bool(lo)))
            win = msk[start:end]
            nums = list(NUM.finditer(win))
            sc = SCALE100.match(msk[start:end])
            if sc and (not nums or nums[0].start() > sc.end(1)):
                found.setdefault(start + sc.start(1), (sc.group(1), True, mtype, mm, False))
            # 'accuracy, sensitivity, ... and AUC of a, b, ..., respectively' -> take the AUC position only
            # metric lists: 'accuracy, sensitivity and AUC were a, b and c, respectively' / 'AUC, accuracy ... were a, b, ...'
            # / 'sensitivity, specificity, accuracy, and AUC (a, b, c, and d)'
            nxt = re.match(r"\s*(?:\([^)]*\))?\s*(?:curves?\s*)?(?:values?\s*)?(?:,\s*(?:and\s+)?|and\s+)(?:the\s+)?([^,;]{0,40})", sent[mm.end():])
            fwd_start = bool(nxt and (STOP_WORDS.match(nxt.group(1)) or STOP_ABBR.match(nxt.group(1))))
            back_and = bool(re.search(r"[A-Za-z]\s*,[^,.;\d]{1,40},?\s*and\s+(?:the\s+)?$", sent[:mm.start()]))     # 'sensitivity, specificity, and AUC of a, b, and c'
            if "respectively" in sent.lower() or re.match(r"\s*\(\s*\.?\d", msk[mm.end():]) or fwd_start or back_and:
                seg_start = max([0] + [x.end() for x in NUM.finditer(msk[:mm.start()])])
                seg = sent[seg_start:mm.start()]
                # 'Taking BI-RADS 4B as a cutoff value, the sensitivity, ...': the cut-off is not a list item
                seg = re.sub(r"\bas\s+(?:a|an|the)\s+(?:optimal\s+)?(?:cut-?off|threshold)(?: point| value)?s?\b", lambda x: " " * len(x.group(0)), seg, flags=re.I)
                fs = [x.start() for x in (STOP_WORDS.search(seg), STOP_ABBR.search(seg), LIST_WORDS.search(seg)) if x]
                back_ok, idx = False, 0
                if fs and not re.search(r"\d\.\d|\d\s?%", seg[min(fs):]):
                    lt = re.sub(r",\s*and\b", ",", seg[min(fs):])
                    idx = len(re.findall(r",|\band\b|/", lt))
                    items = re.split(r",|\band\b|/", lt)
                    is_m = lambda t: bool(STOP_WORDS.search(t) or STOP_ABBR.search(t) or METRIC.search(t) or LIST_WORDS.search(t))
                    # every list item must name a metric; the last separator must sit next to the AUC term
                    back_ok = idx >= 1 and all(is_m(t) for t in items[:-1]) and len(re.sub(r"\b(?:the|of|area)\b|[\s(]", "", items[-1])) <= 3
                msk_np = mask(sent, prefix=False)        # in a list, 'specificity of 0.86' may be the AUC's slot
                first_after = ANYDEC.search(msk_np, mm.end())
                seg2 = sent[mm.end(): first_after.start() if first_after else len(sent)]
                fwd_list = bool(re.match(r"\s*(?:\([^)]*\))?\s*(?:values?\s+)?(?:,|and)\s*", seg2)) and bool(STOP_WORDS.search(seg2) or STOP_ABBR.search(seg2))
                if re.search(r"\b(?:calculated|assessed|evaluated|compared|computed|determined|analy[sz]ed|used|recorded|measured)\b", seg2, re.I):
                    back_ok = fwd_list = False        # 'AUC, sensitivity ... were calculated ... at 10%': a method statement, not results
                if back_ok or fwd_list:
                    if not back_ok:
                        idx = 0
                    fwd_names = fwd_list or (back_ok and re.match(r"\s*(?:\([^)]*\))?\s*(?:,|and)\s", seg2) and not re.search(r"\d", seg2))
                    names2 = re.split(r"\b(?:of|was|were|is|are|reached|achieved|yielded|estimated|obtained)\b|[:=]", seg2)[0] if fwd_names else ""
                    items2 = [x for x in re.split(r",|\band\b|/", names2) if re.sub(r"\b(?:respectively|the|an?|values?)\b|[\s()]", "", x, flags=re.I)]
                    n_names = idx + 1 + len(items2)
                    lstart = first_after.start() if first_after else start
                    # list slots are counted over all decimals/percentages ('cut-off and AUC were 1.94 and 0.709'),
                    # then only AUC-scale values are kept
                    seg_l = msk_np[lstart:min(len(sent), lstart + 400, max(end_next, lstart))]
                    nums_all = list(re.finditer(r"(?<![\w.\d])(?P<n>\d*\.\d+|\d+(?=\s?%))(?P<pct>\s?%)?(?![\d.])", seg_l))
                    # repeated blocks: 'of a, b, c on X; d, e, f on Y' -> same slot in each block
                    k = 0
                    while idx + k * n_names < len(nums_all):
                        if k > 0:
                            gap = sent[lstart + nums_all[k * n_names - 1].end(): lstart + nums_all[k * n_names].start()]
                            if n_names < 2 or len(gap) > 120 or STOP_WORDS.search(gap) or STOP_ABBR.search(gap) or METRIC.search(gap) \
                                    or len(nums_all) < (k + 1) * n_names:
                                break
                        nm = nums_all[idx + k * n_names]
                        if NUM.fullmatch(nm.group(0).replace(" ", "")) or NUM.match(seg_l, nm.start()):
                            found.setdefault(lstart + nm.start(), (nm.group("n"), bool(nm.group("pct")), mtype, mm, False))
                        k += 1
                    continue
            last_pct_end = None
            for j, nm in enumerate(nums):
                raw, pct = nm.group("n"), bool(nm.group("pct"))
                if pct:
                    near_metric = j == 0 and nm.start() <= 60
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
        grp = group_context(sent, vals, msk)
        prev_end = 0
        for i, d in enumerate(vals):
            vend = d.pop("ctx_end") or d["pos"] + len(d["raw"])
            pre_set = (ordered[i] if ordered else None) or grp[i]
            d["context"] = classify_context(sent, d["pos"], vend, prev_end, pre_set, msk)
            d["context_source"] = "sentence"
            if d["context"] == "unspecified" and len(abs_ctx) == 1:
                d["context"] = next(iter(abs_ctx)); d["context_source"] = "abstract"
            prev_end = vend
            near = sent[max(0, d["pos"] - 90): d["pos"] + 40]
            d["role"] = "combined" if COMBINED.search(near) else ("comparator" if COMPARATOR.search(near) else "proposed")
            d["leading_zero"] = not d["raw"].startswith(".")
            out.append(d)
    _ALIAS = set()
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
