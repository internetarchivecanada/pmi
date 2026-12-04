"""Check that the chosen Wayback copy of every PDF and office file is whole.  Reads inventory/chosen.tsv.

    python3 tools/check_files.py            # asks the Wayback Machine about each chosen copy (no downloads)
    python3 tools/check_files.py report     # prints the counts
    python3 tools/check_files.py alt        # for copies that are cut short or not played back, tries the other captures

For each copy we ask for the last 1,024 bytes only (a Range request on the id_ address).  Recorded:
  - whether the Wayback Machine plays back that capture or sends us to another one (and which),
  - the size of the archived file, and the size the pmi.gov server said it was sending (x-archive-orig-content-length),
  - for PDFs, whether "%%EOF" is in the tail.
A copy is "cut short" if it is exactly 1,048,576 bytes (1 MiB), or smaller than the server said, or a PDF with no %%EOF.
"""
import collections, glob, json, os, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import requests

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "inventory")
UA = "WaybackMachineLabs-Inventory/1.0 (Internet Archive)"
CUTOFF = "20250131193707"
MIB = 1048576
OUT = os.path.join(HERE, "file_checks.jsonl")
ALT = os.path.join(HERE, "file_checks_alt.jsonl")
local = threading.local()
lock = threading.Lock()


def sess():
    if not hasattr(local, "s"):
        local.s = requests.Session(); local.s.headers["User-Agent"] = UA
    return local.s


def probe(ts, url):
    """ask for the tail of one capture; returns a dict"""
    u = "https://web.archive.org/web/%sid_/%s" % (ts, url)
    for attempt in range(8):
        try:
            r = sess().get(u, headers={"Range": "bytes=-1024"}, allow_redirects=False, timeout=90)
        except Exception:
            time.sleep(10 + 10 * attempt); continue
        if r.status_code in (429, 500, 502, 503, 504) or b"Temporarily Offline" in r.content[:400]:
            time.sleep(15 + 15 * attempt); continue
        d = dict(ts=ts, url=url, status=r.status_code)
        if r.status_code in (301, 302, 307):
            loc = r.headers.get("location", "")
            m = re.search(r"/web/(\d{14})", loc)
            d["redirect_ts"] = m.group(1) if m else ""
            d["redirect"] = loc[:300]
            return d
        h = r.headers
        size = None
        cr = h.get("content-range", "")
        m = re.search(r"/(\d+)$", cr)
        if m:
            size = int(m.group(1))
        elif r.status_code == 200 and h.get("content-length", "").isdigit():
            size = int(h["content-length"])
        elif r.status_code == 200:
            size = len(r.content)
        d["size"] = size
        oc = h.get("x-archive-orig-content-length", "")
        d["orig_len"] = int(oc) if oc.isdigit() else None
        d["type"] = h.get("content-type", "")[:60]
        tail = r.content[-1024:]
        d["eof"] = b"%%EOF" in tail
        d["head_pdf"] = None
        return d
    return dict(ts=ts, url=url, status=0)


def verdict(d, kind):
    if d.get("status") in (301, 302, 307):
        return "not played back (sent to %s)" % (d.get("redirect_ts") or "?")
    if d.get("status") not in (200, 206):
        return "no answer (%s)" % d.get("status")
    size, orig = d.get("size"), d.get("orig_len")
    if size == MIB:
        return "cut at 1 MiB"
    if size is not None and orig and size < orig:
        return "smaller than the server said"
    if kind == "pdf" and not d.get("eof"):
        return "PDF without %%EOF at the end"
    if size is not None and size < 200:
        return "tiny"
    return "whole"


def chosen():
    rows = []
    with open(os.path.join(HERE, "chosen.tsv")) as f:
        next(f)
        for line in f:
            p = line.rstrip("\n").split("\t")
            if p[0] in ("pdf", "office/zip") and "//uat.pmi.gov" not in p[2]:
                rows.append(dict(kind=p[0], ts=p[1], url=p[2], length=int(p[4])))
    return rows


