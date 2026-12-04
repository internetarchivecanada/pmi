"""Inventory of pmi.gov from the Wayback Machine capture index (inventory/pages/*.txt, made by cdx_index.py).

    python3 tools/inventory.py            # prints the counts, writes inventory/chosen.tsv and inventory/summary.json

For every address: the newest good copy (answered 200) from before the notice replaced the site, its kind
(page, PDF, image, ...), and whether the address was listed in the site's own November 2024 sitemap.
Nothing is fetched here; the index alone is read.
"""
import collections, glob, json, os, re
from urllib.parse import urlsplit

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "inventory")
CUTOFF = "20250131193707"   # first capture of the "temporarily unavailable" page at www.pmi.gov/ (UTC)
MIB = 1048576


def kind(mime, url):
    m = (mime or "").lower()
    path = urlsplit(url).path.lower()
    ext = os.path.splitext(path)[1]
    if "pdf" in m or ext == ".pdf":
        return "pdf"
    if "html" in m:
        return "page"
    if m.startswith("image/") or ext in (".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".ico"):
        return "image"
    if "css" in m or ext == ".css":
        return "css"
    if "javascript" in m or ext == ".js":
        return "js"
    if ext in (".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".zip", ".csv") or "officedocument" in m or "msword" in m or "ms-excel" in m or "ms-powerpoint" in m or "zip" in m:
        return "office/zip"
    if "font" in m or ext in (".woff", ".woff2", ".ttf", ".eot", ".otf"):
        return "font"
    if "json" in m:
        return "json"
    if "xml" in m:
        return "xml"
    if m.startswith("video/") or m.startswith("audio/") or ext in (".mp4", ".mp3", ".mov", ".webm"):
        return "media"
    return "other:" + (m or "?")


def rows():
    for f in sorted(glob.glob(os.path.join(HERE, "pages", "*.txt"))):
        for line in open(f, errors="replace"):
            p = line.rstrip("\n").split(" ")
            if len(p) < 7:
                continue
            if len(p) > 7:
                p = p[:2] + [" ".join(p[2:-4])] + p[-4:]
            yield p   # urlkey, ts, original, status, mime, digest, length


def main():
    caps = collections.defaultdict(list)
    n = 0
    hosts = collections.Counter()
    status = collections.Counter()
    first = "9"; last = "0"
    for k, ts, orig, st, mime, dig, ln in rows():
        n += 1
        caps[k].append((ts, orig, st, mime, dig, int(ln) if ln.isdigit() else 0))
        hosts[(urlsplit(orig).hostname or "?").lower()] += 1
        status[st] += 1
        first = min(first, ts); last = max(last, ts)
    print("captures:", n, "addresses:", len(caps), "first:", first, "last:", last)
    print("captures by host:", hosts.most_common(20))
    print("captures by status:", status.most_common(12))

    sm = set()
    f = os.path.join(HERE, "samples", "sitemap_urls.txt")
    if os.path.exists(f):
        sm = set(l.strip() for l in open(f) if l.strip())

    chosen = {}
    only_after = []      # addresses whose only 200 captures are after the cutoff
    never_ok = []        # addresses never captured with 200
    addr_host = collections.Counter()
    for k, v in caps.items():
        v.sort()
        ok_digests = set(d for ts, o, st, m, d, l in v if st == "200")
        good = [c for c in v if c[0] < CUTOFF and (c[2] == "200" or (c[3] == "warc/revisit" and c[4] in ok_digests))]
        full = [c for c in good if c[2] == "200"]
        if full:
            c = full[-1]
            # date the page was last seen unchanged (a revisit record of the same digest counts)
            seen_to = max([x[0] for x in good if x[4] == c[4]] + [c[0]])
            kd = kind(c[3], c[1])
            sizes = sorted(set(x[5] for x in full))
            chosen[k] = dict(key=k, ts=c[0], url=c[1], mime=c[3], digest=c[4], length=c[5], kind=kd, seen_to=seen_to,
                             n200=len(full), first200=full[0][0], max_len=max(sizes), n_digests=len(set(x[4] for x in full)))
            addr_host[(urlsplit(c[1]).hostname or "?").lower()] += 1
        elif any(c[2] == "200" for c in v):
            only_after.append(k)
        else:
            never_ok.append(k)

    kinds = collections.Counter(c["kind"] for c in chosen.values())
    print("\naddresses with a good copy before the notice:", len(chosen))
    print("  by host:", addr_host.most_common(12))
    for kd, cnt in kinds.most_common(30):
        print("   %-28s %7d" % (kd, cnt))
    print("addresses whose only good copies are after the cutoff:", len(only_after))
    print("addresses never captured with an OK answer:", len(never_ok))

    pages = [c for c in chosen.values() if c["kind"] == "page"]
    noq = [c for c in pages if "?" not in c["url"]]
    print("\npages:", len(pages), "without query string:", len(noq), "with:", len(pages) - len(noq))
    by_year = collections.Counter(c["ts"][:4] for c in noq)
    print("  pages (no query) by year of newest good copy:", sorted(by_year.items()))
    qparams = collections.Counter()
    for c in pages:
        q = urlsplit(c["url"]).query
        if q:
            qparams[re.split(r"[=&]", q)[0][:30]] += 1
    print("  query pages by first parameter:", qparams.most_common(25))
    sec = collections.Counter()
    for c in noq:
        parts = [p for p in urlsplit(c["url"]).path.split("/") if p]
        sec[parts[0] if len(parts) > 1 else "(top level)"] += 1
    print("  pages (no query) by first folder:", sec.most_common(30))

    pdfs = [c for c in chosen.values() if c["kind"] == "pdf"]
    by_year = collections.Counter(c["ts"][:4] for c in pdfs)
    print("\nPDFs:", len(pdfs), "by year of newest good copy:", sorted(by_year.items()))
    pdir = collections.Counter()
    for c in pdfs:
        parts = [p for p in urlsplit(c["url"]).path.split("/") if p]
        pdir["/".join(parts[:2]) if len(parts) > 2 else "/".join(parts[:1])] += 1
    print("  by folder:", pdir.most_common(15))
    near = [c for c in pdfs if 300000 <= c["length"] <= MIB + 4096]
    bigger = [c for c in pdfs if c["max_len"] > c["length"] * 1.05 + 2048]
    tot = sum(c["length"] for c in pdfs)
    print("  total size of chosen copies (compressed record sizes): %.2f GB" % (tot / 1e9))
    print("  chosen copy between 300 KB and 1 MiB (to test for the 1 MiB cut):", len(near))
    print("  chosen copy smaller than another good copy of the same address:", len(bigger))

    if sm:
        from_key = {}
        # compare on a normalised form: host without www, no scheme, lowercased, no trailing slash
        def norm(u):
            sp = urlsplit(u)
            h = (sp.hostname or "").lower().replace("www.", "")
            return h + sp.path.rstrip("/").lower() + ("?" + sp.query.lower() if sp.query else "")
        have = collections.defaultdict(list)
        for c in chosen.values():
            have[norm(c["url"])].append(c)
        miss = [u for u in sorted(sm) if norm(u) not in have]
        print("\nsite's own sitemap (2024-11-07 copies): %d addresses, %d have a good copy, %d do not" % (len(sm), len(sm) - len(miss), len(miss)))
        for u in miss[:40]:
            print("   missing:", u)
        old = [(have[norm(u)][0]["ts"], u) for u in sm if norm(u) in have and have[norm(u)][0]["ts"] < "20240101"]
        print("  sitemap addresses whose newest good copy is older than 2024:", len(old))
        json.dump(miss, open(os.path.join(HERE, "sitemap_missing.json"), "w"), indent=1)

    with open(os.path.join(HERE, "chosen.tsv"), "w") as o:
        o.write("kind\ttimestamp\turl\tmime\tlength\tn_good\tfirst_good\tlast_seen_same\tmax_len\n")
        for c in sorted(chosen.values(), key=lambda c: (c["kind"], c["url"])):
            o.write("\t".join(str(x) for x in (c["kind"], c["ts"], c["url"], c["mime"], c["length"], c["n200"], c["first200"], c["seen_to"], c["max_len"])) + "\n")
    with open(os.path.join(HERE, "only_after.txt"), "w") as o:
        for k in sorted(only_after):
            o.write(k + "\t" + caps[k][-1][1] + "\n")
    with open(os.path.join(HERE, "never_ok.txt"), "w") as o:
        for k in sorted(never_ok):
            o.write(k + "\t" + caps[k][-1][1] + "\t" + ",".join(sorted(set(c[2] for c in caps[k]))) + "\n")
    json.dump(dict(captures=n, addresses=len(caps), chosen=len(chosen), kinds=kinds, first=first, last=last, cutoff=CUTOFF,
                   only_after=len(only_after), never_ok=len(never_ok)), open(os.path.join(HERE, "summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
