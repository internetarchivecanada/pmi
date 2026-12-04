# pmi.gov — inventory from the Wayback Machine

Made 2026-12-03 from the Wayback Machine capture index and from captures read that day. Nothing here comes from the live web or from any other archive. Counts are of addresses in the index; "good copy" means a capture that answered OK (HTTP 200) before the notice replaced the site, and is not one of the stub answers described below.

## 1. What the index holds

| | |
|---|---|
| Captures of pmi.gov and hosts under it | 366,066, of 39,905 addresses, 2006-03-04 to 2026-04-06 |
| Hosts | www.pmi.gov (343,252 captures), pmi.gov (7,203), uat.pmi.gov (15,610; a test copy of the site, captured 2024-04-24 to 2025-01-30) |
| Storage host the site's pages loaded uploads from | d1u4sg1s9ptc4z.cloudfront.net: 19,221 captures of 5,665 addresses, 2021-08-11 to 2025-01-22 |
| Addresses with a good copy, www.pmi.gov and pmi.gov | 17,977 |
| Addresses with a good copy, storage host | 5,526 |

## 2. The changeover (homepage captures, times in UTC)

- 2025-01-31 09:53:08 — a full homepage capture ("Home - PMI - President's Malaria Initiative").
- 2025-01-31 17:42:16 — the last full-size homepage capture in the index. On 2026-12-03 a request for it from this Mac was answered with a redirect to the 19:37:07 capture below; a later request the same day from the studio played back the capture itself (1,335,394 bytes) and its SHA-1 matched the index digest. (An earlier version of this file said it could not be played back; that was only the first request.)
- 2025-01-31 17:43:35 — last capture of one of the site's own files that answered OK.
- 2025-01-31 19:37:07 — first small page, titled "U.S. Agency for International Development": "This site is temporarily unavailable while updates are in progress."
- 2025-02-01 — captures read "In order to be consistent with the President's Executive Orders, this website is currently undergoing maintenance as we expeditiously and thoroughly review all of the content."
- After 19:37:07 on 2025-01-31 the index holds 10,848 OK page captures, every one under 6 KB, and no site content. The last capture of any kind is dated 2026-04-06.

Cutoff used for everything below: 2025-01-31 19:37:07 UTC.

## 3. Three versions of the site (one homepage capture read per year, 2007–2025)

| Version | Homepage captures | What the captures show | Pages with a good copy | PDF and office files |
|---|---|---|---|---|
| First: plain pages (`.html`) | 2006 to 2014-03-30 | "PMI: Home"; folders /about/, /countries/, /funding/, /news/, /resources/, /technical/ | 434 | 703 addresses |
| Second: Sitefinity site | 2014-07-09 to 2021-04-25 | "Home \| PMI"; /news/, /resource-library/, /where-we-work/, documents under /docs/default-source/ | 1,892 | 2,173 addresses |
| Third: WordPress site (Avada theme) | 2021-08-11 to 2025-01-31 | "Home - PMI - President's Malaria Initiative"; menu About Us, Where We Work, What We Do, Impact, Resources, News | 1,287, plus 278 listing pages with a page number in the address | 1,232 addresses on www.pmi.gov, 504 more only on the storage host |

An address is counted under the version its newest good copy is dated in.

## 4. What the third (final) site was, from its own pages

Read from captures of 2025-01-22 to 2025-01-31:

- About Us (captured 2025-01-22): "We are the U.S. government's largest program leading the fight against malaria. Since 2006, together with its partners, PMI has saved millions of lives". The page says PMI "is overseen by a U.S. Global Malaria Coordinator and advised by an Interagency Advisory Group", names a "USAID Agency Lead for PMI" and a "CDC Agency Lead for PMI", and says "U.S. Congress appropriated $770 million to USAID for malaria in fiscal year 2020, which funds PMI."
- Where We Work (captured 2025-01-22): "PMI works in 27 partner countries in Africa and supports three programs in the Greater Mekong Subregion in Southeast Asia", with a page per country. The Angola page (captured 2025-01-29) carries a country fact sheet, a country profile and that country's Malaria Operational Plans by fiscal year, 2015 to 2024.
- Resources (captured 2025-01-22): a document library with the headings Annual Reports, Malaria Operational Plans (MOPs), Technical Documents, Reports, Branding and Country Profiles, and a filter by technical area, country and date. The filter showed counts, for example Indoor Residual Spraying 247, Vector Control 211, Monitoring & Evaluations 188, Entomological Monitoring 174, and 13 to 61 documents per country.
- News (captured 2025-01-22): Stories, News & Events, Press, Photo Gallery, with a filter by country and topic.
- Impact (captured 2025-01-22): yearly figures such as "36.8m mosquito nets delivered in 2023".

How it worked, as far as the captures show:

