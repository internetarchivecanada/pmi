# Explorer validation report: PMI.gov, Rebuilt

- Explorer: PMI.gov, Rebuilt (a rebuild of pmi.gov from Wayback Machine copies). Preview served from the studio and viewed at http://127.0.0.1:8499/pmi/; not deployed yet.
- Repository: ~/tmp/pmi (local, no GitHub repository yet). Checked at a scratch copy of it, commit `7303293` there.
- Date: December 3, 2026. Tools: explorer-checks skill 2026.11.30.1 (axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium).
- Pages checked: the pages written for this copy: About, Documents, Earlier documents, Not in this copy, Search, one document page, one earlier-document page, one library-address page. **Pages copied from pmi.gov were not part of the pass** (see below).

## Summary (must-fix items after fixes)

| Category | Must fix | Issues filed |
|---|---:|---|
| Accessibility | 0 | none (not filed; nothing open) |
| Security | 0 | none |
| Code validity | 0 | none |
| Best practices: missing element | not checked (explorer design checker not run) | none |

## Found and fixed during this run

| What | Category | Where | Fix |
|---|---|---|---|
| Page scrolled sideways at 320 px | Accessibility (WCAG 1.4.10) | Documents list | wide tables sit in a keyboard-focusable scroll region |
| Search box labelled only by a title | Accessibility (WCAG 3.3.2) | Search | visible label added |
| Link in a note not distinguishable except by colour | Accessibility (WCAG 1.4.1) | notes replacing filter forms | links underlined |
| Banner not inside a landmark | Accessibility (best practice) | every page | banner is a labelled region |
| Table header overlapped rows in axe's hit test | Accessibility (WCAG 1.4.3, review) | Not in this copy | sticky header removed; contrast measured by hand |
| `requests` 2.32.5 has PYSEC-2026-2275 | Security (A03, V15) | requirements.txt | pinned 2.33.1 |
| SHA-1 used for file names | Security (A04, V11) | pmi/common.py | `usedforsecurity=False` (never used for security) |
| Library-address pages redirected to a PDF, which a browser records as a failed request | Code validity | library-address pages | automatic redirect removed; page links to the document |

## Looked at, not failing

- Accessibility: all WCAG 2.2 A and AA criteria reviewed by hand for the pages written for this copy (checklist in the report); reflow at 320 px, focus rings, target sizes, filter status messages checked in the browser.
- Security: no secrets; text from archived pages is escaped before it reaches our pages; our scripts use no innerHTML; one subprocess call with fixed arguments; dependencies pinned and audited.
- Code validity: 78 advisory style notes from ruff in the build scripts, none blocking.

## Not covered: pages copied from pmi.gov

A run on a copied story page and the home and Angola pages found problems that are in the original pages as archived and that this rebuild does not change: a link with no text on the home page slider, link text that does not contain its visible label on country pages, colour contrast of the site's own styles, links distinguishable only by colour in story text, and an inline script that ends too early ("Unexpected end of input"; the script is byte for byte the archived one). These are why the accessibility statement on the pages says it covers the pages written for this copy only.

## Could not check

- Response headers (content type options, content security policy, HTTPS): they come from the studio's web server and could not be tested before deploy. Re-run with `--live-url` after deploy.
- The 404 page, because the checker treats a 404 answer as a failed request.

## Not decided, for the owner

- The wording of the accessibility statement (scoped to the pages we wrote).
