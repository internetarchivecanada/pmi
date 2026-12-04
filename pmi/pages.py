"""The pages this rebuild adds to the captured ones: document pages and lists, About, search, "Not in this copy", sitemap, 404."""
import collections, html, os, re, time
from urllib.parse import unquote, urljoin, urlsplit

from . import template as T
from .common import BASE, INV, WB, href, key, version

e = html.escape
SKIP_FIRST = {"tag", "category", "author", "news-events-old-page", "news-events", "element_category", "fusion_tb_category", "slide-page", "date",
              "sample-page", "test-template", "wp-content", "app"}
DOCKINDS = ("pdf", "office")
TYPE_NAMES = {".pdf": "PDF document", ".doc": "Word document", ".docx": "Word document", ".xls": "Excel spreadsheet", ".xlsx": "Excel spreadsheet",
              ".ppt": "PowerPoint presentation", ".pptx": "PowerPoint presentation", ".zip": "ZIP archive", ".csv": "CSV file"}


def size_text(n):
    return "%.1f MB" % (n / 1e6) if n >= 1e6 else "%d KB" % max(1, round(n / 1e3))


def ext_of(path):
    return os.path.splitext(path.lower())[1]


def type_name(rec):
    return TYPE_NAMES.get(ext_of(urlsplit(rec["url"]).path) or ext_of(rec["path"]), "Document")


def humanize(path):
    name = unquote(os.path.basename(urlsplit(path).path))
    root = os.path.splitext(name)[0]
    root = re.sub(r"[_\-]+", " ", root)
    root = re.sub(r"\s+", " ", root).strip()
    return root[:1].upper() + root[1:] if root else name


# ------------------------------------------------------------------ first pass
def indexable(pages, scans):
    """the pages worth finding by search: the site's own pages and stories, not lists, tags, authors or copies of one another"""
    cands, titles = {}, {}
    for r in pages:
        sp = urlsplit(r["url"])
        parts = [x for x in sp.path.split("/") if x]
        if sp.query or (parts and parts[0].lower() in SKIP_FIRST):
            continue
        s = scans.get(r["key"])
        if not s:
            continue
        if s["canon"] and key(urljoin(r["url"], s["canon"])) != r["key"]:
            continue
        cands[r["key"]] = r
    keep = {}
    for k, r in cands.items():
        t = (scans[k]["title"] or "").lower()
        o = keep.get(t)
        if o is None or cands[o]["ts"] < r["ts"]:
            keep[t] = k
    return set(keep.values())


def document_info(pages, scans, held, libmap):
    """title, listing date and country for each document, from the lists the site's own pages held"""
    byk = {r["key"]: r for r in pages}
    info = {}
    for k, s in scans.items():
        r = byk[k]
        sp = urlsplit(r["url"])
        m = re.match(r"^/where-we-work/([^/]+)/?$", sp.path)
        country = None
        if m and (not sp.query or sp.query.startswith("sf_paged=")):
            country = re.sub(r"\s*[-|]\s*PMI.*$", "", s["title"]).strip() or s["h1"].title()
        for hr, title, date in s["entries"]:
            full = urljoin(r["url"], hr)
            kk = key(full)
            dk = key(libmap[kk]["target"]) if kk in libmap else kk
            d = held.get(dk)
            if not d or d["kind"] not in DOCKINDS:
                continue
            i = info.setdefault(dk, dict(titles=collections.Counter(), dates=collections.Counter(), countries=set(), addrs=set()))
            i["titles"][title] += 1
            if date:
                i["dates"][date] += 1
            if country:
                i["countries"].add(country)
            if kk in libmap:
                i["addrs"].add(full)
    for dk, i in info.items():
        i["title"] = i["titles"].most_common(1)[0][0] if i["titles"] else ""
        i["date"] = i["dates"].most_common(1)[0][0] if i["dates"] else ""
        try:
            i["iso"] = time.strftime("%Y-%m-%d", time.strptime(i["date"], "%B %d, %Y")) if i["date"] else ""
        except ValueError:
            i["iso"] = ""
    return info


