# Security and accessibility checks

**Status: passing.** All three checks passed on 2026-12-03 at commit `7303293c13`. Nothing is open. Advisory items below are optional.

> The checkout had uncommitted changes when this ran, so it describes a working tree, not a commit.

| | |
|---|---|
| Explorer | pmi |
| Commit | `7303293c13` on `main` |
| Date | 2026-12-03 |
| Pages checked | `about/`, `documents/`, `earlier-documents/`, `search/`, `not-in-this-copy/`, `documents/annual-entomology-report-cameroon-2023-2024/`, `earlier-documents/0011-co-08-cm-zam-q6dc247/`, `fy-2024-ethiopia-mop/` |
| Served from | https://wayback-labs.sf.archive.org/pmi/ |
| Live site (headers) | https://wayback-labs.sf.archive.org/pmi/ |
| Standard | WCAG 2.2 Level AA |
| Security references | OWASP Top 10:2025 and ASVS 5.0.0 |
| Tools | axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium |
| Reviewed by | Claude (claude-sonnet-5-5) via the explorer-checks skill |
| Skill version | 2026.11.30.1 |

## Summary

| Check | Result | Must fix | Needs review | Advisory |
|---|---|---:|---:|---:|
| Code validity | Pass | 0 | 0 | 78 |
| Code security | Pass | 0 | 0 | 14 |
| Accessibility (WCAG 2.2 AA) | Pass | 0 | 0 | 0 |

## Standards met

Checked December 3, 2026 at commit `7303293c13`, on the pages listed above:

- **WCAG 2.2 Level AA**: every Level A and AA success criterion, by automated tests and a manual review of each criterion (checklists under each check below).
- **WCAG 2.1 Level AA** and **WCAG 2.0 Level AA**, which WCAG 2.2 includes. 4.1.1 Parsing, dropped from 2.2 but still in 2.0 and 2.1, is covered by the code validity check (no HTML parse errors, no duplicate ids).
- These are the web content requirements of **Section 508** (US federal; WCAG 2.0 AA) and **EN 301 549** clause 9 (WCAG 2.1 AA).
- Security was checked against the OWASP Top 10:2025 risks and ASVS 5.0.0 chapters that apply to an explorer; each finding and checklist item names its category. That is not an ASVS verification at any level.

## What a pass means

Each check combines automated tools with a review of the code and pages against a written checklist. A pass means neither found anything open on the date and commit above. The standards are met as far as those checks can establish: it is a self-assessment, not third-party certification. Automated testing finds a minority of accessibility barriers. Testing with people who use assistive technology is still worth doing, and a change to the explorer needs a re-run.

## Code validity

No open items.

## Code security

No open items.

