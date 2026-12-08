"""Download MEDLINE records for both corpora, year by year (each year < 10,000 records; asserted)."""
import importlib.util, urllib.request, urllib.parse, json, time, os, sys, calendar
spec = importlib.util.spec_from_file_location("q", os.path.join(os.path.dirname(__file__), "00_queries.py"))
q = importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
OUT = os.path.join(os.path.dirname(__file__), "..", "Dados")
def call(ep, params):
    data = urllib.parse.urlencode({**params, "tool": "meta_research_script"}).encode()
    for i in range(4):
        try:
            r = urllib.request.urlopen(BASE + ep, data=data, timeout=120).read().decode("utf-8")
            time.sleep(0.35); return r
        except Exception as e:
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"failed {ep}")
def fetch(ids):
    """efetch with halving on failure (a single bad batch should not stop the download)."""
    try:
        return call("efetch.fcgi", {"db": "pubmed", "id": ",".join(ids), "rettype": "medline", "retmode": "text"})
    except RuntimeError:
        if len(ids) == 1:
            print("unfetchable PMID", ids[0], flush=True); return ""
        h = len(ids) // 2
        return fetch(ids[:h]) + "\n" + fetch(ids[h:])


def run(name, query):
    d = os.path.join(OUT, "raw_" + name); os.makedirs(d, exist_ok=True)
    log = {}
    for y in q.YEARS:
        fn = os.path.join(d, f"{y}.txt")
        if os.path.exists(fn): continue
        ids = json.loads(call("esearch.fcgi", {"db": "pubmed", "term": f"{query} AND {y}[dp]", "retmax": 10000, "retmode": "json"}))["esearchresult"]
        idl = ids["idlist"]; assert int(ids["count"]) == len(idl) < 10000, (y, ids["count"])
        txt = [fetch(idl[i:i+400]) for i in range(0, len(idl), 400)]
        open(fn, "w").write("\n".join(txt))
        print(name, y, len(idl), flush=True)
run(sys.argv[1], q.AI_CORPUS if sys.argv[1] == "ai" else q.CTRL_CORPUS)