# ------------------------------------------------------------------ the pages
def write(out, path, text):
    f = os.path.join(out, path)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, "w", encoding="utf-8").write(text)


FILTER_JS = ('<script>(function(){var q=document.getElementById("f-q"),c=document.getElementById("f-c"),'
             'rows=[].slice.call(document.querySelectorAll("#docs tbody tr")),n=document.getElementById("f-n");'
             'function go(){var t=q.value.toLowerCase().trim(),cc=c?c.value:"",k=0;rows.forEach(function(r){var ok=(!t||r.getAttribute("data-t").indexOf(t)>-1)'
             '&&(!cc||r.getAttribute("data-c").split("|").indexOf(cc)>-1);r.hidden=!ok;if(ok)k++});'
             'n.textContent=k+" of "+rows.length+" documents shown"}q.addEventListener("input",go);if(c)c.addEventListener("change",go);go()})()</script>')


def unique_slug(base, used):
    s = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")[:90] or "document"
    t, n = s, 2
    while t in used:
        t = "%s-%d" % (s, n)
        n += 1
    used.add(t)
    return t


def date_text(ts):
    d, t = T.fmt_ts(ts)
    return "%s, %s" % (d, t)


def landing(rec, title, meta, folder, kind_label, note):
    """the page for one document: what it is, where it came from, the file, and the Wayback Machine's copy"""
    facts = []
    for k, v in meta:
        if v:
            facts.append("<dt>%s</dt><dd>%s</dd>" % (e(k), v))
    body = ("<h1>%s</h1><p class=\"lead\">%s</p><p><a class=\"open\" href=\"%s\">Open the document (%s, %s)</a></p><dl class=\"facts\">%s</dl>"
            '<p class="note">%s</p>' % (e(title), e(kind_label), href(rec["path"]), type_name(rec), size_text(rec["size"]), "".join(facts), note))
    return T.page("%s | %s" % (title, T.TITLE), body, desc="%s. %s" % (title, kind_label), pagefind=folder)


