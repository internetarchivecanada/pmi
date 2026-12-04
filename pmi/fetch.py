"""Fetch the copies for the pmi.gov rebuild from the Wayback Machine (playback of captures as archived, id_).

    python -m pmi.fetch plan                 # what would be fetched (counts), no requests
    python -m pmi.fetch run [phase ...]      # phases, in this order by default: pages assets libs docs earlier
    python -m pmi.fetch status               # what is held and what is missing

Every file is taken from a capture listed in the capture index, newest good copy first (before the notice of
2025-01-31 19:37 UTC). The timestamp of the capture actually served is read from the address the Wayback Machine
answers with and recorded. The body is checked against the digest the index lists for that capture, and:
  pages      at least 1,500 bytes and not the notice page;
  PDFs       "%PDF-" at the start, "%%EOF" at the end, and not exactly 1 MiB (the cut Common Crawl uploads show);
  other      not an HTML page standing in for a file.
A copy that fails goes to the next capture of the same address. Anything with no usable copy goes to data/missing.jsonl.
Resumable: held files are skipped.
"""
import collections, html, json, os, re, sys, threading, time, zlib
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urljoin, urlsplit

import requests
import surt
import urllib3

from .common import (CUTOFF, DATA, JUNK, MIB, RAW, STUB_MARKS, UA, V3, b32, kind_of, load_index, local_path,
                     own, version)

