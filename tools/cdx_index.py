"""Copy the Wayback Machine capture index (CDX) for pmi.gov and every host under it -> inventory/index.tsv

    python3 tools/cdx_index.py

One row per capture: urlkey, timestamp, original, statuscode, mimetype, digest, length.
"""
import os, time
import requests

OUT = os.path.join(os.path.dirname(__file__), "..", "inventory")
UA = "WaybackMachineLabs-Inventory/1.0 (Internet Archive)"
CDX = "https://web.archive.org/cdx/search/cdx"
FL = "urlkey,timestamp,original,statuscode,mimetype,digest,length"


def get(s, params):
    for attempt in range(12):
        try:
            r = s.get(CDX, params=params, timeout=600)
            if r.ok and "<html" not in r.text[:200].lower():
                return r.text
            print("  retry", attempt + 1, r.status_code, r.text[:60].replace("\n", " "), flush=True)
        except Exception as e:
            print("  retry", attempt + 1, repr(e)[:100], flush=True)
        time.sleep(20 + 10 * attempt)
    raise SystemExit("the capture index did not answer")


def main():
    s = requests.Session(); s.headers["User-Agent"] = UA
    base = dict(url="pmi.gov", matchType="domain")
    n = int(get(s, dict(base, showNumPages="true")).strip())
    print("pages:", n, flush=True)
    done_dir = os.path.join(OUT, "pages"); os.makedirs(done_dir, exist_ok=True)
    order = range(n - 1, -1, -1) if os.environ.get("CDX_REVERSE") else range(n)   # a second copy can work from the end
    for p in order:
        f = os.path.join(done_dir, "%04d.txt" % p)
        if os.path.exists(f):
            continue
        t = get(s, dict(base, fl=FL, page=p))
        bad = [l for l in t.splitlines() if len(l.split(" ")) < 7]
        if bad:
            raise SystemExit("page %d has %d short rows, e.g. %r" % (p, len(bad), bad[0][:200]))
        with open(f + ".tmp%d" % os.getpid(), "w") as o:
            o.write(t)
        os.rename(f + ".tmp%d" % os.getpid(), f)
        print("page", p + 1, "of", n, len(t.splitlines()), "rows", flush=True)
    if os.environ.get("CDX_REVERSE"):
        return
    rows = 0
    with open(os.path.join(OUT, "index.tsv"), "w") as out:
        for p in range(n):
            for line in open(os.path.join(done_dir, "%04d.txt" % p)):
                parts = line.rstrip("\n").split(" ")
                # original may not contain spaces in CDX output; keep 7 fields
                if len(parts) > 7:
                    parts = parts[:2] + [" ".join(parts[2:-4])] + parts[-4:]
                out.write("\t".join(parts) + "\n"); rows += 1
    print("rows:", rows, flush=True)


if __name__ == "__main__":
    main()
