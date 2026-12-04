"""Build the static pmi.gov rebuild from the files fetch.py holds.

    python -m pmi.build            # data/ -> public/ (PMI_PUBLIC), then the Pagefind search index

Every captured page keeps the site's own look. What changes: addresses point inside this copy (or to the Wayback Machine for
anything we do not hold), tracking scripts and live third-party scripts are dropped, forms that cannot work here are replaced by a
note, and each page gets the archive banner (which capture it is), the shared "USAID, Rebuilt" bar and our footer.
"""
import html, multiprocessing, os, re, shutil, subprocess, sys, time
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from . import pages as P
from . import template as T
from .common import (BASE, DATA, PUBLIC, WB, RAW, href, key, load_index, own)
from .fetch import LIBS, MF, MISS, load_jsonl

CSSURL = re.compile(r"""url\(\s*['"]?([^'")]+?)['"]?\s*\)""")
CSSIMPORT = re.compile(r"""(@import\s+)(['"])([^'"]+)\2""")
DROP = re.compile(r"googletagmanager|google-analytics|gtag\(|dap\.digitalgov|Universal-Federated-Analytics|siteimprove|go-mpulse|BOOMR|"
                  r"connect\.facebook|platform\.twitter|facebook\.net|doubleclick|hotjar|addthis|sharethis|clarity\.ms|googleadservices|"
                  r"google\.com/recaptcha|gstatic\.com/recaptcha|maps\.googleapis|cdn-cgi/", re.I)
ORIGIN = re.compile(r"https?:(\\?/){2}(www\.)?(pmi\.gov|d1u4sg1s9ptc4z\.cloudfront\.net)(\\?/)?", re.I)
LEFT = re.compile(r"(https?://web\.archive\.org/web/\d+[a-z_]*/)?(https?:(?:\\?/){2}(?:www\.)?(?:pmi\.gov|d1u4sg1s9ptc4z\.cloudfront\.net)[^\s\"'()<>]*)", re.I)
NAVTAGS = ("a", "area")
SRCATTRS = ("src", "data-src", "poster", "data-orig-src", "data-large_image", "data-full_image", "data-bg")
G = {}                       # shared with the worker processes (set before they start)


# ------------------------------------------------------------------ addresses
def rewrite(u, base_url, ts, nav=False):
    """the address to use inside this copy for a link or file reference found in a captured page"""
    u = (u or "").strip()
    if not u or u.startswith(("#", "mailto:", "tel:", "javascript:", "data:", "blob:", "about:")):
        return u
    if u.startswith(BASE):                  # already an address inside this copy (rewritten once)
        return u
    full = urljoin(base_url, u)
    frag = ("#" + full.split("#", 1)[1]) if "#" in full else ""
    full = full.split("#")[0]
    sp = urlsplit(full)
    if sp.scheme not in ("http", "https"):
        return u
    if own(full):
        if sp.query.startswith("s=") or "&s=" in sp.query:
            return BASE + "search/" + frag
        held, libmap, newest = G["held"], G["libmap"], G["newest"]
        k = key(full)
        r = held.get(k)
        if r is None and sp.query:
            r = held.get(key(full.split("?")[0]))
        if r is not None:
            return href(r["path"]) + frag
        lib = libmap.get(k)
        if lib:
            tr = held.get(key(lib["target"]))
            if tr is not None:
                return href(tr["path"]) + frag
            return WB.format(ts=lib["target_ts"] or ts, url=lib["target"]) + frag
        return WB.format(ts=newest.get(k, "20250131000000"), url=full) + frag
    return (WB if nav else RAW).format(ts=ts, url=full) + frag


def rewrite_css(text, base_url, ts):
    text = CSSURL.sub(lambda m: m.group(0) if m.group(1).startswith("data:") else "url(%s)" % rewrite(html.unescape(m.group(1)), base_url, ts), text)
    return CSSIMPORT.sub(lambda m: "%s%s%s%s" % (m.group(1), m.group(2), rewrite(m.group(3), base_url, ts), m.group(2)), text)


