"""Parse MEDLINE text files into one table per corpus (Dados/records_<corpus>.parquet)."""
import os, re, sys, glob
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(HERE, "..", "Dados")
MULTI = {"PT", "MH", "AD", "AID", "OT", "AU", "FAU", "LID"}


def parse_file(fn):
    recs, cur, last = [], {}, None
    for line in open(fn, encoding="utf-8", errors="replace"):
        line = line.rstrip("\n")
        if not line.strip():
            continue
        if line[:4].strip() and len(line) > 5 and line[4] == "-":
            tag, val = line[:4].strip(), line[6:]
            if tag == "PMID" and cur:
                recs.append(cur); cur = {}
            if tag in MULTI:
                cur.setdefault(tag, []).append(val)
            else:
                cur[tag] = (cur[tag] + " " + val) if tag in cur else val
            last = tag
        elif line.startswith("      ") and last:
            if last in MULTI:
                cur[last][-1] += " " + line.strip()
            else:
                cur[last] += " " + line.strip()
    if cur:
        recs.append(cur)
    return recs


def doi(r):
    for x in r.get("AID", []) + r.get("LID", []):
        if x.endswith("[doi]"):
            return x.replace(" [doi]", "").strip()
    return ""


def main(corpus):
    rows = []
    for fn in sorted(glob.glob(os.path.join(DADOS, f"raw_{corpus}", "*.txt"))):
        for r in parse_file(fn):
            if "PMID" not in r:
                continue
            m = re.match(r"(\d{4})", r.get("DP", ""))
            rows.append({
                "pmid": r["PMID"].strip(),
                "year": int(m.group(1)) if m else None,
                "title": r.get("TI", ""),
                "abstract": r.get("AB", ""),
                "journal": r.get("TA", ""),
                "journal_full": r.get("JT", ""),
                "issn": r.get("IS", ""),
                "pub_types": "|".join(r.get("PT", [])),
                "mesh": "|".join(r.get("MH", [])),
                "keywords": "|".join(r.get("OT", [])),
                "affil_first": (r.get("AD") or [""])[0],
                "n_authors": len(r.get("AU", [])),
                "doi": doi(r),
                "source_file": os.path.basename(fn),
            })
    df = pd.DataFrame(rows).drop_duplicates("pmid")
    df.to_parquet(os.path.join(DADOS, f"records_{corpus}.parquet"), index=False)
    print(corpus, len(df), "records;", (df.abstract.str.len() > 0).sum(), "with abstract")


if __name__ == "__main__":
    main(sys.argv[1])
