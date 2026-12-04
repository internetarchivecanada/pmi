"""The pmi.gov inventory by site version, from the capture index alone (inventory/index.tsv).

    python3 tools/report.py        # prints the counts, writes inventory/picks.tsv (one row per address we would use)

A "good copy" answered 200 before the notice, is not one of the stub answers the server gave for many different
addresses, and is on www.pmi.gov or pmi.gov (the test host uat.pmi.gov is counted apart).
The version a copy belongs to is read from its capture date:
    first site  (plain HTML pages)   before 2014-07-09
    second site (Sitefinity)         2014-07-09 to 2021-08-10
    third site  (WordPress)          2021-08-11 to 2025-01-31
(dates of the first homepage capture of each new design).
"""
import collections, json, os, re
from urllib.parse import urlsplit

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "inventory")
CUTOFF = "20250131193707"
V2 = "20140709154120"
V3 = "20210811192810"
EMPTY = "3I42H3S6NNFQ2MSVX7XZKYAYSCX5QBYJ"
JUNK = re.compile(r"(%22|%27|%3c|%3e|&quot;|&amp;|&rsquo|['\"<>{}\\]|%20%20|%c2%a0|%e2%80|/\.well-known/|/embed/?$|/feed/?$|/wp-json/|/xmlrpc|aspxerrorpath|returnurl|/trackback/?$|\.\.\.|/\*|\s)", re.I)


def version(ts):
    return "1 first site" if ts < V2 else "2 second site" if ts < V3 else "3 third site"


