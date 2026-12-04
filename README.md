# PMI.gov, Rebuilt

A read-only copy of pmi.gov, the website of the U.S. President's Malaria Initiative (PMI), rebuilt from copies saved by the
Wayback Machine: its pages in their own look, and the documents of all three versions of the site, with search.
Live (once deployed) at https://wayback-labs.sf.archive.org/pmi/ . A Wayback Machine Labs experiment at the Internet Archive.

The site's address began showing a "temporarily unavailable" page on January 31, 2025 (first captured 19:37:07 UTC). Everything here is
taken from Wayback Machine captures from before that moment; nothing comes from the live web or from any other archive.

## How it was built

Made by Claude, an AI model made by Anthropic, working in Claude Code at the direction of Mark Graham (Internet Archive). Mark Graham decided what it should be and what it should cover;
Claude did the research and wrote the code.

1. **Inventory** (`tools/`, `inventory/INVENTORY.md`). `cdx_index.py` and `cdx_host.py` copy the Wayback Machine's capture index (CDX) for
   pmi.gov and for the storage host its WordPress pages loaded uploads from (d1u4sg1s9ptc4z.cloudfront.net). `report.py` and
   `check_files.py` count what is there by site version and test whether each chosen PDF is whole (last 1,024 bytes, not exactly 1 MiB).
2. **Fetch** (`pmi/fetch.py`). For every address it takes the newest good capture, newest first, and records the capture it was served. A copy has to
   match the digest the index lists for that capture, not be one of the stub answers the site gave for many addresses, not be cut at exactly 1 MiB
   (Common Crawl uploads), and a page has to end with its closing tag. It reads each page for the style sheets, scripts, images and fonts it uses and
   fetches those, reads where each library address (a short address that forwarded to a PDF) pointed, and fetches the documents. Runs on the studio,
   where the Wayback Machine answers; resumable.
3. **Build** (`pmi/build.py`, `pmi/pages.py`, `pmi/template.py`). Rewrites each page's addresses to point inside the copy (or to the Wayback Machine for
   anything not held), removes tracking and live third-party scripts, adds the archive banner, the shared "USAID, Rebuilt" bar
   (`pmi/rebuilt_strip.py`, copied unchanged from the usaid-rebuilt project) and the footer, writes a page for each document, the document lists,
   About, "Not in this copy", search and a sitemap, then builds the Pagefind index.

Python 3.12, requests, Beautiful Soup, surt and Pagefind (`requirements.txt`).

## How to use it

```
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
# the capture index (about 40 minutes, from a machine the Wayback Machine answers)
.venv/bin/python tools/cdx_index.py && .venv/bin/python tools/cdx_host.py d1u4sg1s9ptc4z.cloudfront.net cloudfront
.venv/bin/python -m pmi.fetch plan        # what would be fetched
.venv/bin/python -m pmi.fetch run         # fetch (hours; resumable); then: verify, repair
.venv/bin/python -m pmi.build             # data/ -> public/
python3 tools/serve.py                    # http://localhost:8499/pmi/
python3 tools/linkcheck.py                # every link inside the copy must name a file
```

`tools/studio.sh` does the same on the studio. Data (`data/`, `public/`, the index files) is not kept in the repository.