- The site's own sitemap files were captured on 2024-11-07. They list 1,016 addresses: 731 posts (stories, news, press), 83 pages, 95 tag listings, 9 category listings, and filter listings.
- Each library document had a short address of its own (for example `/2023_pmi-evolve-mozambique-eosr_final-508/`) that only ever answered with a redirect to a PDF. 1,496 such addresses are in the index. In a sample of 60 read on 2026-12-03, 58 pointed to PDFs and 2 to other pages; 55 of the 58 PDFs have a good copy.
- Uploaded files were served from the storage host from 2021 and from `www.pmi.gov/wp-content/uploads/` in 2024–2025. By upload path, the final site's PDFs number 1,708: 935 captured on both hosts, 504 only on the storage host, 269 only on www.pmi.gov. Plus 28 office files.
- The library and news listings were filled in by script as the reader scrolled or filtered.

## 5. Coverage of the final site

| | Listed in the site's sitemap (2024-11-07) | Have a good copy | Copy dated November 2024 to January 2025 |
|---|---|---|---|
| Posts | 731 | 730 | 729 |
| Pages | 83 | 83 | 83 |
| Tag listings | 95 | 95 | 95 |
| Category listings | 9 | 9 | 9 |
| Author listings | 2 | 2 | 2 |
| Filter listings (country, date, document type, report, technical area, training, language) | 90 | 5 | 5 |
| Addresses internal to the theme | 7 | 0 | – |

- The one post without a good copy, `/pmi-at-astmh/`, only ever answered with a redirect.
- In a sample of 60 page copies requested from this Mac, 59 were played back at their own capture time. The one that was not is the 17:42 homepage above, which the studio later fetched whole.
- Images on www.pmi.gov: 5,245 addresses (4,007 are resized versions of other images); 965 more only on the storage host.

## 6. What is missing or cut short

**Not archived**

- The library's filter results. The filter addresses in the sitemap (`?country=angola` and the like) were captured, but every one returned the same page whatever the country, so they hold no filtered list. The counts on the Resources page are all that remains of the filter.
- Most of the long Resources list as it stood in 2025. Page 1 (50 entries) was captured 2025-01-22. Pages 2 to 23 were captured, but mostly in 2022. One attempt on 2024-12-16 was captured as "Access Denied".
- An estimated 5% of the documents behind the 1,496 library addresses: 3 of 58 sampled PDFs have no good copy on either host. This is a sample; the exact number needs every redirect read, which the build would do.

**Files (every chosen copy was tested on 2026-12-03 by asking the Wayback Machine for its last 1,024 bytes)**

| | Tested | Whole | Cut at exactly 1 MiB | Not whole, but another capture is | Not returned by the Wayback Machine |
|---|---|---|---|---|---|
| Third site, www.pmi.gov | 1,232 | 1,228 | 0 | 0 | 4 Word templates (requests bounce between two captures) |
| Third site, only on the storage host | 504 | 503 | 0 | 1 | 0 |
| Second site | 2,173 | 2,163 | 2 (both have a whole copy in another capture) | 8 | 0 |
| First site | 703 | 687 | 0 | 0 | 16 PDFs whose only capture is from 2008 (the transfer breaks off part way) |

So of 4,612 PDF and office files tested, 4,592 have a whole copy and 20 were not returned whole by the Wayback Machine on 2026-12-03. Whether those 20 can be fetched on another day is not known. One more copy cut at exactly 1 MiB is on the storage host, at a tracked-link variant of an address whose plain form has a whole copy.

"Whole" means: the archived size equals the size the pmi.gov server declared, the file is not exactly 1,048,576 bytes, and a PDF ends with its end-of-file line.

**Stub answers left out**

- In 2024 the bare host `pmi.gov` answered OK with a 380-byte page that forwards to www.pmi.gov, for 151 different addresses, including old PDF addresses. These are not copies of anything.
- uat.pmi.gov, the test host: 4,171 addresses with a good copy. Not used.

## 7. Documents across all three versions

Comparing the chosen PDF copies by content: 2,382 distinct PDFs in all. 1,586 are among the final site's files. 796 are found only at addresses of the two earlier versions (about 0.7 GB).

Earlier stories: of 1,726 story and news addresses on the second site (the same items appear under several folders), 1,236 end in a name that is also an address on the final site.

## 8. Size

Chosen copies, compressed sizes from the index: final site on www.pmi.gov 3.1 GB (PDFs 1.85 GB, images 0.91 GB, pages 0.20 GB), storage-host-only files 0.94 GB, earlier-only PDFs 0.70 GB. Each final-site page carries about 1.2 MB of style rules inside the page, so 1,565 pages are about 2 GB unpacked.

## Files

`index.tsv`, `cloudfront.tsv` (capture indexes); `picks.tsv`, `picks_storage.tsv` (the copy chosen for each address); `file_checks.jsonl`, `file_checks_storage.jsonl`, `file_checks_alt.jsonl`, `file_tally.json` (completeness tests); `sitemap_gaps.tsv`; `redirect_only_v3.tsv` (the 1,496 library addresses); `sample_checks.json`; `samples/` (captures read by hand).