def kind(mime, url):
    m = (mime or "").lower()
    ext = os.path.splitext(urlsplit(url).path.lower())[1]
    if "pdf" in m or ext == ".pdf":
        return "pdf"
    if ext in (".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".zip", ".csv") or "officedocument" in m or "msword" in m or "ms-excel" in m or "ms-powerpoint" in m or m.endswith("/zip"):
        return "office/zip"
    if "html" in m:
        return "page"
    if m.startswith("image/") or ext in (".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".ico"):
        return "image"
    if "css" in m or ext == ".css":
        return "css"
    if "javascript" in m or ext == ".js":
        return "js"
    if "font" in m or ext in (".woff", ".woff2", ".ttf", ".eot", ".otf"):
        return "font"
    if m.startswith("video/") or m.startswith("audio/") or ext in (".mp4", ".mp3", ".mov", ".webm", ".wmv", ".flv"):
        return "media"
    if "flash" in m or ext == ".swf":
        return "flash"
    if "json" in m:
        return "json"
    if "xml" in m:
        return "xml"
    return "other"


def main():
    caps = collections.defaultdict(list)
    for line in open(os.path.join(HERE, "index.tsv"), errors="replace"):
        p = line.rstrip("\n").split("\t")
        if len(p) == 7:
            caps[p[0]].append(p[1:])     # ts, original, status, mime, digest, length
    # stub answers: the same HTML body served for five or more different addresses
    seen = collections.defaultdict(set)
    for k, v in caps.items():
        for ts, o, st, m, d, l in v:
            if st == "200" and "html" in m:
                seen[d].add(k)
    stubs = set(d for d, ks in seen.items() if len(ks) >= 5) | {EMPTY}
    print("stub bodies (same HTML at 5 or more addresses):", len(stubs) - 1)

    picks = []
    counts = collections.Counter()
    redirect_only = []
    for k, v in caps.items():
        v.sort()
        uat = k.startswith("gov,pmi,uat)")
        before = [c for c in v if c[0] < CUTOFF]
        good = [c for c in before if c[2] == "200" and c[4] not in stubs and not ("html" in c[3] and c[5].isdigit() and int(c[5]) < 600)]
        if not good:
            if before and not uat and all(c[2] in ("301", "302", "-") for c in before) and any(c[2] in ("301", "302") for c in before):
                last = [c for c in before if c[2] in ("301", "302")][-1]
                redirect_only.append((k, last[0], last[1]))
            continue
        c = good[-1]
        kd = kind(c[3], c[1])
        junk = bool(JUNK.search(c[1]))
        ver = version(c[0])
        sp = urlsplit(c[1])
        q = bool(sp.query)
        host = "uat" if uat else "main"
        counts[(host, ver, kd, "junk" if junk else "query" if (q and kd == "page") else "plain")] += 1
        picks.append(dict(key=k, host=host, version=ver, kind=kd, junk=junk, query=q, ts=c[0], url=c[1], mime=c[3], length=int(c[5]) if c[5].isdigit() else 0,
                          n_good=len(good), first=good[0][0]))

    print("\naddresses with a good copy before the notice, www.pmi.gov and pmi.gov:", sum(1 for p in picks if p["host"] == "main"))
    print("on the test host uat.pmi.gov (left out below):", sum(1 for p in picks if p["host"] == "uat"))
    main_p = [p for p in picks if p["host"] == "main"]
    for ver in ("1 first site", "2 second site", "3 third site"):
        vp = [p for p in main_p if p["version"] == ver]
        c = collections.Counter()
        for p in vp:
            if p["junk"]:
                c["(junk addresses)"] += 1
            elif p["kind"] == "page":
                c["pages with a query string" if p["query"] else "pages"] += 1
            else:
                c[p["kind"]] += 1
        size = sum(p["length"] for p in vp if not p["junk"])
        print("\n%s — newest good copy dated in this period: %d addresses, %.2f GB (compressed sizes)" % (ver, len(vp), size / 1e9))
        for kd, n in c.most_common():
            print("    %-28s %6d" % (kd, n))
        pages = [p for p in vp if p["kind"] == "page" and not p["junk"] and not p["query"]]
        sec = collections.Counter()
        for p in pages:
            parts = [x for x in urlsplit(p["url"]).path.split("/") if x]
            sec[parts[0].lower() if len(parts) > 1 else "(top level)"] += 1
        print("    pages by first folder:", sec.most_common(14))
        qp = collections.Counter(re.split(r"[=&]", urlsplit(p["url"]).query)[0][:24] for p in vp if p["kind"] == "page" and p["query"] and not p["junk"])
        if qp:
            print("    query pages by parameter:", qp.most_common(10))
        pdf = collections.Counter()
        for p in vp:
            if p["kind"] in ("pdf", "office/zip") and not p["junk"]:
                parts = [x for x in urlsplit(p["url"]).path.split("/") if x]
                pdf["/".join(parts[:2]).lower() if len(parts) > 2 else "/".join(parts[:1]).lower()] += 1
        print("    PDFs and office files by folder:", pdf.most_common(10))
        yr = collections.Counter(p["ts"][:4] for p in pages)
        print("    pages by year of the copy:", sorted(yr.items()))

    # third site against its own sitemap
    f = os.path.join(HERE, "samples", "sitemap_urls.txt")
    sm = [l.strip() for l in open(f) if l.strip()]

    def norm(u):
        sp = urlsplit(u)
        return sp.path.rstrip("/").lower() + ("?" + sp.query.lower() if sp.query else "")
    have = {}
    for p in main_p:
        n = norm(p["url"])
        if n not in have or p["ts"] > have[n]["ts"]:
            have[n] = p
    redir = {norm(u): ts for k, ts, u in redirect_only}
    groups = collections.defaultdict(list)
    import glob
    for fn in sorted(glob.glob(os.path.join(HERE, "samples", "sitemaps", "*.xml"))):
        t = open(fn, errors="replace").read()
        for u in re.findall(r"<url>\s*<loc>([^<]+)</loc>", t):
            groups[os.path.basename(fn).replace("-sitemap.xml", "")].append(u)
    print("\nthe third site's own sitemap (captured 2024-11-07):")
    missing = []
    for g, urls in groups.items():
        ok = [u for u in urls if norm(u) in have and have[norm(u)]["version"] == "3 third site"]
        old = [u for u in urls if norm(u) in have and have[norm(u)]["version"] != "3 third site"]
        rd = [u for u in urls if norm(u) not in have and norm(u) in redir]
        no = [u for u in urls if norm(u) not in have and norm(u) not in redir]
        fresh = collections.Counter(have[norm(u)]["ts"][:6] for u in ok)
        late = sum(n for m, n in fresh.items() if m >= "202411")
        print("  %-20s %4d listed: %4d good copy (%d from Nov 2024 to Jan 2025), %d only an older-site copy, %d only a redirect, %d nothing" % (g, len(urls), len(ok), late, len(old), len(rd), len(no)))
        missing += [(g, u, "redirect only" if norm(u) in redir else "nothing") for u in urls if norm(u) not in have] + [(g, u, "older copy only") for u in old]
    with open(os.path.join(HERE, "sitemap_gaps.tsv"), "w") as o:
        for row in missing:
            o.write("\t".join(row) + "\n")

    # addresses that only ever redirected, third-site years: the library's document addresses
    r3 = [(k, ts, u) for k, ts, u in redirect_only if ts >= V3 and not JUNK.search(u)]
    top = [x for x in r3 if len([s for s in urlsplit(x[2]).path.split("/") if s]) == 1 and "." not in urlsplit(x[2]).path and not urlsplit(x[2]).query]
    print("\naddresses that only ever answered with a redirect (before the notice):", len(redirect_only))
    print("  of these, dated in the third site's years and not junk:", len(r3), "; one-part addresses like /some-document-name/:", len(top))
    with open(os.path.join(HERE, "redirect_only_v3.tsv"), "w") as o:
        for k, ts, u in sorted(top):
            o.write("%s\t%s\n" % (ts, u))

    with open(os.path.join(HERE, "picks.tsv"), "w") as o:
        o.write("host\tversion\tkind\tjunk\tquery\ttimestamp\turl\tmime\tlength\tn_good\tfirst_good\n")
        for p in sorted(picks, key=lambda p: (p["host"], p["version"], p["kind"], p["url"])):
            o.write("\t".join(str(p[x]) for x in ("host", "version", "kind", "junk", "query", "ts", "url", "mime", "length", "n_good", "first")) + "\n")
    json.dump({" | ".join(k): v for k, v in counts.items()}, open(os.path.join(HERE, "counts.json"), "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