def run():
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            d = json.loads(line); done.add((d["ts"], d["url"]))
    todo = [r for r in chosen() if (r["ts"], r["url"]) not in done]
    todo.sort(key=lambda r: r["ts"], reverse=True)      # the newest site's files first
    print("to check:", len(todo), "already done:", len(done), flush=True)
    n = [0]

    def one(r):
        d = probe(r["ts"], r["url"])
        d["kind"] = r["kind"]; d["verdict"] = verdict(d, r["kind"])
        with lock:
            with open(OUT, "a") as o:
                o.write(json.dumps(d) + "\n")
            n[0] += 1
            if n[0] % 200 == 0:
                print(n[0], "of", len(todo), flush=True)
    with ThreadPoolExecutor(int(os.environ.get("THREADS", "8"))) as ex:
        list(ex.map(one, todo))
    print("done", flush=True)


def load(path):
    out = {}
    if os.path.exists(path):
        for line in open(path):
            d = json.loads(line); out[(d["ts"], d["url"])] = d
    return out


def report():
    ch = load(OUT)
    c = collections.Counter((d["kind"], re.sub(r"\(sent to \d+\)", "(sent to another capture)", d["verdict"])) for d in ch.values())
    for (k, v), cnt in sorted(c.items()):
        print("%-11s %-45s %6d" % (k, v, cnt))
    tot = sum(d.get("size") or 0 for d in ch.values() if d["verdict"] == "whole")
    print("whole files: %.2f GB" % (tot / 1e9))
    if os.path.exists(ALT):
        a = collections.Counter(json.loads(l)["result"] for l in open(ALT))
        print("second look at the others:", dict(a))


def all_captures():
    """urlkey-less: original url (normalised) -> [(ts, original, length)] for 200 captures before the cutoff"""
    caps = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(HERE, "pages", "*.txt"))):
        for line in open(f, errors="replace"):
            p = line.rstrip("\n").split(" ")
            if len(p) >= 7 and p[-4] == "200" and p[1] < CUTOFF:
                caps[p[0]].append((p[1], " ".join(p[2:-4]), int(p[-1]) if p[-1].isdigit() else 0))
    return caps


def alt():
    """for each chosen copy that is not whole, look for a whole one among the other captures of that address"""
    ch = load(OUT)
    bad = [d for d in ch.values() if d["verdict"] != "whole"]
    caps = all_captures()
    by_url = {}
    for k, v in caps.items():
        for ts, orig, ln in v:
            by_url[orig] = k
    done = set(json.loads(l)["url"] for l in open(ALT)) if os.path.exists(ALT) else set()
    todo = [d for d in bad if d["url"] not in done]
    print("not whole:", len(bad), "to look at:", len(todo), flush=True)

    def one(d):
        k = by_url.get(d["url"])
        others = sorted(caps.get(k, []), key=lambda x: (-x[2], x[0]))   # largest first, a whole copy is never smaller
        tried = 0; result = "no whole copy found"; pick = None
        seen_ts = {d["ts"]}
        if d.get("redirect_ts"):
            # the Wayback Machine sent us to another capture; if that one is before the cutoff, test it first
            if d["redirect_ts"] < CUTOFF:
                others.insert(0, (d["redirect_ts"], d["url"], 0))
        for ts, orig, ln in others:
            if ts in seen_ts or tried >= 8:
                continue
            seen_ts.add(ts); tried += 1
            p = probe(ts, orig)
            if verdict(p, d["kind"]) == "whole":
                result = "whole copy found"; pick = dict(ts=ts, url=orig, size=p.get("size")); break
        with lock:
            with open(ALT, "a") as o:
                o.write(json.dumps(dict(url=d["url"], kind=d["kind"], first=d["verdict"], n_other=len(others), tried=tried, result=result, pick=pick)) + "\n")
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, todo))
    print("done", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    dict(run=run, report=report, alt=alt)[cmd]()