# ------------------------------------------------------------------ a captured page
def scan(rec):
    """read one captured page for the build's first pass: title, canonical address, the library lists it holds, its country"""
    data = open(os.path.join(DATA, "raw", rec["path"]), "rb").read().decode("utf-8", "replace")
    t = re.search(r"<title[^>]*>(.*?)</title>", data, re.S | re.I)
    c = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]*>', data, re.I)
    canon = None
    if c:
        h = re.search(r'href=["\']([^"\']+)', c.group(0))
        canon = h.group(1) if h else None
    entries = []
    for m in re.finditer(r'<h2><a href="([^"]+)">([^<]*)</a></h2>(.*?)</div>', data, re.S):
        d = re.search(r"<small>([^<]*)</small>", m.group(3))
        entries.append((html.unescape(m.group(1)), html.unescape(m.group(2)).strip(), d.group(1).strip() if d else ""))
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", data[data.find("<main"):] if "<main" in data else data, re.S)
    return dict(key=rec["key"], title=html.unescape(t.group(1)).strip() if t else "", canon=canon, entries=entries,
                h1=re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h1.group(1)))).strip() if h1 else "")


def transform(rec):
    """one captured page -> public/. Returns the page's key."""
    src = os.path.join(DATA, "raw", rec["path"])
    dst = os.path.join(G["out"], rec["path"])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    url, ts = rec["url"], rec["ts"]
    data = open(src, "rb").read().decode("utf-8", "replace")
    soup = BeautifulSoup(data, "html.parser")
    for s in soup.find_all("script"):
        sr = s.get("src")
        if sr:
            if DROP.search(sr) or not own(urljoin(url, sr)):
                s.decompose()
            else:
                s["src"] = rewrite(sr, url, ts)
        else:
            txt = s.get_text()
            if DROP.search(txt):
                s.decompose()
            elif ORIGIN.search(txt):
                s.string = ORIGIN.sub(lambda m: BASE.replace("/", "\\/") if "\\" in m.group(0) else BASE, txt)
    for ns in soup.find_all("noscript"):
        if DROP.search(str(ns)):
            ns.decompose()
    for l in soup.find_all("link"):
        rel = " ".join(l.get("rel") or []).lower()
        hr = l.get("href", "")
        if DROP.search(hr) or rel in ("canonical", "shortlink", "pingback", "edituri", "wlwmanifest", "https://api.w.org/") \
                or "alternate" in rel and ("rss" in (l.get("type") or "") or "json" in (l.get("type") or "") or "xml" in (l.get("type") or "")) \
                or rel in ("dns-prefetch", "preconnect"):
            l.decompose()
    for m in soup.find_all("meta"):
        if (m.get("property") or "") == "og:url":
            m.decompose()
    for form in soup.find_all("form"):
        cls = " ".join(form.get("class") or [])
        if form.get("data-sf-form-id") is not None or "searchandfilter" in cls:
            note = soup.new_tag("p", attrs={"class": "ia-note"})
            note.string = "The filter that was here does not work in this copy. "
            a = soup.new_tag("a", href=BASE + "documents/")
            a.string = "Browse the documents list instead."
            note.append(a)
            form.replace_with(note)
        elif form.find("input", attrs={"name": "s"}):
            form["action"] = BASE + "search/"
            form["method"] = "get"
            for i in form.find_all("input", attrs={"name": "s"}):
                i["name"] = "q"
        else:
            form["action"] = BASE + "about/#forms"
            form["method"] = "get"
    for f in soup.find_all("iframe"):
        sr = f.get("src") or f.get("data-src") or ""
        if sr and not own(urljoin(url, sr)):
            note = soup.new_tag("p", attrs={"class": "ia-note"})
            note.string = "Embedded content from another website is not shown in this copy. "
            a = soup.new_tag("a", href=WB.format(ts=ts, url=urljoin(url, sr)))
            a.string = "Look for it in the Wayback Machine."
            note.append(a)
            f.replace_with(note)
    for tag in soup.find_all(True):
        for a in ("href",):
            v = tag.get(a)
            if v:
                tag[a] = rewrite(v, url, ts, nav=tag.name in NAVTAGS)
        for a in SRCATTRS:
            v = tag.get(a)
            if v and isinstance(v, str):
                tag[a] = rewrite(v, url, ts)
        for a in ("srcset", "data-srcset"):
            v = tag.get(a)
            if v and isinstance(v, str):
                parts = []
                for part in v.split(","):
                    bits = part.strip().split()
                    if bits:
                        parts.append(" ".join([rewrite(bits[0], url, ts)] + bits[1:]))
                tag[a] = ", ".join(parts)
        if tag.name == "meta" and (tag.get("property") in ("og:image", "twitter:image") or tag.get("name") == "twitter:image") and tag.get("content"):
            tag["content"] = rewrite(tag["content"], url, ts)
        v = tag.get("style")
        if v and isinstance(v, str):
            tag["style"] = rewrite_css(v, url, ts)
    for st in soup.find_all("style"):
        if st.string:
            st.string = rewrite_css(st.string, url, ts)
    main = soup.find("main") or soup.find(id="content")
    if main is not None and rec["key"] in G["indexable"]:
        main["data-pagefind-body"] = ""
        main["data-pagefind-filter"] = "type:Page"
    if soup.head is None:
        soup.insert(0, soup.new_tag("head"))
    soup.head.append(BeautifulSoup(T.head_extra(), "html.parser"))
    if soup.body is not None:
        soup.body.insert(0, BeautifulSoup(T.banner(ts, url), "html.parser"))
        soup.body.insert(0, BeautifulSoup(T.bar(), "html.parser"))
        soup.body.append(BeautifulSoup(T.footer(), "html.parser"))
    out = str(soup)

    def fix(m):
        if m.group(1):
            return m.group(0)                       # already a Wayback Machine address
        u = m.group(2)
        esc = "\\/" in u
        r = rewrite(html.unescape(u.replace("\\/", "/")), url, ts)
        return r.replace("/", "\\/") if esc else r
    out = LEFT.sub(fix, out)
    open(dst, "w", encoding="utf-8").write(out)
    return rec["key"]