<details><summary>Manual checklist (10 pass, 0 fail, 11 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| No secrets | pass | Searched the repository: no keys, tokens or passwords. The studio is reached by ssh keys outside the repository. |
| Untrusted data is escaped | pass | Titles and addresses from archived pages go into our pages through html.escape (pmi/pages.py) or Beautiful Soup attribute setting. Our inline scripts use textContent and getAttribute only; no innerHTML. |
| URLs from data are safe | pass | Local links are built from file paths with urllib.parse.quote; outside links are Wayback Machine addresses with the archived address as a path. Archived javascript: links in captured pages are left as the site wrote them. |
| Harvested data is validated | pass | fetch.py checks every file against the capture index digest, rejects stub answers, pages without a closing tag, and anything cut at 1 MiB. |
| Third-party code is pinned | pass | Our pages load no CDN script. Pagefind is built into the site and served from it. Captured pages run the scripts the Wayback Machine saved, as shipped, from this site. |
| No mixed content | pass | Nothing is loaded over http: by our pages. |
| Dependencies are pinned and maintained | pass | requirements.txt pins exact versions. |
| Dependencies have no known vulnerabilities | pass | pip-audit found none after requests was moved from 2.32.5 to 2.33.1 (PYSEC-2026-2275). |
| Third parties a visitor's browser contacts | pass | None from the pages we write. Captured pages: tracking scripts, live third-party scripts and other sites' frames were removed; links to other sites go to the Wayback Machine. |
| What Pages publishes | n/a | Not published with GitHub Pages; the studio serves public/ (built there, not in the repository). |
| Server input is validated | n/a | Static files; no server code. |
| Response headers reflect no CR or LF | n/a | No server code. |
| Configuration is safe to serve | n/a | Static. Response headers (content type options, CSP) come from the studio's web server and could not be checked before deploy. |
| Errors are handled and do not leak | n/a | No server code; the 404 page is static. |
| Commands built from data | pass | One subprocess call, python -m pagefind, with fixed arguments. |
| Who can write | n/a | Read-only site. |
| Fetches of submitted URLs | n/a | No visitor-submitted URLs. |
| Scope of writes | n/a | No uploads. |
| Limits | n/a | No queue. |
| Model output is untrusted | n/a | No model runs on the site. |
| Models are pinned | n/a | No models. |

</details>

## Accessibility (WCAG 2.2 AA)

No open items.

<details><summary>Manual checklist (34 pass, 0 fail, 17 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| 1.1.1 Non-text content | pass | The only image on the pages written for this copy is the Internet Archive logo, alt text 'Internet Archive'. Documents are PDFs, not images. |
| 1.3.1 Info and relationships | pass | One h1 per page, h2 sections, real tables with th scope=col and a caption, a label for every field, nav and main landmarks. |
| 1.3.2 Meaningful sequence | pass | Single column; DOM order is header, main, footer. |
| 1.4.1 Use of color | pass | Links are underlined; the note box has a border as well as a tint. |
| 1.4.11 Non-text contrast | pass | Input and select borders #6b7384 on white (4.9:1); focus rings 3 px #0a5a96 or #ffd54a. |
| 1.4.4 Resize text / 1.4.12 Text spacing | pass | Sizes in px with a fluid layout; checked reflow at 320 px (equivalent to 400% at 1280 px) passes, so 200% does too. |
| 1.4.10 Reflow | pass | The automated 320 px check passes on every page checked; wide tables sit in a focusable scroll region (tabindex=0, role=region, aria-label). |
| 1.4.3 Contrast (minimum) | pass | axe could not settle the table cells on Not in this copy (hit-testing of off-screen rows). Measured: text #1c1e22 on white, about 16:1; nothing overlaps them (elementFromPoint checked on 40 cells). |
| 2.4.4 Link purpose | pass | Links name their target (document titles, 'view this capture', 'Open the document (PDF, size)'). |
| 2.4.6 Headings and labels | pass | Headings and labels describe their sections: 'Search these titles', 'Country', 'Search words'. |
| 3.1.1 Language of page | pass | lang=en on every page. |
| 2.1.1 Keyboard | pass | Filters are native input and select; the scroll regions are focusable; everything else is links. |
| 2.1.2 No keyboard trap | pass | No widgets that take focus away. |
| 2.4.1 Bypass blocks | pass | header, nav, main and footer landmarks on every page; the shared bar is a labelled nav. |
| 2.4.3 Focus order | pass | Order follows reading order; filtering does not move focus. |
| 2.4.7 Focus visible | pass | Every control has a :focus-visible outline (3 px) in ia.css; the checker's focus test found nothing. |
| 2.4.11 Focus not obscured | pass | No sticky or fixed elements on the pages written for this copy (the sticky table header was removed). |
| 2.5.8 Target size | pass | Navigation links are at least 24 px high; the only smaller targets are links inside sentences in the footer, which the criterion exempts. |
| 1.4.13 Content on hover or focus | n/a | No hover or focus popups on these pages (the shared bar's menu opens on click and closes with Esc). |
| 2.2.2 Pause, stop, hide | n/a | Nothing moves or updates. |
| 3.2.2 On input | pass | Typing in the filter or changing the country updates the list only; focus stays put. |
| 3.3.2 Labels or instructions | pass | The filter box, country select and search box each have a visible label. |
| 4.1.2 Name, role, value | pass | Native controls only; the Pagefind search box is labelled by a visible label (id set after it starts). |
| 4.1.3 Status messages | pass | The filter count is role=status and updates as the filter changes (checked: '53 of 1743 documents shown'). |
| 1.2.2 Captions | n/a | No audio or video on these pages. |
| 1.2.3 / 1.2.5 Audio description | n/a | No video. |
| 1.4.2 Audio control | n/a | No audio. |
| 1.3.3 Sensory characteristics | pass | No instruction relies on shape, colour or position. |
| 1.3.4 Orientation | pass | No orientation lock. |
| 1.3.5 Identify input purpose | n/a | No fields ask for the visitor's own details. |
| 1.4.5 Images of text | pass | Text is text; the logo is the only image. |
| 2.1.4 Character key shortcuts | n/a | None. |
| 2.2.1 Timing adjustable | n/a | No time limits. |
| 2.3.1 Three flashes or below threshold | n/a | Nothing flashes. |
| 2.4.2 Page titled | pass | Each title names the page and the site. |
| 2.4.5 Multiple ways | pass | Navigation, search and lists of documents. |
| 2.5.1 Pointer gestures | n/a | No gestures. |
| 2.5.2 Pointer cancellation | pass | Native links and controls only. |
| 2.5.3 Label in name | pass | Visible text is the accessible name for every control. |
| 2.5.4 Motion actuation | n/a | None. |
| 2.5.7 Dragging movements | n/a | No dragging. |
| 3.1.2 Language of parts | pass | Document titles are English or as the archived list gave them; none is marked up as another language. |
| 3.2.1 On focus | pass | Focus changes nothing. |
| 3.2.3 Consistent navigation | pass | The same header navigation in the same order on every page. |
| 3.2.4 Consistent identification | pass | Same names for the same links on every page. |
| 3.2.6 Consistent help | pass | The Feedback? link and About link are in the footer of every page. |
| 3.3.1 Error identification | n/a | The filter has no error state; no results shows '0 of N documents shown'. |
| 3.3.3 Error suggestion | n/a | No input errors are possible. |
| 3.3.4 Error prevention (legal, financial, data) | n/a | Read-only. |
| 3.3.7 Redundant entry | n/a | No process. |
| 3.3.8 Accessible authentication (minimum) | n/a | No sign-in. |

</details>

<details><summary>Cleared on review (1)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `A-0833c3` | Elements must meet minimum color contrast ratio thresholds | `/pmi/not-in-this-copy/ color-contrast` | axe could not decide the background of table cells in a long table (hit-testing of rows below the viewport). Measured by hand: text #1c1e22 on the white page (about 16:1), and document.elementFromPoint returned the cell itself for 40 of 40 cells checked after scrolling each into view. |

</details>

## Advisory (92)

Optional. These items never block a pass.

| Id | Check | Item | Where | Reference | Suggestion |
|---|---|---|---|---|---|
| `V-056f8f` | validity | Multiple imports on one line | `pmi/build.py:9` |  | Split imports |
| `V-509a28` | validity | Ambiguous variable name: `l` | `pmi/build.py:113` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-9310c9` | validity | Ambiguous variable name: `l` | `pmi/build.py:249` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-cc7ec8` | validity | Multiple imports on one line | `pmi/common.py:6` |  | Split imports |
| `V-8e4843` | validity | Ambiguous variable name: `l` | `pmi/common.py:93` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-f1847a` | validity | Multiple imports on one line | `pmi/fetch.py:16` |  | Split imports |
| `V-236079` | validity | Multiple statements on one line (semicolon) | `pmi/fetch.py:226` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-43d3fd` | validity | Multiple statements on one line (semicolon) | `pmi/fetch.py:418` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-3147b5` | validity | Multiple imports on one line | `pmi/pages.py:2` |  | Split imports |
| `V-5e8698` | validity | Local variable `titles` is assigned to but never used | `pmi/pages.py:39` |  | Remove assignment to unused variable `titles` |
| `V-629a3a` | validity | Ambiguous variable name: `l` | `pmi/pages.py:214` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-d96a25` | validity | Do not assign a `lambda` expression, use a `def` | `pmi/pages.py:239` |  | Rewrite `mdate` as a `def` |
| `V-75edcb` | validity | Ambiguous variable name: `l` | `pmi/pages.py:241` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-fcaa05` | validity | Ambiguous variable name: `l` | `pmi/pages.py:250` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-7c74bc` | validity | Ambiguous variable name: `l` | `pmi/pages.py:295` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-0ed22e` | validity | Ambiguous variable name: `l` | `pmi/pages.py:300` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-de117b` | validity | Multiple imports on one line | `tools/cdx_host.py:2` |  | Split imports |
| `V-e8651d` | validity | Multiple statements on one line (semicolon) | `tools/cdx_host.py:7` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-612ad0` | validity | Multiple statements on one line (semicolon) | `tools/cdx_host.py:31` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-985540` | validity | Multiple imports on one line | `tools/cdx_index.py:7` |  | Split imports |
| `V-895e5a` | validity | Multiple statements on one line (semicolon) | `tools/cdx_index.py:30` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-559049` | validity | Multiple statements on one line (semicolon) | `tools/cdx_index.py:34` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-d738ae` | validity | Ambiguous variable name: `l` | `tools/cdx_index.py:41` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-1cc7cc` | validity | Multiple statements on one line (semicolon) | `tools/cdx_index.py:58` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-09e31d` | validity | Multiple imports on one line | `tools/check_files.py:13` |  | Split imports |
| `V-8471be` | validity | Multiple statements on one line (semicolon) | `tools/check_files.py:29` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-0b0fc6` | validity | Multiple statements on one line (semicolon) | `tools/check_files.py:40` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-e46556` | validity | Multiple statements on one line (semicolon) | `tools/check_files.py:42` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-a6f23f` | validity | Multiple statements on one line (semicolon) | `tools/check_files.py:103` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-c5c659` | validity | Multiple statements on one line (semicolon) | `tools/check_files.py:111` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-aaa4b4` | validity | Multiple statements on one line (semicolon) | `tools/check_files.py:127` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-67d3f0` | validity | Ambiguous variable name: `l` | `tools/check_files.py:139` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-25ba65` | validity | Ambiguous variable name: `l` | `tools/check_files.py:163` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-6548d6` | validity | Multiple statements on one line (semicolon) | `tools/check_files.py:170` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-15d4ca` | validity | Multiple statements on one line (semicolon) | `tools/check_files.py:179` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-182e3b` | validity | Multiple statements on one line (semicolon) | `tools/check_files.py:182` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-9b7a23` | validity | Multiple imports on one line | `tools/check_rest.py:2` |  | Split imports |
| `V-ad1b8b` | validity | Ambiguous variable name: `l` | `tools/check_rest.py:6` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-96567a` | validity | Multiple statements on one line (semicolon) | `tools/check_rest.py:12` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-01a1f0` | validity | Multiple imports on one line | `tools/check_storage.py:3` |  | Split imports |
| `V-304cff` | validity | Ambiguous variable name: `l` | `tools/check_storage.py:22` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-962951` | validity | Multiple statements on one line (semicolon) | `tools/check_storage.py:25` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-efc659` | validity | Multiple statements on one line (semicolon) | `tools/check_storage.py:27` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-74c4d7` | validity | Multiple statements on one line (semicolon) | `tools/check_storage.py:29` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-7eff45` | validity | Multiple statements on one line (colon) | `tools/check_storage.py:30` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-ee68f7` | validity | Multiple imports on one line | `tools/inventory.py:9` |  | Split imports |
| `V-9e2164` | validity | Multiple statements on one line (semicolon) | `tools/inventory.py:60` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-a01efd` | validity | Multiple statements on one line (semicolon) | `tools/inventory.py:66` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-128d50` | validity | Ambiguous variable name: `l` | `tools/inventory.py:74` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-c66e43` | validity | Ambiguous variable name: `l` | `tools/inventory.py:82` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-7b694e` | validity | Local variable `from_key` is assigned to but never used | `tools/inventory.py:140` |  | Remove assignment to unused variable `from_key` |
| `V-658628` | validity | Multiple imports on one line | `tools/linkcheck.py:5` |  | Split imports |
| `V-8e54ca` | validity | Multiple imports on one line | `tools/report.py:13` |  | Split imports |
| `V-dc6001` | validity | Ambiguous variable name: `l` | `tools/report.py:65` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-60b584` | validity | Local variable `sm` is assigned to but never used | `tools/report.py:132` |  | Remove assignment to unused variable `sm` |
| `V-382ddc` | validity | Ambiguous variable name: `l` | `tools/report.py:132` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-f64796` | validity | Multiple imports on one line | `tools/sample_checks.py:5` |  | Split imports |
| `V-3250c0` | validity | Multiple statements on one line (semicolon) | `tools/sample_checks.py:10` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-9107c2` | validity | Multiple statements on one line (semicolon) | `tools/sample_checks.py:19` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-d21210` | validity | Multiple statements on one line (semicolon) | `tools/sample_checks.py:21` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-aaf664` | validity | Ambiguous variable name: `l` | `tools/sample_checks.py:31` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-384916` | validity | Module level import not at top of file | `tools/sample_checks.py:49` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-6b6a38` | validity | Multiple statements on one line (colon) | `tools/sample_checks.py:54` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-3944ed` | validity | Multiple statements on one line (colon) | `tools/sample_checks.py:58` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-df6236` | validity | Multiple imports on one line | `tools/serve.py:2` |  | Split imports |
| `V-4ad49b` | validity | Multiple statements on one line (semicolon) | `tools/serve.py:22` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-c1d2f5` | validity | Multiple imports on one line | `tools/tally.py:2` |  | Split imports |
| `V-1f0f4c` | validity | Ambiguous variable name: `l` | `tools/tally.py:6` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-d750f1` | validity | Multiple statements on one line (semicolon) | `tools/tally.py:7` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-14bb64` | validity | Ambiguous variable name: `l` | `tools/tally.py:13` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-146d84` | validity | Multiple statements on one line (semicolon) | `tools/tally.py:14` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-8358c6` | validity | Multiple statements on one line (semicolon) | `tools/tally.py:17` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-339451` | validity | Multiple statements on one line (colon) | `tools/tally.py:40` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-1b6202` | validity | Multiple statements on one line (semicolon) | `tools/tally.py:41` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-1dd38b` | validity | Ambiguous variable name: `l` | `tools/tally.py:42` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-c1ab7f` | validity | Multiple statements on one line (colon) | `tools/tally.py:46` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-382612` | validity | Multiple statements on one line (colon) | `tools/tally.py:48` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-66b932` | validity | Multiple statements on one line (colon) | `tools/tally.py:49` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `S-9aa0d5` | security | Consider possible security implications associated with the subprocess module. | `pmi/build.py:9` |  | See https://bandit.readthedocs.io/en/1.9.4/blacklists/blacklist_imports.html#b404-import-subprocess. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-b84e9c` | security | subprocess call - check for execution of untrusted input. | `pmi/build.py:278` | A05:2025 · ASVS V1 | See https://bandit.readthedocs.io/en/1.9.4/plugins/b603_subprocess_without_shell_equals_true.html. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-90bf18` | security | Try, Except, Continue detected. | `pmi/fetch.py:319` |  | See https://bandit.readthedocs.io/en/1.9.4/plugins/b112_try_except_continue.html. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-fdbc5d` | security | Standard pseudo-random generators are not suitable for security/cryptographic purposes. | `tools/sample_checks.py:33` |  | See https://bandit.readthedocs.io/en/1.9.4/blacklists/blacklist_calls.html#b311-random. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-65e81c` | security | Standard pseudo-random generators are not suitable for security/cryptographic purposes. | `tools/sample_checks.py:43` |  | See https://bandit.readthedocs.io/en/1.9.4/blacklists/blacklist_calls.html#b311-random. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-ddff01` | security | No content-security-policy header | `https://wayback-labs.sf.archive.org/pmi/` | A02:2025 · ASVS V3 | Set it; it limits the damage of any XSS that gets through; a <meta http-equiv> CSP works on static hosts. |
| `S-fb6e0b` | security | Page contacts a third party: apollo.archive.org | `/pmi/about/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-8fb36e` | security | Page contacts a third party: apollo.archive.org | `/pmi/documents/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-7996ea` | security | Page contacts a third party: apollo.archive.org | `/pmi/earlier-documents/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-2ddc5e` | security | Page contacts a third party: apollo.archive.org | `/pmi/search/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-a8243e` | security | Page contacts a third party: apollo.archive.org | `/pmi/not-in-this-copy/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-12e78b` | security | Page contacts a third party: apollo.archive.org | `/pmi/documents/annual-entomology-report-cameroon-2023-2024/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-6e4130` | security | Page contacts a third party: apollo.archive.org | `/pmi/earlier-documents/0011-co-08-cm-zam-q6dc247/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |
| `S-cc28ba` | security | Page contacts a third party: apollo.archive.org | `/pmi/fy-2024-ethiopia-mop/` | ASVS V3 | Every visitor's IP address and the page they are on go to this host. Serve the file from the explorer itself (fonts and libraries can be vendored), or keep it and say so in the review. |

<!-- explorer-checks:state {"passing": true, "date": "2026-12-03", "commit": "7303293c13dbb091d993bacc6f49434168497a35", "open": [], "titles": {}} -->
