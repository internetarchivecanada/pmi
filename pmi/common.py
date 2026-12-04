"""Settings and the Wayback Machine capture index, shared by fetch.py and build.py.

Only Wayback Machine material is used. The capture index (CDX) lives in inventory/ (made by tools/cdx_index.py and
tools/cdx_host.py); nothing here asks the live web for anything.
"""
import base64, collections, functools, hashlib, os, re
from urllib.parse import quote, unquote, urlsplit

import surt

DATA = os.environ.get("PMI_DATA", "data")
INV = os.environ.get("PMI_INVENTORY", "inventory")
PUBLIC = os.environ.get("PMI_PUBLIC", "public")
BASE = os.environ.get("PMI_BASE", "/pmi/")

CUTOFF = "20250131193707"      # first capture of the "temporarily unavailable" page at www.pmi.gov (UTC)
V2 = "20140709154120"          # first homepage capture of the second site (Sitefinity)
V3 = "20210811192810"          # first homepage capture of the third site (WordPress, Avada theme)
STORE = "d1u4sg1s9ptc4z.cloudfront.net"   # the storage host the third site's pages loaded uploads from
HOSTS = {"www.pmi.gov", "pmi.gov", "www.pmi.gov.", STORE}
MIB = 1048576
EMPTY = "3I42H3S6NNFQ2MSVX7XZKYAYSCX5QBYJ"
UA = "WaybackMachineLabs-PMIRebuild/1.0 (Internet Archive; +https://wayback-labs.sf.archive.org/pmi/)"
RAW = "https://web.archive.org/web/{ts}id_/{url}"
WB = "https://web.archive.org/web/{ts}/{url}"

JUNK = re.compile(r"(%22|%27|%3c|%3e|&quot;|&amp;|&rsquo|['\"<>{}\\]|%20%20|%c2%a0|%e2%80|/\.well-known/|/embed/?$|/feed/?$|/wp-json/|/xmlrpc|"
                  r"aspxerrorpath|returnurl|/trackback/?$|\.\.\.|/\*|\s)", re.I)
STUB_MARKS = (b"temporarily unavailable while updates", b"currently undergoing maintenance", b"window.location.href = 'https://www.pmi.gov'",
              b"Internet Archive: Temporarily Offline")


def version(ts):
    return 1 if ts < V2 else 2 if ts < V3 else 3


def b32(body):
    """the digest the capture index lists for a capture: SHA-1 of the file as archived, in base 32"""
    return base64.b32encode(hashlib.sha1(body, usedforsecurity=False).digest()).decode()


def host_of(u):
    return (urlsplit(u).hostname or "").lower()


def own(u):
    return host_of(u) in HOSTS


def kind_of(mime, url):
    m = (mime or "").lower()
    ext = os.path.splitext(urlsplit(url).path.lower())[1]
    if "pdf" in m or ext == ".pdf":
        return "pdf"
    if ext in (".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".zip", ".csv") or "officedocument" in m or "msword" in m \
            or "ms-excel" in m or "ms-powerpoint" in m or m.endswith("/zip"):
        return "office"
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
    if m.startswith("video/") or m.startswith("audio/") or ext in (".mp4", ".mp3", ".mov", ".webm", ".wmv"):
        return "media"
    if "json" in m:
        return "json"
    if "xml" in m:
        return "xml"
    return "other"


def load_index():
    """-> (caps, good, stubs)
    caps[urlkey]  every capture: (timestamp, original, status, mime, digest, length)
    good[urlkey]  the good copies: answered 200 before the notice, not a stub answer, oldest first
    stubs         digests of bodies the site served for many different addresses (not copies of anything)
    """
    caps = collections.defaultdict(list)
    for fn in ("index.tsv", "cloudfront.tsv"):
        for line in open(os.path.join(INV, fn), errors="replace"):
            p = line.rstrip("\n").split("\t")
            if len(p) != 7 or p[0].startswith("gov,pmi,uat)"):
                continue
            caps[p[0]].append((p[1], p[2], p[3], p[4].lower(), p[5], int(p[6]) if p[6].isdigit() else 0))
    seen = collections.defaultdict(set)
    for k, v in caps.items():
        v.sort()
        for ts, o, st, m, d, l in v:
            if st == "200" and "html" in m:
                seen[d].add(k)
    stubs = set(d for d, ks in seen.items() if len(ks) >= 5) | {EMPTY}
    good = {}
    for k, v in caps.items():
        g = [c for c in v if c[2] == "200" and c[0] < CUTOFF and c[4] not in stubs and not ("html" in c[3] and c[5] < 600)]
        if g:
            good[k] = g
    return caps, good, stubs


def safe_name(s):
    s = re.sub(r"[#?\x00-\x1f]", "_", s)
    parts = []
    for part in s.split("/"):
        if len(part) > 150:
            root, ext = os.path.splitext(part)
            part = root[:100] + "-" + hashlib.sha1(part.encode(), usedforsecurity=False).hexdigest()[:8] + ext[:12]
        parts.append(part)
    return "/".join(parts)


def local_path(url, mime=""):
    """the file name a copy gets in the static site (without BASE)"""
    sp = urlsplit(url)
    host = (sp.hostname or "").lower()
    path = re.sub(r"/{2,}", "/", unquote(sp.path)) or "/"
    if host == STORE:                                   # uploads kept on the storage host land where the same upload sits on www
        path = "/wp-content" + path if path.startswith("/uploads/") else "/storage-host" + path
    q = sp.query
    kd = kind_of(mime, url)
    if q:
        slug = re.sub(r"[^A-Za-z0-9._-]+", "-", q)[:48].strip("-")
        h = hashlib.sha1(q.encode(), usedforsecurity=False).hexdigest()[:6]
        if kd == "page":
            return safe_name((path.rstrip("/") + "/q-" + slug + "-" + h + "/index.html").lstrip("/"))
        root, ext = os.path.splitext(path)
        return safe_name((root + "-q" + h + ext).lstrip("/"))
    if path.endswith("/"):
        return safe_name((path + "index.html").lstrip("/"))
    root, ext = os.path.splitext(path)
    if kd == "page" and ext.lower() not in (".html", ".htm"):
        return safe_name((path + "/index.html").lstrip("/"))
    return safe_name(path.lstrip("/"))


def href(path):
    """the address (under BASE) of a local file, as a link"""
    if path.endswith("index.html"):
        path = path[: -len("index.html")]
    return BASE + quote(path, safe="/")


@functools.lru_cache(maxsize=300000)
def key(u):
    """the capture index's address key for a URL (host reversed, no www, no trailing slash, query kept)"""
    try:
        return surt.surt(u)
    except Exception:
        return u
