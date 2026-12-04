"""Check the PDF/office picks of inventory/picks.tsv that check_files.py has not asked about yet (same test, same output file)."""
import csv, json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_files as cf
done = set((json.loads(l)["ts"], json.loads(l)["url"]) for l in open(cf.OUT))
rows = [r for r in csv.DictReader(open(os.path.join(cf.HERE, "picks.tsv")), delimiter="\t")
        if r["host"] == "main" and r["kind"] in ("pdf", "office/zip") and r["junk"] == "False" and (r["timestamp"], r["url"]) not in done]
print("to check:", len(rows), flush=True)
lock = threading.Lock()
def one(r):
    d = cf.probe(r["timestamp"], r["url"]); d["kind"] = r["kind"]; d["verdict"] = cf.verdict(d, r["kind"])
    with lock:
        open(cf.OUT, "a").write(json.dumps(d) + "\n")
with ThreadPoolExecutor(4) as ex:
    list(ex.map(one, rows))
print("done", flush=True)
