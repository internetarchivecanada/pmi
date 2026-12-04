"""Two small samples against the Wayback Machine (about 120 requests):
  1. where the library's forwarding addresses pointed (redirect-only addresses of the third site),
  2. whether the chosen page copies of the third site are played back at their own capture time.
"""
import csv, json, os, random, re, time
from urllib.parse import urlsplit, unquote
import requests
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "inventory")
UA = "WaybackMachineLabs-Inventory/1.0 (Internet Archive)"
s = requests.Session(); s.headers["User-Agent"] = UA
random.seed(11)

def ask(ts, url, method="GET"):
    u = "https://web.archive.org/web/%sid_/%s" % (ts, url)
    for a in range(6):
        try:
            r = s.request(method, u, allow_redirects=False, timeout=90, stream=True)
            if r.status_code in (429, 500, 502, 503, 504):
                r.close(); time.sleep(15 + 10 * a); continue
            out = (r.status_code, r.headers.get("location", ""), r.headers.get("x-archive-redirect-reason", ""), r.headers.get("content-type", ""))
            r.close(); return out
        except Exception:
            time.sleep(10)
    return (0, "", "", "")

picks = list(csv.DictReader(open(os.path.join(HERE, "picks.tsv")), delimiter="\t"))
have = {}
for p in picks:
    if p["host"] == "main":
        have[unquote(urlsplit(p["url"]).path).lower()] = p
red = [l.rstrip("\n").split("\t") for l in open(os.path.join(HERE, "redirect_only_v3.tsv"))]
res = dict(redirects=[], pages=[])
for ts, url in random.sample(red, 60):
    st, loc, why, ct = ask(ts, url)
    m = re.match(r"https?://web\.archive\.org/web/(\d+)[a-z_]*/(.*)", loc)
    target = m.group(2) if m else loc
    tp = unquote(urlsplit(target).path).lower()
    ext = os.path.splitext(tp)[1]
    held = have.get(tp)
    res["redirects"].append(dict(ts=ts, url=url, status=st, target=target, why=why, ext=ext, held=bool(held), held_kind=held["kind"] if held else None))
    time.sleep(0.5)
pages = [p for p in picks if p["host"] == "main" and p["version"].startswith("3") and p["kind"] == "page" and p["junk"] == "False" and p["query"] == "False"]
for p in random.sample(pages, 60):
    st, loc, why, ct = ask(p["timestamp"], p["url"], "HEAD")
    m = re.search(r"/web/(\d{14})", loc)
    res["pages"].append(dict(ts=p["timestamp"], url=p["url"], status=st, to=m.group(1) if m else "", why=why))
    time.sleep(0.5)
json.dump(res, open(os.path.join(HERE, "sample_checks.json"), "w"), indent=1)
import collections
print("forwarding addresses sampled:", len(res["redirects"]))
print("  by answer:", collections.Counter(r["status"] for r in res["redirects"]))
print("  target file type:", collections.Counter(r["ext"] or "(page)" for r in res["redirects"]).most_common())
print("  target has a good copy in the index:", sum(r["held"] for r in res["redirects"]))
for r in res["redirects"][:8]: print("   ", r["url"], "->", r["target"][:110], r["held"])
print("pages sampled:", len(res["pages"]))
print("  by answer:", collections.Counter(r["status"] for r in res["pages"]))
for r in res["pages"]:
    if r["status"] != 200: print("   ", r["ts"], r["url"], r["status"], r["to"], r["why"])