def write_pages(out, real, held, libs, libmap, missing, docinfo, scans):
    used = set()
    third = sorted([r for r in real if r["kind"] in DOCKINDS and not r["path"].startswith("earlier/")], key=lambda r: r["path"])
    earlier = sorted([r for r in real if r["kind"] in DOCKINDS and r["path"].startswith("earlier/")], key=lambda r: r["path"])
    rows = []
    for r in third:
        k = key(r["url"])
        i = docinfo.get(r["key"]) or docinfo.get(k) or {}
        title = i.get("title") or humanize(r["url"])
        slug = unique_slug(i["title"] if i.get("title") else os.path.splitext(os.path.basename(r["path"]))[0], used)
        countries = sorted(i.get("countries", ()))
        meta = [("Listed on the site", e(i["date"]) + " (the date its library list showed)" if i.get("date") else ""),
                ("Country", e(", ".join(countries)) if countries else ""),
                ("File", "%s, %s, file name %s" % (type_name(r), size_text(r["size"]), e(unquote(os.path.basename(urlsplit(r["url"]).path))))),
                ("Address on the site", e(unquote(r["url"]))),
                ("Saved by the Wayback Machine", '%s &middot; <a href="%s">view this capture</a>' % (e(date_text(r["ts"])), e(WB.format(ts=r["ts"], url=r["url"]), True))),
                ("Address its library entry used", "<br>".join(e(a) for a in sorted(i.get("addrs", ()))[:3]))]
        note = ("This page was added by the rebuild so the document can be found by search. The original site linked straight to the file. "
                + ("Title, date and country come from the lists in the captured pages of the site." if i.get("title") else
                   "The site's captured lists did not show a title for this file, so the title here is made from its file name."))
        write(out, "documents/%s/index.html" % slug, landing(r, title, meta, "Document", "A document on the President’s Malaria Initiative website", note))
        rows.append(dict(slug=slug, title=title, countries=countries, date=i.get("date", ""), iso=i.get("iso", ""), rec=r))
    rows.sort(key=lambda x: (x["iso"] == "", "".join(chr(255 - ord(c)) for c in x["iso"]), x["title"].lower()))
    allc = sorted(set(c for x in rows for c in x["countries"]))
    trs = []
    for x in rows:
        r = x["rec"]
        trs.append('<tr data-t="%s" data-c="%s"><td><a href="%sdocuments/%s/">%s</a></td><td>%s</td><td>%s</td><td>%s, %s</td></tr>' % (
            e((x["title"] + " " + " ".join(x["countries"])).lower(), True), e("|".join(x["countries"]), True), BASE, x["slug"], e(x["title"]),
            e(", ".join(x["countries"])), e(x["date"]), type_name(r), size_text(r["size"])))
    listed = sum(1 for x in rows if x["date"])
    body = ("<h1>Documents on the President’s Malaria Initiative website</h1>"
            "<p class=\"lead\">%s documents the site’s pages linked to, saved by the Wayback Machine: Malaria Operational Plans, reports, fact sheets and more. "
            "Each has a page here with the file and a link to its Wayback Machine capture.</p>"
            '<p class="note">The site’s own library filters (by country, technical area and date) were not saved. This list is made by the rebuild from the lists '
            "in the captured pages: %s of the %s documents show the title and date a list gave them; the others are named from their file names. "
            "Countries are the ones whose country page listed the document. See <a href=\"%sabout/\">About this archive</a>.</p>"
            '<div class="filters"><div><label for="f-q">Search these titles</label><input id="f-q" type="search"></div>'
            '<div><label for="f-c">Country</label><select id="f-c"><option value="">All countries</option>%s</select></div></div>'
            '<p id="f-n" role="status" class="meta"></p>'
            '<div class="tablewrap" role="region" aria-label="Documents, newest listed first" tabindex="0">'
            '<table id="docs"><caption class="small">Documents, newest listed first</caption><thead><tr><th scope="col">Document</th><th scope="col">Country</th>'
            '<th scope="col">Listed</th><th scope="col">File</th></tr></thead><tbody>%s</tbody></table></div>%s' %
            (format(len(rows), ","), format(listed, ","), format(len(rows), ","), BASE, "".join('<option>%s</option>' % e(c) for c in allc), "".join(trs), FILTER_JS))
    write(out, "documents/index.html", T.page("Documents | " + T.TITLE, body, desc="Every document the President’s Malaria Initiative website linked to that the Wayback Machine saved.", here="documents/"))

    # earlier documents: found only on the first two versions of the site
    erows = []
    for r in earlier:
        title = humanize(r["url"])
        slug = unique_slug(os.path.splitext(os.path.basename(r["path"]))[0], used)
        ver = "first version of the site (to March 2014)" if version(r["ts"]) == 1 else "second version of the site (July 2014 to April 2021)"
        folder = "/".join(unquote(urlsplit(r["url"]).path).strip("/").split("/")[:-1])
        meta = [("Found on", ver), ("Folder on the site", e(folder)),
                ("File", "%s, %s, file name %s" % (type_name(r), size_text(r["size"]), e(unquote(os.path.basename(urlsplit(r["url"]).path))))),
                ("Address on the site", e(unquote(r["url"]))),
                ("Saved by the Wayback Machine", '%s &middot; <a href="%s">view this capture</a>' % (e(date_text(r["ts"])), e(WB.format(ts=r["ts"], url=r["url"]), True)))]
        note = ("This file was on an earlier version of the site and does not appear among the final site’s files. This page was added by the rebuild; "
                "the title is made from the file name.")
        write(out, "earlier-documents/%s/index.html" % slug, landing(r, title, meta, "Earlier document", "A document from an earlier version of the President’s Malaria Initiative website", note))
        erows.append(dict(slug=slug, title=title, folder=folder, ver=1 if version(r["ts"]) == 1 else 2, rec=r))
    etr = "".join('<tr data-t="%s" data-c=""><td><a href="%searlier-documents/%s/">%s</a></td><td>%s</td><td>%s</td><td>%s, %s</td></tr>' % (
        e((x["title"] + " " + x["folder"]).lower(), True), BASE, x["slug"], e(x["title"]), e(x["folder"]), "first" if x["ver"] == 1 else "second",
        type_name(x["rec"]), size_text(x["rec"]["size"])) for x in sorted(erows, key=lambda x: (x["folder"], x["title"].lower())))
    body = ("<h1>Earlier documents</h1><p class=\"lead\">%s documents that were on the first or second version of the President’s Malaria Initiative website "
            "and are not among the final site’s files, saved by the Wayback Machine.</p>"
            "<p>The first version (plain web pages) had its home page captured from April 29, 2007 to March 30, 2014; the second (Sitefinity) from July 9, 2014 to April 25, 2021; "
            "the final one (WordPress) from August 11, 2021 to January 31, 2025. The pages of the two earlier versions are not copied here, only these files. Two addresses that held the same file "
            "are listed once.</p>"
            '<div class="filters"><div><label for="f-q">Search these titles and folders</label><input id="f-q" type="search"></div></div>'
            '<p id="f-n" role="status" class="meta"></p>'
            '<div class="tablewrap" role="region" aria-label="Earlier documents by folder" tabindex="0">'
            '<table id="docs"><caption class="small">Earlier documents by folder</caption><thead><tr><th scope="col">Document</th><th scope="col">Folder on the site</th>'
            '<th scope="col">Version</th><th scope="col">File</th></tr></thead><tbody>%s</tbody></table></div>%s' % (format(len(erows), ","), etr, FILTER_JS))
    write(out, "earlier-documents/index.html", T.page("Earlier documents | " + T.TITLE, body, desc="Documents from the first two versions of the President’s Malaria Initiative website.", here="earlier-documents/"))

    # the addresses the site used for library documents: each forwarded to the file
    stubs = 0
    for k, l in libs.items():
        if not l.get("target"):
            continue
        sp = urlsplit(l["url"])
        p = sp.path.strip("/")
        if not p or os.path.exists(os.path.join(out, p, "index.html")):
            continue
        tr = held.get(key(l["target"]))
        d, t = T.fmt_ts(l["ts"])
        if tr:
            go = href(tr["path"])
            msg = ('This address on the site forwarded to a document when the Wayback Machine saved it on %s. <a href="%s">Open the document</a>.' % (d, go))
            refresh = ""
        else:
            go = WB.format(ts=l["target_ts"], url=l["target"])
            msg = ('This address on the site forwarded to a document when the Wayback Machine saved it on %s. This copy does not hold a whole file for it: '
                   '<a href="%s">look for it in the Wayback Machine</a>.' % (d, e(go, True)))
            refresh = ""
        write(out, p + "/index.html", T.page("Document address | " + T.TITLE, "<h1>Document address</h1><p>%s</p>" % msg, extra_head=refresh))
        stubs += 1

    # About
    pages = [r for r in real if r["kind"] == "page"]
    ts = sorted(r["ts"] for r in pages)
    recent = sum(1 for t in ts if t >= "20241101")
    mdate = lambda t: T.fmt_ts(t)[0]
    c = collections.Counter(m["kind"] for m in missing.values())
    nolib = [l for l in libs.values() if l.get("target") and not held.get(key(l["target"]))]
    gaps = []
    gp = os.path.join(INV, "sitemap_gaps.tsv")
    if os.path.exists(gp):
        gaps = [x.rstrip("\n").split("\t") for x in open(gp) if x.strip()]
    res1 = [r for r in pages if urlsplit(r["url"]).path.rstrip("/") == "/resources" and not urlsplit(r["url"]).query]
    resn = sorted(r["ts"] for r in pages if urlsplit(r["url"]).path.rstrip("/") == "/resources" and urlsplit(r["url"]).query.startswith("sf_paged="))
    reslists = ("the Resources list\u2019s first page, saved %s, and %d of its numbered pages, saved between %s and %s." % (
        mdate(res1[0]["ts"]), len(resn), mdate(resn[0]), mdate(resn[-1]))) if res1 and resn else ""
    write(out, "about/index.html", T.page("About this archive | " + T.TITLE, about_body(len(pages), len(rows), len(erows), ts, recent, c, nolib, gaps, sum(1 for l in libs.values() if l.get("target")), mdate, reslists),
                                          desc="What this rebuild of the President’s Malaria Initiative website is, where it comes from and what is missing.", here="about/"))
    write(out, "not-in-this-copy/index.html", T.page("Not in this copy | " + T.TITLE, missing_body(missing, nolib, gaps, libs), desc="Pages and files this rebuild wanted but could not include.", here="not-in-this-copy/"))
    write(out, "search/index.html", T.page("Search | " + T.TITLE, search_body(len(INDEXED), len(rows), len(erows)), desc="Search the pages and documents of this rebuild.", here="search/",
                                           extra_head='<link href="%spagefind/pagefind-ui.css" rel="stylesheet"><script src="%spagefind/pagefind-ui.js"></script>' % (BASE, BASE)))
    write(out, "404.html", T.page("Not in this copy | " + T.TITLE, (
        "<h1>This page is not in this copy</h1><p>The Wayback Machine may still have it: <a id=\"wb\" href=\"https://web.archive.org/web/2025/https://www.pmi.gov/\">look for it in the Wayback Machine</a>. "
        'Or <a href="%ssearch/">search this copy</a>, or see <a href="%snot-in-this-copy/">what is not in this copy</a>.</p>'
        "<script>var p=location.pathname.replace('%s','/');document.getElementById('wb').href='https://web.archive.org/web/2025/https://www.pmi.gov'+p;</script>" % (BASE, BASE, BASE))))
    sitemap(out, pages, rows, erows)
    return dict(documents=len(rows), earlier=len(erows), library_stubs=stubs, pages=len(pages), listed_with_title=sum(1 for x in rows if x["date"]))


