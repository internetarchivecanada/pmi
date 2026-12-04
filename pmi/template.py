"""The parts every page of the rebuild carries: the archive banner, the page header of the pages we write, the footer.

The conventions (Wayback Machine Labs CONVENTIONS.md and the Explorer best practices) require, on every page: the Labs
footer, the Internet Archive logo linked to archive.org, a Feedback? mailto link, the Claude notice naming Mark Graham,
"last updated" with the time and zone written at build time; and on the About page: what the site is, its source, the dates
covered, the topics, when the numbers were taken, what is left out, how it was built, and (once the checks pass) the
accessibility statement. Nothing on a page says where the code is kept.
"""
import datetime
import html
import time
from urllib.parse import quote

from . import rebuilt_strip      # the shared "USAID, Rebuilt" bar: owned by the usaid-rebuilt repo, copied unchanged, never edited here
from .common import BASE, WB

TITLE = "PMI.gov, Rebuilt"
SUBTITLE = "The President’s Malaria Initiative website, rebuilt from copies saved by the Wayback Machine"
ORIGIN = "https://wayback-labs.sf.archive.org"
A11Y_ISO = "2026-12-03"  # the date the accessibility checks passed on the pages written for this copy; None until they pass
FEEDBACK = "mailto:info@archive.org?subject=" + quote(TITLE, safe="")
e = html.escape

NAV = [("About", "about/"), ("Documents", "documents/"), ("Earlier documents", "earlier-documents/"),
       ("Not in this copy", "not-in-this-copy/"), ("Search", "search/")]


def built_at():
    t = datetime.datetime.now().astimezone()
    return t.isoformat(timespec="minutes"), t.strftime("%B %-d, %Y, %-I:%M %p %Z")


BUILT_ISO, BUILT_TEXT = built_at()


def fmt_ts(ts):
    """20250131174216 -> ('January 31, 2025', '17:42:16 UTC')"""
    t = time.strptime(ts[:14], "%Y%m%d%H%M%S")
    return time.strftime("%B %-d, %Y", t), time.strftime("%H:%M:%S", t) + " UTC"


def a11y_line(own=True):
    """the statement is about the pages written for this copy; copied pages are the original site's, as archived"""
    if not A11Y_ISO:
        return ""
    d = time.strftime("%B %-d, %Y", time.strptime(A11Y_ISO, "%Y-%m-%d"))
    if own:
        return ("<p>The pages written for this copy (About, Documents, Earlier documents, Not in this copy, Search and the document pages) meet WCAG 2.2 Level AA "
                "accessibility (and WCAG 2.1 AA and 2.0 AA), checked %s by automated tests and manual review. Pages copied from pmi.gov are shown as the "
                "Wayback Machine saved them and have not been changed to meet it.</p>" % d)
    return "<p>This page is a copy of a page of pmi.gov as the Wayback Machine saved it; it has not been changed to meet accessibility standards.</p>"


def footer(own=False):
    return ('<footer id="ia-footer" data-pagefind-ignore>'
            "<p>A Wayback Machine Labs experiment, Internet Archive. Not an official site of the President’s Malaria Initiative, "
            "USAID or the U.S. government.</p>"
            "<p>This site was made by Claude, an AI model made by Anthropic, working in Claude Code at the direction of Mark Graham "
            "(Internet Archive). Mark Graham decided what it should be and what it should cover; Claude did the research and wrote the code. "
            '<a href="%sabout/">About this archive</a></p>'
            '<p>Feedback? <a href="%s">Email us</a></p>%s'
            '<p>Last updated <time datetime="%s">%s</time></p></footer>' % (BASE, FEEDBACK, a11y_line(own), BUILT_ISO, e(BUILT_TEXT)))


def logo():
    return ('<a class="ia-logo" href="https://archive.org/"><img src="%simg/internet-archive.png" alt="Internet Archive" width="36" height="36"></a>' % BASE)


def banner(ts, url):
    """the line above every captured page: where the page came from"""
    d, t = fmt_ts(ts)
    links = " &middot; ".join('<a href="%s%s">%s</a>' % (BASE, p, n) for n, p in [("About this archive", "about/"), ("Documents", "documents/"), ("Search", "search/")])
    return ('<div id="ia-banner" role="region" aria-label="About this copy" data-pagefind-ignore>%s<p><b>Archived copy, read-only.</b> This is a page of pmi.gov, the website of the President’s Malaria '
            'Initiative, as the Wayback Machine saved it on %s, %s. <a href="%s">View this capture in the Wayback Machine</a> &middot; %s</p></div>'
            % (logo(), d, t, e(WB.format(ts=ts, url=url), True), links))


def bar():
    """the shared bar, with its links written as full addresses (the accessibility checker reads a link that starts with / as a file of the site)"""
    return rebuilt_strip.html("pmi").replace('href="/', 'href="%s/' % ORIGIN)


def head_extra(ts_unused=None):
    return rebuilt_strip.css_tag() + '<link rel="stylesheet" href="%sia.css">' % BASE


def page(title, body, desc="", here="", pagefind=None, extra_head=""):
    """a complete page of our own (About, lists, search): title, description, shared bar, header, main, footer.
    pagefind: None (leave out of search), or the filter value for the page's kind"""
    nav = "".join('<a href="%s%s"%s>%s</a>' % (BASE, p, ' aria-current="page"' if p == here else "", n) for n, p in NAV)
    main = "<main" + (' data-pagefind-body data-pagefind-filter="type:%s"' % pagefind if pagefind else "") + ">" + body + "</main>"
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s</title>%s%s%s</head><body class="ia-own">%s'
            '<header id="ia-head" data-pagefind-ignore>%s<div class="ia-name"><a href="%s">%s</a><span>%s</span></div>'
            '<nav aria-label="This site">%s</nav></header>%s%s</body></html>'
            % (e(title), ('<meta name="description" content="%s">' % e(desc, True)) if desc else "", head_extra(), extra_head,
               bar(), logo(), BASE, e(TITLE), e(SUBTITLE), nav, main, footer(True)))
