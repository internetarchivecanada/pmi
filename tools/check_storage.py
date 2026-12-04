"""The same completeness check as check_files.py, for PDFs on the site's storage host (inventory/picks_storage.tsv).
Results -> inventory/file_checks_storage.jsonl.  Files found only on the storage host are checked first."""
import csv, json, os, re, sys, threading
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit, unquote
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_files as cf
OUT = os.path.join(cf.HERE, "file_checks_storage.jsonl")
main = set()
for r in csv.DictReader(open(os.path.join(cf.HERE, "picks.tsv")), delimiter="\t"):
    m = re.search(r"/wp-content/uploads/(.+)$", unquote(urlsplit(r["url"]).path))
    if m and r["host"] == "main":
        main.add(m.group(1).lower())
rows = []
for r in csv.DictReader(open(os.path.join(cf.HERE, "picks_storage.tsv")), delimiter="\t"):
    if r["kind"] == "pdf":
        m = re.search(r"/uploads/(.+)$", unquote(urlsplit(r["url"]).path))
        r["only"] = not (m and m.group(1).lower() in main)
        rows.append(r)
done = set()
if os.path.exists(OUT):
    done = set((json.loads(l)["ts"], json.loads(l)["url"]) for l in open(OUT))
todo = sorted([r for r in rows if (r["timestamp"], r["url"]) not in done], key=lambda r: not r["only"])
print("to check:", len(todo), "only on the storage host:", sum(r["only"] for r in todo), flush=True)
lock = threading.Lock(); n = [0]
def one(r):
    d = cf.probe(r["timestamp"], r["url"]); d["kind"] = "pdf"; d["only_storage"] = r["only"]; d["verdict"] = cf.verdict(d, "pdf")
    with lock:
        open(OUT, "a").write(json.dumps(d) + "\n"); n[0] += 1
        if n[0] % 100 == 0: print(n[0], "of", len(todo), flush=True)
with ThreadPoolExecutor(4) as ex:
    list(ex.map(one, todo))
print("done", flush=True)