def search_body(npages, ndocs, nearlier):
    return ('<h1>Search this copy</h1><p class="lead">Search the text of %s of the site\u2019s pages and stories and the titles of %s documents and %s earlier documents.</p><label class="sq" for="pf-q">Search words</label><div id="search"></div>'
            "<script>window.addEventListener('DOMContentLoaded',function(){var ui=new PagefindUI({element:'#search',showSubResults:true,showImages:false,"
            "translations:{placeholder:'Search this copy'}});var i=document.querySelector('#search input');if(i)i.id='pf-q';"
            "var q=new URLSearchParams(location.search).get('q');if(q)ui.triggerSearch(q);});</script>"
            % (format(npages, ","), format(ndocs, ","), format(nearlier, ",")))


def missing_body(missing, nolib, gaps, libs):
    parts = ["<h1>Not in this copy</h1><p class=\"lead\">Things this rebuild looked for in the Wayback Machine and could not include. Each was tested on the day of the build; "
             "a later capture or a later try may succeed.</p>"]
    groups = collections.defaultdict(list)
    for m in missing.values():
        groups[m["kind"]].append(m)
    labels = {"page": "Pages with no usable copy", "asset": "Style sheets, scripts, images and fonts with no usable copy", "media": "Video and audio with no usable copy",
              "pdf": "Documents with no whole copy", "office": "Word and other office files with no whole copy"}
    for kind in ("page", "pdf", "office", "asset", "media"):
        items = groups.get(kind)
        if not items:
            continue
        rows = "".join('<tr><td>%s</td><td>%s</td><td><a href="%s">Wayback Machine</a></td></tr>' % (e(unquote(m["url"])), e(m["why"]), e(WB.format(ts=m["ts"], url=m["url"]), True))
                       for m in sorted(items, key=lambda m: m["url"]))
        parts.append('<h2>%s <span class="meta">(%d)</span></h2><div class="tablewrap" role="region" aria-label="%s" tabindex="0"><table><thead><tr>'
                     '<th scope="col">Address on the site</th><th scope="col">What happened</th><th scope="col">Look</th></tr></thead><tbody>%s</tbody></table></div>'
                     % (labels[kind], len(items), labels[kind], rows))
    ea = [m for m in groups.get("earlier", [])]
    if ea:
        rows = "".join('<tr><td>%s</td><td>%s</td></tr>' % (e(unquote(m["url"])), e(m["why"])) for m in sorted(ea, key=lambda m: m["url"]))
        parts.append('<h2>Earlier documents with no whole copy <span class="meta">(%d)</span></h2><div class="tablewrap" role="region" '
                     'aria-label="Earlier documents with no whole copy" tabindex="0"><table><thead><tr><th scope="col">Address on the site</th>'
                     '<th scope="col">What happened</th></tr></thead><tbody>%s</tbody></table></div>' % (len(ea), rows))
    if nolib:
        rows = "".join('<tr><td>%s</td><td>%s</td></tr>' % (e(unquote(l["url"])), e(unquote(l["target"]))) for l in sorted(nolib, key=lambda l: l["url"]))
        parts.append('<h2>Library addresses whose document is not in this copy <span class="meta">(%d)</span></h2>'
                     "<p>On the site, each of these addresses forwarded to a document. The document has no whole copy here.</p>"
                     '<div class="tablewrap" role="region" aria-label="Library addresses whose document is not in this copy" tabindex="0"><table><thead><tr>'
                     '<th scope="col">Address on the site</th><th scope="col">Forwarded to</th></tr></thead><tbody>%s</tbody></table></div>' % (len(nolib), rows))
    noread = [l for l in libs.values() if not l.get("target")]
    if noread:
        parts.append("<h2>Library addresses whose target could not be read <span class=\"meta\">(%d)</span></h2><p>These addresses only ever answered with a redirect, "
                     "and the Wayback Machine did not give us where to.</p>" % len(noread))
    gg = collections.defaultdict(list)
    for g, u, why in gaps:
        gg[g].append((u, why))
    if gg:
        parts.append("<h2>Addresses the site’s own sitemap listed that have no good copy</h2><p>The site’s sitemap files were saved on November 7, 2024. "
                     "These are the addresses it listed for which the Wayback Machine holds no good copy from before the notice (most are filter results, which showed one "
                     "page whatever the filter).</p>")
        for g in sorted(gg):
            rows = "".join('<li>%s <span class="meta">(%s)</span></li>' % (e(u), e(why)) for u, why in sorted(gg[g]))
            parts.append("<details><summary>%s (%d)</summary><ul>%s</ul></details>" % (e(g.replace("_", " ")), len(gg[g]), rows))
    return "".join(parts)


