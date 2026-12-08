"""Record-level covariates added from outside sources (no AUC value is used here).

  python 07_enrich.py icite      citation count and relative citation ratio (NIH iCite API; sends PMIDs only)
  python 07_enrich.py covars     region of the first author's affiliation; radiology journal flag

The radiology flag needs the Scimago journal list for the category "Radiology, Nuclear Medicine
and Imaging" (code 2741), downloaded by hand from scimagojr.com and saved as Dados/scimago_radiology.csv.
"""
import sys, re, json, time, urllib.request
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "Dados"

EAST_ASIA = ["China", "Japan", "Korea", "Taiwan", "Hong Kong", "Macau", "Macao", "Mongolia"]
NORTH_AMERICA = ["USA", "United States", "U.S.A", "Canada"]
EUROPE = ["Germany", "France", "Italy", "Spain", "Netherlands", "United Kingdom", "UK", "England", "Scotland", "Wales",
          "Northern Ireland", "Ireland", "Switzerland", "Austria", "Belgium", "Sweden", "Norway", "Denmark", "Finland",
          "Poland", "Portugal", "Greece", "Czech Republic", "Czechia", "Hungary", "Romania", "Bulgaria", "Croatia",
          "Serbia", "Slovenia", "Slovakia", "Lithuania", "Latvia", "Estonia", "Iceland", "Luxembourg", "Cyprus", "Malta",
          "Ukraine", "Russia", "Russian Federation", "Belarus", "Bosnia", "Albania", "North Macedonia", "Montenegro"]
OTHER = ["India", "Iran", "Turkey", "Türkiye", "Turkiye", "Israel", "Saudi Arabia", "Egypt", "Brazil", "Australia", "New Zealand",
         "Singapore", "Thailand", "Malaysia", "Pakistan", "Bangladesh", "Indonesia", "Vietnam", "Viet Nam", "Philippines",
         "Mexico", "Argentina", "Chile", "Colombia", "Peru", "South Africa", "Nigeria", "Kenya", "Ethiopia", "Ghana",
         "Morocco", "Tunisia", "Algeria", "United Arab Emirates", "UAE", "Qatar", "Kuwait", "Jordan", "Lebanon", "Iraq",
         "Oman", "Bahrain", "Sri Lanka", "Nepal", "Kazakhstan", "Uzbekistan", "Cuba", "Ecuador", "Uruguay", "Venezuela"]
US_STATES = r"\b(?:AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC)\b,?\s*\d{5}"
US_STATE_END = US_STATES.replace(r",?\s*\d{5}", r"\.?\s*$")
US_NAMES = re.compile(r"\b(?:Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Hawaii|Idaho|Illinois|"
                      r"Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|"
                      r"Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|"
                      r"Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|"
                      r"Washington|Wisconsin|Wyoming|Stanford University|Harvard|Mayo Clinic|Johns Hopkins|Northwestern University)\b")
JP_CITIES = re.compile(r"\b(?:Tokyo|Osaka|Kyoto|Nagoya|Fukuoka|Sapporo|Hokkaido|Yokohama|Kobe|Sendai)\b")
REGIONS = [("East Asia", EAST_ASIA), ("North America", NORTH_AMERICA), ("Europe", EUROPE), ("Other", OTHER)]
PATS = [(reg, c, re.compile(r"\b" + re.escape(c) + r"\b", re.I if len(c) > 3 else 0)) for reg, cs in REGIONS for c in cs]

def region_of(affil):
    """Region of the LAST country named in the first affiliation string."""
    if not isinstance(affil, str) or not affil.strip():
        return "Unknown", ""
    a = re.sub(r"\s+", " ", re.sub(r"\S+@\S+", "", affil))
    best = None
    for reg, c, p in PATS:
        for m in p.finditer(a):
            if best is None or m.start() > best[0]:
                best = (m.start(), reg, c)
    if best:
        return best[1], best[2]
    if re.search(US_STATES, a) or re.search(US_STATE_END, a) or US_NAMES.search(a):
        return "North America", "USA"
    if JP_CITIES.search(a):
        return "East Asia", "Japan"
    return "Unknown", ""

def icite():
    pm = sorted(set(pd.concat([pd.read_parquet(D / f"recs_{c}.parquet", columns=["pmid", "excl"]).query("excl == ''").pmid
                               for c in ("ai", "ctrl")])))
    out = D / "icite.parquet"
    done = pd.read_parquet(out) if out.exists() else pd.DataFrame(columns=["pmid", "citation_count", "rcr"])
    todo = [p for p in pm if p not in set(done.pmid)]
    rows = []
    for i in range(0, len(todo), 200):
        url = ("https://icite.od.nih.gov/api/pubs?fl=pmid,citation_count,relative_citation_ratio&pmids="
               + ",".join(todo[i:i + 200]))
        for attempt in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python-urllib"}), timeout=60) as r:
                    data = json.load(r)["data"]
                break
            except Exception:
                time.sleep(5 * (attempt + 1))
        else:
            raise SystemExit(f"iCite failed at batch {i}")
        rows += [dict(pmid=str(x["pmid"]), citation_count=x.get("citation_count"), rcr=x.get("relative_citation_ratio")) for x in data]
        if i % 5000 == 0:
            pd.concat([done, pd.DataFrame(rows)]).to_parquet(out)
        time.sleep(0.4)
    pd.concat([done, pd.DataFrame(rows)]).drop_duplicates("pmid").to_parquet(out)
    print("iCite:", len(pm), "requested;", len(pd.read_parquet(out)), "found")

def covars():
    sc = D / "scimago_radiology.csv"
    issns = None
    if sc.exists():
        s = pd.read_csv(sc, sep=";", dtype=str)
        issns = {i.strip().replace("-", "") for x in s["Issn"].dropna() for i in x.split(",") if i.strip()}
    for c in ("ai", "ctrl"):
        r = pd.read_parquet(D / f"recs_{c}.parquet", columns=["pmid", "affil_first"])
        j = pd.read_parquet(D / f"records_{c}.parquet", columns=["pmid", "issn"])
        r = r.merge(j, on="pmid", how="left")
        rc = r.affil_first.map(region_of)
        r["region"] = [x[0] for x in rc]; r["country"] = [x[1] for x in rc]
        r["radiology_journal"] = (r.issn.fillna("").map(lambda x: any(i.replace("-", "") in issns for i in re.findall(r"\d{4}-\d{3}[\dXx]", x)))
                                  if issns else pd.NA)
        r[["pmid", "region", "country", "radiology_journal"]].to_parquet(D / f"covars_{c}.parquet")
        print(c, "region unknown: %.1f%%" % (100 * (r.region == "Unknown").mean()),
              "| radiology journal list:", "ok" if issns else "MISSING (Dados/scimago_radiology.csv)")

if __name__ == "__main__":
    {"icite": icite, "covars": covars}[sys.argv[1]]()
