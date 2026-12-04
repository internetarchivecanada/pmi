"""Copy the Wayback Machine capture index for one more host -> inventory/<name>.tsv   (python3 tools/cdx_host.py HOST NAME)"""
import os, sys, time, requests
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "inventory")
UA = "WaybackMachineLabs-Inventory/1.0 (Internet Archive)"
CDX = "https://web.archive.org/cdx/search/cdx"
host, name = sys.argv[1], sys.argv[2]
s = requests.Session(); s.headers["User-Agent"] = UA
def get(params):
    for a in range(12):
        try:
            r = s.get(CDX, params=params, timeout=600)
            if r.ok and "<html" not in r.text[:200].lower():
                return r.text
            print("  retry", a + 1, r.status_code, flush=True)
        except Exception as e:
            print("  retry", a + 1, repr(e)[:80], flush=True)
        time.sleep(20 + 10 * a)
    raise SystemExit("no answer")
base = dict(url=host, matchType="host")
n = int(get(dict(base, showNumPages="true")).strip())
print("pages:", n, flush=True)
rows = 0
with open(os.path.join(OUT, name + ".tsv.tmp"), "w") as out:
    for p in range(n):
        t = get(dict(base, fl="urlkey,timestamp,original,statuscode,mimetype,digest,length", page=p))
        for line in t.splitlines():
            parts = line.split(" ")
            if len(parts) > 7:
                parts = parts[:2] + [" ".join(parts[2:-4])] + parts[-4:]
            if len(parts) == 7:
                out.write("\t".join(parts) + "\n"); rows += 1
        print("page", p + 1, "of", n, flush=True)
os.rename(os.path.join(OUT, name + ".tsv.tmp"), os.path.join(OUT, name + ".tsv"))
print("rows:", rows, flush=True)
