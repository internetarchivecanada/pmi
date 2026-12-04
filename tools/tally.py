"""Final tally of the file checks against the picks (inventory/picks.tsv, picks_storage.tsv).  python3 tools/tally.py"""
import collections, csv, json, os, re
from urllib.parse import urlsplit, unquote
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "inventory")
chk = {}
for l in open(os.path.join(HERE, "file_checks.jsonl")):
    d = json.loads(l); k = (d["ts"], d["url"])
    if k not in chk or chk[k]["verdict"] != "whole":
        chk[k] = d
alt = {}
p = os.path.join(HERE, "file_checks_alt.jsonl")
if os.path.exists(p):
    for l in open(p):
        d = json.loads(l); alt[d["url"]] = d
rows = [r for r in csv.DictReader(open(os.path.join(HERE, "picks.tsv")), delimiter="\t")
        if r["host"] == "main" and r["kind"] in ("pdf", "office/zip") and r["junk"] == "False"]
c = collections.Counter(); left = []
for r in rows:
    d = chk.get((r["timestamp"], r["url"]))
    v = re.sub(r"\(.*", "", d["verdict"]).strip() if d else "not checked yet"
    if v != "whole" and r["url"] in alt:
        a = alt[r["url"]]
        v2 = v + " -> " + a["result"]
        if a["result"] != "whole copy found":
            left.append((r["version"], v, r["timestamp"], r["url"]))
        v = v2
    elif v != "whole":
        left.append((r["version"], v, r["timestamp"], r["url"]))
    c[(r["version"], r["kind"], v)] += 1
print("PDF and office files on www.pmi.gov / pmi.gov:", len(rows))
for k in sorted(c):
    print("  %-14s %-11s %-60s %5d" % (k + (c[k],)))
print("without a whole copy so far:", len(left))
for x in left:
    print("   ", x[0][:1], x[1], x[2], x[3][-95:])
# storage host
main = set()
for r in rows:
    m = re.search(r"/wp-content/uploads/(.+)$", unquote(urlsplit(r["url"]).path))
    if m: main.add(m.group(1).lower())
sc = collections.Counter(); sleft = []
for l in open(os.path.join(HERE, "file_checks_storage.jsonl")):
    d = json.loads(l)
    v = re.sub(r"\(.*", "", d["verdict"]).strip()
    sc[("only on storage host" if d.get("only_storage") else "also on www", v)] += 1
    if v != "whole": sleft.append((d.get("only_storage"), d["verdict"], d["ts"], d["url"]))
print("PDFs on the storage host:", sum(sc.values()))
for k in sorted(sc): print("  %-22s %-30s %5d" % (k + (sc[k],)))
for x in sleft: print("   ", x[0], x[1], x[2], x[3][-80:])
json.dump(dict(main={" | ".join(k): v for k, v in c.items()}, storage={" | ".join(k): v for k, v in sc.items()}, left=left), open(os.path.join(HERE, "file_tally.json"), "w"), indent=1)