def about_body(npages, ndocs, nearlier, ts, recent, c, nolib, gaps, nlibs, mdate, reslists=""):
    nmiss = sum(c.values())
    first, last = (mdate(ts[0]), mdate(ts[-1])) if ts else ("", "")
    return ("<h1>About this archive</h1>"
            '<p class="lead">%(title)s is a read-only copy of pmi.gov, the website of the President’s Malaria Initiative, rebuilt from copies the Wayback Machine saved. '
            "It holds %(pages)s pages, %(docs)s documents and %(earlier)s documents from earlier versions of the site.</p>"
            "<h2>The project</h2><p>The site’s address began answering with a page saying “This site is temporarily unavailable while updates are in progress” on January 31, 2025 "
            "(first captured 19:37 UTC), and from February 1, 2025 with a notice that the site was “undergoing maintenance”. On December 3, 2026 the name still resolved but connections timed out. "
            "This copy keeps the site’s pages and documents readable, with each page showing which Wayback Machine capture it came from. It is not an official site of the "
            "President’s Malaria Initiative, USAID or the U.S. government.</p>"
            "<p><b>This site was made by Claude, an AI model made by Anthropic, working in Claude Code at the direction of Mark Graham (Internet Archive).</b> "
            "Mark Graham decided what it should be and what it should cover; Claude did the research and wrote the code. It is a Wayback Machine Labs experiment.</p>"
            '<h2>Where the material comes from</h2><p>Everything here comes from the <a href="https://web.archive.org/">Wayback Machine</a>, at the <a href="https://archive.org/">Internet Archive</a>: '
            "its capture index for pmi.gov (366,066 captures of 39,905 addresses, copied on December 3, 2026) and the saved copies themselves. The final site loaded many of its uploads from a storage "
            "address, d1u4sg1s9ptc4z.cloudfront.net, which the Wayback Machine also saved; those files are included. Nothing comes from the live web or from any other archive.</p>"
            "<h2>Dates covered</h2><p>For each page, file and document this copy uses the newest good capture saved before the notice above (before 19:37:07 UTC on January 31, 2025). "
            "The pages are from the final version of the site, a WordPress site first captured on August 11, 2021: their copies were saved between %(first)s and %(last)s, and %(recent)s of the %(pages)s were saved between "
            "November 1, 2024 and January 31, 2025. The documents come from three versions of the site: a plain-pages site (home page captured from April 29, 2007 to March 30, 2014), "
            "a second site (Sitefinity; July 9, 2014 to April 25, 2021) and the final site.</p>"
            "<h2>Topics covered</h2><p>The site’s own menu read About Us, Where We Work, What We Do, Impact, Resources and News. Its pages describe the initiative’s work in partner countries and "
            'its stories and news. Its document library held annual reports, Malaria Operational Plans, technical documents, evaluations and more. See <a href="%(base)sdocuments/">the documents</a>.</p>'
            "<h2>When the numbers were taken</h2><p>Counts on this page are from the build of %(built)s.</p>"
            "<h2>What is left out</h2><ul>"
            "<li>The library’s filters (by country, technical area, date) were not saved by the Wayback Machine, so they do not work here, and its long lists were saved only in part: %(reslists)s The "
            '<a href="%(base)sdocuments/">documents list</a> is made by this rebuild from the lists in the captured pages, and says where a title or date is missing.</li>'
            "<li>The first two versions of the site: their pages are not copied. Only their documents that are not among the final site’s files are included, on "
            '<a href="%(base)searlier-documents/">Earlier documents</a>.</li>'
            "<li>The site’s test copy (uat.pmi.gov) is not used.</li>"
            '<li>%(nmiss)d files with no usable capture, %(nolib)d library addresses whose document is not in this copy, and %(ngaps)d addresses its sitemap listed with no good copy: see <a href="%(base)snot-in-this-copy/">Not in this copy</a>.</li>'
            "<li>The text inside the PDF files is not searched; search covers page text and document titles.</li>"
            '<li id="forms">Forms (the newsletter sign-up, comment boxes, the filters) cannot work in a static copy. Links to other websites, and embedded videos, are not followed live: '
            "they point to the Wayback Machine’s copy from the time of the page, or are replaced by a note.</li>"
            "<li>Tracking and advertising scripts the pages carried were removed.</li></ul>"
            "<h2>How it was built</h2><p>Python programs read the Wayback Machine’s capture index, chose the newest good copy of each address, checked each file against the digest the index lists "
            "for that capture, and rewrote the pages’ addresses to point inside this copy. The result is static HTML served as files, with a Pagefind search index.</p>"
            "<h2>Accessibility</h2>%(a11y)s"
            "<h2>Web archives</h2><p>Web archives are welcome to capture this site. If your crawler has trouble capturing it, contact info@archive.org.</p>"
            % dict(title=T.TITLE, pages=format(npages, ","), docs=format(ndocs, ","), earlier=format(nearlier, ","), first=first, last=last, recent=format(recent, ","),
                   base=BASE, built=T.BUILT_TEXT, reslists=reslists, nmiss=nmiss, nolib=len(nolib), ngaps=len(gaps),
                   a11y=(T.a11y_line() or "<p>The accessibility checks have not been run on this copy yet.</p>")))


def sitemap(out, pages, rows, erows):
    urls = [BASE, BASE + "about/", BASE + "documents/", BASE + "earlier-documents/", BASE + "not-in-this-copy/", BASE + "search/"]
    for r in pages:
        if r["key"] in INDEXED:
            urls.append(href(r["path"]))
    urls += ["%sdocuments/%s/" % (BASE, x["slug"]) for x in rows] + ["%searlier-documents/%s/" % (BASE, x["slug"]) for x in erows]
    seen, lines = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            lines.append("<url><loc>%s%s</loc></url>" % (T.ORIGIN, e(u)))
    write(out, "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>' % "".join(lines))


INDEXED = set()
