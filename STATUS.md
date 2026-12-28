---
status_schema: 2
project_id: myblog
operational_state: ACTIVE
lifecycle_type: ONGOING
updated_at: 2026-12-28
---

# 사무엘의 수리 언어 블로그

## Current summary

The last published version is at [samuel4388.github.io](https://samuel4388.github.io/).
The catalog covers nine original articles with their original dates and URLs.
Five are filed under 수학, two under 언어 and two under 생각.

## Blog palette on 2026-12-28

The header uses blue for the logo and current menu, with navy for the
other links and search icon. The cover pairs blue-gray curves with
terracotta circles. The logo animation and article pages are unchanged
in structure. Two temporary builds matched all 25 files in tracked
`docs/`. Chrome checked 12 pages at five widths. Public deployment
and Mac activation are pending at commit time.

## Connected logo animation on 2026-12-28

The header now traces Σ → С → S → س → स and returns to Σ in 12 seconds.
The black speech bubble and ink blue stay fixed. Reduced motion keeps
the static favicon. Two temporary builds and tracked `docs/` matched
across 25 files. Only the mark and site version changed in the output.
Chrome checked 12 pages at five widths and compared 310 animation samples
with the selected design. Pages last served a0f54b8 at build time.

## Ink blue theme on 2026-12-28

The public theme uses #315D9B for accents and all logo letters, #204372
on hover and #5C708C for inactive controls. The two circles use #B85C56.
The illustration geometry and animation timing are unchanged.

Two isolated builds matched all 25 files in tracked `docs/`. Chrome checked
12 pages at five widths, tag filtering, keyboard focus, reduced motion
and both favicon color schemes. The last confirmed Pages build before
this change was 732b847. The new deployment requires a separate live check.

## Public synchronization on 2026-12-28

The editor now prepares updates from the public selection. It checks
two independent builds and only updates the public catalog, its articles
and attachments, and the generated site. Local tests covered publishing,
editing, removal, recovery and isolation of private material.

Two clean builds reproduced all 24 previous files. The only addition
in tracked `docs/` is `site-version.json`, a deterministic digest of
the other files. Before rollout, the Pages build and all 24 files and
ten directory URLs matched 88bd1aa. For subsequent releases the editor
records a new comparison baseline only after checking the remote commit,
the Pages result, the live files and any withdrawn URLs.

## Local integration on 2026-12-27

The local blog now manages its own storage and runs independently of the
former app servers. Isolated tests covered saving, reopening, automatic
backup and recovery in a fresh environment. Public preview builds ran
in temporary directories. Tracked `docs/` and the published site were
left unchanged. Live public deployment was not rechecked.

## Local verification on 2026-12-27

Safari reproduced an access error when opening local History. The
updated client checks the destination and blocks redirects. Safari and
Chrome both displayed the current list and fetched the archive after the
local restart. Server access checks stayed in place. Backup verification
remained current. No public build or tracked `docs/` changes were needed.

The local launcher now embeds the blog favicon. Safari showed the icon
on the home tab but kept the default compass on the existing favorite.
The same static test page showed the icon over loopback HTTP and the
compass when opened as a local file. No public build, tracked `docs/`
update or deployment was performed for this check.

The running local site now uses the title mark and favicon from 88bd1aa.
The two SVG files match that revision byte for byte. Isolated Chrome
checks covered the animated mark, reduced motion, narrow screens and
nested pages. The home palette is unchanged.

Local integration and restore checks passed. This work did not run a
public build, change tracked docs or publish the site. The comparison
used the local 88bd1aa files. Live public deployment was not rechecked.

## Local name update on 2026-12-25

- The home heading, navigation, page titles, sharing metadata and search
  index use the site name from index.qmd. The cover file is now ellipses.svg.
- Two separate Quarto builds and the tracked docs match across all 22 files.
  The 12 pages passed 213 internal reference checks. All nine article bodies,
  dates, links, search records, four images and 152 formulas are unchanged.
  Chrome checks covered 320–1440 px, tag filtering and text search.
- This update has not been pushed or deployed. At verification, remote main
  was 73b4838 and all 22 live files matched that revision over HTTPS.

## Published version on 2026-12-25 (73b4838)

- Two isolated builds produced the same 22 files. Checks covered 12 pages,
  213 internal references, 152 TeX expressions and four original images.
- All nine article bodies matched the tracked HTML. URLs and dates were
  preserved. The new list combines existing fields and categories as tags.
- At publication the local docs directory matched the reviewed 22-file export byte for byte.
  Safari review covered the home page and one article at desktop and narrow
  widths. Touch interaction on a physical phone is unverified.
- GitHub main advanced from 87b40da to 73b4838. All 57 repository files
  matched the planned release. [Pages run 51755125781](https://github.com/samuel4388/samuel4388.github.io/actions/runs/51755125781)
  completed successfully, including the deploy job.
- The live home, list, about page and nine original article URLs loaded.
  The browser showed the original dates, 152 MathML expressions and all
  article images. Tag filtering and search worked. No page overflow was
  observed at 390px. The later local name review also verified the published bytes.

## Verification on 2026-12-23

- Local Quarto 1.9.38 build passed for 11 pages, 150 internal references,
  152 TeX expressions and four original images. Chrome checks covered
  widths from 320 to 1440 pixels.
- The tracked docs in 9452209 matched an independent build from a fresh
  clone of the public main branch.
- GitHub Pages reported 9452209 built from main and /docs. All 22 published
  files and ten directory URLs returned the expected bytes over HTTPS.
  The previous published revision was b44f9eb.

## Maintenance

Keep public.json in sync with the published articles. Test changes with
a temporary output directory before updating docs. MathML spacing may vary
across browsers. Physical mobile devices were not tested for this release.