WORKERS = int(os.environ.get("PMI_WORKERS", "6"))
LIMIT = int(os.environ.get("PMI_LIMIT", "0"))
CSSURL = re.compile(r"""url\(\s*['"]?([^'")]+?)['"]?\s*\)""")
CSSIMPORT = re.compile(r"""@import\s+['"]([^'"]+)['"]""")
ABS = re.compile(r"""(?:https?:)?(?:\\?/){2}(?:www\.|)(?:pmi\.gov|d1u4sg1s9ptc4z\.cloudfront\.net)(?:\\?/(?:[^\s"'()<>\\]|\\/)*)?""", re.I)
ATTR = re.compile(r"""\b(?:href|src|data-src|poster|data-orig-src|data-large_image|data-full_image|data-bg|srcset|data-srcset)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
lock = threading.Lock()
local = threading.local()
gap = threading.Lock()
last_start = [0.0]


def pause():
    """no more than about five requests a second, all workers together"""
    with gap:
        d = last_start[0] + 0.2 - time.time()
        if d > 0:
            time.sleep(d)
        last_start[0] = time.time()


def sess():
    if not hasattr(local, "s"):
        local.s = requests.Session()
        local.s.headers["User-Agent"] = UA
    return local.s


def decode(raw, enc):
    """the file as the site sent it: the archived bytes may themselves be gzip-compressed"""
    enc = (enc or "").lower()
    try:
        if "gzip" in enc:
            return zlib.decompress(raw, 16 + zlib.MAX_WBITS)
        if "deflate" in enc:
            try:
                return zlib.decompress(raw)
            except zlib.error:
                return zlib.decompress(raw, -zlib.MAX_WBITS)
    except zlib.error:
        pass
    return raw


def playback(ts, url, follow=True):
    """a response with .raw_bytes (what came over the wire) and .body (decoded)"""
    u = RAW.format(ts=ts, url=url)
    for attempt in range(7):
        pause()
        try:
            r = sess().get(u, timeout=(20, 200), allow_redirects=follow, stream=True)
            raw = r.raw.read(decode_content=False) if r.status_code == 200 else b""
        except (requests.RequestException, urllib3.exceptions.HTTPError, OSError):
            time.sleep(10 * (attempt + 1))
            continue
        r.close()
        if r.status_code == 429:
            time.sleep(60 * (attempt + 1))
            continue
        body = decode(raw, r.headers.get("content-encoding"))
        if r.status_code >= 500 or b"Internet Archive: Temporarily Offline" in body[:600]:
            time.sleep(15 * (attempt + 1))
            continue
        r.raw_bytes, r.body = raw, body
        return r
    return None


# ------------------------------------------------------------------ checks
def valid(body, kind, mime):
    head = body[:2048]
    if len(body) == MIB:                     # cut at exactly 1 MiB (Common Crawl uploads): a whole copy is never that size
        return False
    if kind == "page":
        return len(body) >= 1500 and b"</html" in body[-4096:].lower() and not (len(body) < 30000 and any(m in body for m in STUB_MARKS))
    if kind == "pdf":
        return len(body) != MIB and b"%PDF-" in head and b"%%EOF" in body[-2048:]
    if kind == "office":
        return len(body) not in (0, MIB) and not head.lstrip()[:15].lower().startswith((b"<!doctype html", b"<html"))
    if len(body) == 0:
        return False
    if head.lstrip()[:15].lower().startswith((b"<!doctype html", b"<html")) and "html" not in mime:
        return False
    return True


def attempt(ts, url, kind, mime, digests):
    r = playback(ts, url)
    if r is None:
        return None, "no answer from the Wayback Machine"
    if r.status_code != 200:
        return None, "answered %d" % r.status_code
    m = re.search(r"/web/(\d{14})", r.url)
    served = m.group(1) if m else ts
    if served >= CUTOFF:
        return None, "served the notice page's capture (%s)" % served
    body = r.body
    if not valid(body, kind, mime):
        return None, "failed the check (%d bytes, capture %s)" % (len(body), served)
    exp = digests.get(served)
    return body, dict(served=served, digest_ok=((b32(r.raw_bytes) == exp) or (b32(body) == exp)) if exp else None, size=len(body))


# ------------------------------------------------------------------ plan
def page_ok(orig):
    q = parse_qs(urlsplit(orig).query)
    return not q or set(q) == {"sf_paged"} or set(q) == {"lang"}


def make_plan(caps, good):
    pages, docs, earlier, libs, media = [], {}, [], [], []
    third = set()
    ver12 = collections.defaultdict(list)
    for k, g in good.items():
        ts, orig, st, mime, dg, ln = g[-1]
        if JUNK.search(orig):
            continue
        kd = kind_of(mime, orig)
        ver = version(ts)
        if kd == "page" and ver == 3 and page_ok(orig) and "pmi.gov" in orig:
            pages.append(dict(kind="page", key=k, cands=[(c[0], c[1], c[3]) for c in reversed(g[-16:])]))
        elif kd in ("pdf", "office") and ver == 3:
            third.add(dg)
            lp = local_path(orig, mime)
            d = docs.setdefault(lp, dict(kind=kd, key=k, path=lp, keys=[], cands=[]))
            d["keys"].append(k)
            d["cands"] += [(c[0], c[1], c[3]) for c in g]
        elif kd == "media" and ver == 3:
            media.append(dict(kind="media", key=k, cands=[(c[0], c[1], c[3]) for c in reversed(g[-4:])]))
        elif kd in ("pdf", "office") and ver in (1, 2):
            ver12[dg].append((k, g))
    for lp, d in docs.items():
        d["cands"] = sorted(set(d["cands"]), reverse=True)[:8]       # newest first
    docs = list(docs.values())
    for dg, lst in ver12.items():
        if dg in third:
            continue
        # one address for each file: no query string, https, www, newest
        def rank(kg):
            k, g = kg
            o = g[-1][1]
            return (bool(urlsplit(o).query), not o.startswith("https://www."), len(o), -int(g[-1][0]))
        k, g = sorted(lst, key=rank)[0]
        orig = g[-1][1]
        path = "earlier/" + local_path(orig, g[-1][3]).lstrip("/")
        earlier.append(dict(kind=kind_of(g[-1][3], orig), key=k, path=path, keys=[x[0] for x in lst], digest=dg,
                            cands=[(c[0], c[1], c[3]) for c in reversed(g[-5:])] + [(c[0], c[1], c[3]) for kk, gg in lst if kk != k for c in gg[-1:]]))
    for k, v in caps.items():
        if k in good:
            continue
        r = [c for c in v if c[2] in ("301", "302") and c[0] < CUTOFF and c[0] >= V3]
        if not r:
            continue
        ts, orig = r[-1][0], r[-1][1]
        sp = urlsplit(orig)
        parts = [x for x in sp.path.split("/") if x]
        if len(parts) == 1 and "." not in parts[0] and not sp.query and not JUNK.search(orig) and "pmi.gov" in orig:
            libs.append(dict(kind="lib", key=k, ts=ts, url=orig))
    return pages, docs, earlier, libs, media


# ------------------------------------------------------------------ manifest
os.makedirs(os.path.join(DATA, "raw"), exist_ok=True)
MF = os.path.join(DATA, "manifest.jsonl")
MISS = os.path.join(DATA, "missing.jsonl")
LIBS = os.path.join(DATA, "libs.jsonl")


def load_jsonl(p, keyf):
    out = {}
    if os.path.exists(p):
        for line in open(p):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            out[keyf(d)] = d
    return out


def add(p, rec):
    with lock:
        with open(p, "a") as o:
            o.write(json.dumps(rec) + "\n")


def save(t, body, info, ts, url, mime, caps):
    path = t.get("path") or local_path(url, mime)
    f = os.path.join(DATA, "raw", path)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    tmp = f + ".part"
    open(tmp, "wb").write(body)
    os.replace(tmp, f)
    kd = t["kind"] if t["kind"] not in ("asset", "media") else kind_of(mime, url)
    rec = dict(key=t["key"], url=url, req=ts, ts=info["served"], mime=mime, path=path, size=info["size"], kind=kd, digest_ok=info["digest_ok"],
               host=urlsplit(url).hostname)
    add(MF, rec)
    for k2 in t.get("keys", []):
        if k2 != t["key"]:
            r2 = dict(rec); r2["key"] = k2; r2["alias"] = True
            add(MF, r2)
    return rec


def do(t, held, caps):
    if t["key"] in held:
        return held[t["key"]]
    digests = {}
    for k in [t["key"]] + t.get("keys", []):
        for c in caps.get(k, []):
            digests.setdefault(c[0], c[4])
    why = "no capture to try"
    for ts, url, mime in t["cands"][:16]:
        body, info = attempt(ts, url, t["kind"], mime, digests)
        if body is None:
            why = info
            continue
        rec = save(t, body, info, ts, url, mime, caps)
        with lock:
            held[t["key"]] = rec
        return rec
    add(MISS, dict(key=t["key"], kind=t["kind"], url=t["cands"][0][1] if t["cands"] else "", ts=t["cands"][0][0] if t["cands"] else "", why=why))
    return None


def run_batch(tasks, held, caps, label):
    todo = [t for t in tasks if t["key"] not in held]
    print("%s: %d to fetch (%d already held)" % (label, len(todo), len(tasks) - len(todo)), flush=True)
    if LIMIT:
        todo = todo[:LIMIT]
    got = miss = 0
    t0 = time.time()
    with ThreadPoolExecutor(WORKERS) as ex:
        for i, rec in enumerate(ex.map(lambda t: do(t, held, caps), todo)):
            if rec:
                got += 1
            else:
                miss += 1
            if (i + 1) % 100 == 0:
                print("  %s %d/%d  got %d, none %d  %.0f min" % (label, i + 1, len(todo), got, miss, (time.time() - t0) / 60), flush=True)
    print("%s done: got %d, no usable copy %d" % (label, got, miss), flush=True)


# ------------------------------------------------------------------ discovery of what pages and style sheets use
def urls_in(text, base):
    out = set()
    for m in ABS.finditer(text):
        u = m.group(0).replace("\\/", "/")
        u = re.split(r"&quot;|&#0?39;|&#x27;|&amp;quot", u)[0]
        out.add(urljoin(base, html.unescape(u).rstrip(".,;:!")))
    return out


def discover(rec):
    f = os.path.join(DATA, "raw", rec["path"])
    out = set()
    if rec["kind"] == "page":
        data = open(f, "rb").read().decode("utf-8", "replace")
        out |= urls_in(data, rec["url"])
        for m in ATTR.finditer(data):
            v = html.unescape((m.group(1) if m.group(1) is not None else m.group(2)).strip())
            for part in v.split(","):
                part = part.strip().split(" ")[0] if part.strip() else ""
                if part and not part.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
                    out.add(urljoin(rec["url"], part))
        css = data
    elif rec["kind"] == "css":
        css = open(f, encoding="utf-8", errors="replace").read()
    else:
        return set()
    for m in CSSURL.findall(css) + CSSIMPORT.findall(css):
        if not m.startswith("data:"):
            out.add(urljoin(rec["url"], html.unescape(m.strip())))
    return set(x.split("#")[0] for x in out if own(x))


def assets_phase(good, caps, held):
    pages_and_css = [r for r in held.values() if r["kind"] in ("page", "css")]
    done_scan = set()
    rounds = 0
    while True:
        rounds += 1
        tasks = {}
        for rec in pages_and_css:
            if rec["path"] in done_scan:
                continue
            done_scan.add(rec["path"])
            for u in discover(rec):
                if JUNK.search(u) or "?s=" in u or "/wp-json/" in u or "/xmlrpc" in u or "/feed" in u or "/wp-admin" in u:
                    continue
                try:
                    k = surt.surt(u)
                except Exception:
                    continue
                if k not in good:
                    k0 = surt.surt(u.split("?")[0]) if "?" in u else None
                    if k0 and k0 in good and kind_of(good[k0][-1][3], good[k0][-1][1]) not in ("page",):
                        k = k0
                    else:
                        continue
                g = good[k]
                kd = kind_of(g[-1][3], g[-1][1])
                if kd == "page" or k in held or k in tasks:
                    continue
                tasks[k] = dict(kind="asset", key=k, cands=[(c[0], c[1], c[3]) for c in reversed(g[-4:])])
        if not tasks:
            break
        print("assets round %d: %d new addresses found" % (rounds, len(tasks)), flush=True)
        run_batch(list(tasks.values()), held, caps, "assets")
        pages_and_css = [r for r in held.values() if r["kind"] in ("page", "css") and r["path"] not in done_scan]
        if LIMIT:
            break


def libs_phase(libs, caps):
    done = load_jsonl(LIBS, lambda d: d["key"])
    todo = [x for x in libs if x["key"] not in done]
    print("library addresses: %d to read (%d done)" % (len(todo), len(libs) - len(todo)), flush=True)
    if LIMIT:
        todo = todo[:LIMIT]

    def one(x):
        r = playback(x["ts"], x["url"], follow=False)
        rec = dict(key=x["key"], url=x["url"], ts=x["ts"], status=r.status_code if r is not None else 0, target="", target_ts="")
        if r is not None and r.status_code in (301, 302, 303, 307, 308):
            loc = r.headers.get("location", "")
            m = re.match(r"https?://web\.archive\.org/web/(\d+)[a-z_]*/(.*)", loc)
            rec["target"] = m.group(2) if m else loc
            rec["target_ts"] = m.group(1)[:14] if m else ""
        add(LIBS, rec)
        return rec
    with ThreadPoolExecutor(WORKERS) as ex:
        n = sum(1 for _ in ex.map(one, todo))
    print("library addresses read:", n, flush=True)


def repair(held):
    """drop held files that fail today's check (cut at 1 MiB, page without its end) so run fetches them again. Not while run is running."""
    bad = []
    for r in held.values():
        if r.get("alias"):
            continue
        try:
            body = open(os.path.join(DATA, "raw", r["path"]), "rb").read()
        except OSError:
            bad.append(r)
            continue
        kd = r["kind"] if r["kind"] in ("page", "pdf", "office") else "asset"
        if not valid(body, kd, r["mime"]):
            bad.append(r)
    paths = set(r["path"] for r in bad)
    for r in bad:
        try:
            os.remove(os.path.join(DATA, "raw", r["path"]))
        except OSError:
            pass
    keep = [r for r in held.values() if r["path"] not in paths]
    with open(MF + ".new", "w") as o:
        for r in keep:
            o.write(json.dumps(r) + "\n")
    os.replace(MF + ".new", MF)
    if os.path.exists(MISS):
        os.remove(MISS)
    print("dropped %d of %d held files that fail the check" % (len(bad), len(bad) + len(keep)), collections.Counter(r["kind"] for r in bad), flush=True)


def verify(held, caps):
    """re-ask for every held copy whose digest did not match (the archived bytes may have been compressed) and compare properly"""
    bad = [r for r in held.values() if not r.get("alias") and r["digest_ok"] is not True and r["req"] == r["ts"]]
    print("to verify:", len(bad), flush=True)
    if LIMIT:
        bad = bad[:LIMIT]

    def one(r):
        digests = {c[0]: c[4] for c in caps.get(r["key"], [])}
        resp = playback(r["req"], r["url"])
        if resp is None or resp.status_code != 200:
            return r, None
        m = re.search(r"/web/(\d{14})", resp.url)
        if not m or m.group(1) != r["req"]:
            return r, None
        exp = digests.get(r["req"])
        same = open(os.path.join(DATA, "raw", r["path"]), "rb").read() == resp.body if r["kind"] != "css" else None
        return r, dict(match=bool(exp) and (b32(resp.raw_bytes) == exp or b32(resp.body) == exp), same=same)
    n = collections.Counter()
    with ThreadPoolExecutor(WORKERS) as ex:
        for r, res in ex.map(one, bad):
            if res is None:
                n["could not re-check"] += 1
            elif res["match"]:
                n["digest matches"] += 1
                r2 = dict(r); r2["digest_ok"] = True
                add(MF, r2)
            else:
                n["still differs"] += 1
                add(MISS.replace("missing", "digest-mismatch"), dict(key=r["key"], url=r["url"], ts=r["req"], kind=r["kind"]))
    print("verify:", dict(n), flush=True)


# ------------------------------------------------------------------ commands
def main():
    cmd = (sys.argv[1:] or [""])[0]
    if cmd not in ("plan", "run", "status", "verify", "repair"):
        print(__doc__)
        return
    caps, good, stubs = load_index()
    pages, docs, earlier, libs, media = make_plan(caps, good)
    held = load_jsonl(MF, lambda d: d["key"])
    if cmd == "plan":
        print("pages: %d  documents (third site, by file): %d  media: %d  earlier-only documents: %d  library addresses: %d" %
              (len(pages), len(docs), len(media), len(earlier), len(libs)))
        return
    if cmd == "status":
        c = collections.Counter(r["kind"] for r in held.values() if not r.get("alias"))
        print("held:", dict(c), "size %.2f GB" % (sum(r["size"] for r in held.values() if not r.get("alias")) / 1e9))
        print("digest ok:", collections.Counter(str(r["digest_ok"]) for r in held.values() if not r.get("alias")))
        miss = load_jsonl(MISS, lambda d: d["key"])
        print("missing:", collections.Counter(m["kind"] for m in miss.values()))
        print("library addresses read:", len(load_jsonl(LIBS, lambda d: d["key"])), "of", len(libs))
        return
    if cmd == "verify":
        verify(held, caps)
        return
    if cmd == "repair":
        repair(held)
        return
    phases = sys.argv[2:] or ["pages", "assets", "libs", "docs", "earlier"]
    if "pages" in phases:
        # the home page first, then the rest
        pages.sort(key=lambda t: (urlsplit(t["cands"][0][1]).path not in ("", "/"), t["cands"][0][1]))
        run_batch(pages, held, caps, "pages")
    if "assets" in phases:
        assets_phase(good, caps, held)
        run_batch(media, held, caps, "media")
    if "libs" in phases:
        libs_phase(libs, caps)
    if "docs" in phases:
        run_batch(docs, held, caps, "documents")
    if "earlier" in phases:
        run_batch(earlier, held, caps, "earlier documents")
    print("finished", time.strftime("%F %T"), flush=True)


if __name__ == "__main__":
    main()
