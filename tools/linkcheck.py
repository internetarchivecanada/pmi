"""Check the built site's own links: every href/src/srcset address that starts with /pmi/ must name a file in public/.

    python3 tools/linkcheck.py            # prints the counts and the most common missing targets; writes data/linkcheck.tsv
"""
import collections, multiprocessing, os, re
from urllib.parse import unquote

PUBLIC = os.environ.get("PMI_PUBLIC", "public")
BASE = os.environ.get("PMI_BASE", "/pmi/")
ATTR = re.compile(r"""\b(?:href|src|data-src|poster)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)


def exists(path):
    p = os.path.join(PUBLIC, path)
    if os.path.isdir(p):
        return os.path.exists(os.path.join(p, "index.html"))
    return os.path.exists(p)


def check(f):
    data = open(f, "rb").read().decode("utf-8", "replace")
    bad, n = [], 0
    for m in ATTR.finditer(data):
        v = m.group(1) if m.group(1) is not None else m.group(2)
        if not v.startswith(BASE):
            continue
        n += 1
        target = unquote(v[len(BASE):].split("#")[0].split("?")[0])
        if not exists(target):
            bad.append(target)
    return os.path.relpath(f, PUBLIC), n, bad


def main():
    files = []
    for root, dirs, names in os.walk(PUBLIC):
        if "pagefind" in dirs and root == PUBLIC:
            dirs.remove("pagefind")
        files += [os.path.join(root, n) for n in names if n.endswith(".html")]
    tot = 0
    miss = collections.Counter()
    pages_with = 0
    with multiprocessing.Pool(max(2, (os.cpu_count() or 4) - 3)) as pool:
        for rel, n, bad in pool.imap_unordered(check, files, chunksize=16):
            tot += n
            if bad:
                pages_with += 1
                for b in bad:
                    miss[b] += 1
    print("pages checked: %d; links to this copy: %d; broken: %d (%d distinct targets) on %d pages" % (len(files), tot, sum(miss.values()), len(miss), pages_with))
    for t, c in miss.most_common(15):
        print("  %5d  %s" % (c, t[:140]))
    os.makedirs("data", exist_ok=True)
    with open("data/linkcheck.tsv", "w") as o:
        for t, c in miss.most_common():
            o.write("%d\t%s\n" % (c, t))


if __name__ == "__main__":
    main()