def link_or_copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst):
        return
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


def other(rec):
    src = os.path.join(DATA, "raw", rec["path"])
    dst = os.path.join(G["out"], rec["path"])
    if rec["kind"] == "css":
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        css = open(src, encoding="utf-8", errors="replace").read()
        open(dst, "w", encoding="utf-8").write(rewrite_css(css, rec["url"], rec["ts"]))
    else:
        link_or_copy(src, dst)
    return rec["key"]


def run_pool(fn, items, label):
    t0 = time.time()
    n = 0
    with multiprocessing.get_context("fork").Pool(max(2, (os.cpu_count() or 4) - 3)) as pool:
        for _ in pool.imap_unordered(fn, items, chunksize=8):
            n += 1
            if n % 500 == 0:
                print("  %s %d/%d  %.0f s" % (label, n, len(items), time.time() - t0), flush=True)
    print("%s: %d done in %.0f s" % (label, n, time.time() - t0), flush=True)


def scan_results(items):
    out = []
    with multiprocessing.get_context("fork").Pool(max(2, (os.cpu_count() or 4) - 3)) as pool:
        for r in pool.imap_unordered(scan, items, chunksize=8):
            out.append(r)
    return out


# ------------------------------------------------------------------ main
def main():
    t0 = time.time()
    caps, good, stubs = load_index()
    newest = {k: g[-1][0] for k, g in good.items()}
    held = load_jsonl(MF, lambda d: d["key"])
    libs = load_jsonl(LIBS, lambda d: d["key"])
    missing = load_jsonl(MISS, lambda d: d["key"])
    libmap = {k: l for k, l in libs.items() if l.get("target")}
    real = list({r["path"]: r for r in held.values() if not r.get("alias")}.values())      # one record per file
    out = PUBLIC + ".next"
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    G.update(held=held, libmap=libmap, newest=newest, out=out, indexable=set())
    print("held: %d files, %d pages; library addresses: %d (%d with a target); missing: %d" %
          (len(real), sum(r["kind"] == "page" for r in real), len(libs), len(libmap), len(missing)), flush=True)

    # first pass over the pages: what is searchable, and what the site's own lists say about each document
    pages = [r for r in real if r["kind"] == "page"]
    scans = {s["key"]: s for s in scan_results(pages)}
    G["indexable"] = P.INDEXED = P.indexable(pages, scans)
    print("pages to index: %d of %d" % (len(G["indexable"]), len(pages)), flush=True)
    docinfo = P.document_info(pages, scans, held, libmap)

    run_pool(transform, pages, "pages")
    run_pool(other, [r for r in real if r["kind"] != "page"], "files")
    for name in os.listdir("static"):
        src = os.path.join("static", name)
        if os.path.isdir(src):
            for f in os.listdir(src):
                link_or_copy(os.path.join(src, f), os.path.join(out, name, f))
        else:
            link_or_copy(src, os.path.join(out, name))

    info = P.write_pages(out, real, held, libs, libmap, missing, docinfo, scans)
    print("generated pages:", info, flush=True)

    subprocess.run([sys.executable, "-m", "pagefind", "--site", out, "--force-language", "en"], check=True)
    if os.path.exists(PUBLIC):
        shutil.rmtree(PUBLIC + ".old", ignore_errors=True)
        os.rename(PUBLIC, PUBLIC + ".old")
    os.rename(out, PUBLIC)
    shutil.rmtree(PUBLIC + ".old", ignore_errors=True)
    print("built in %.0f min -> %s" % ((time.time() - t0) / 60, PUBLIC), flush=True)


if __name__ == "__main__":
    main()
