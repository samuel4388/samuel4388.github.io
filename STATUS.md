---
status_schema: 2
project_id: myblog
operational_state: ACTIVE
lifecycle_type: ONGOING
updated_at: 2026-12-25
---

# Blog Status

## Current summary

The Korean library is live at [samuel4388.github.io](https://samuel4388.github.io/).
The catalog covers nine original articles with their original dates and URLs.
Five are filed under 수학, two under 언어 and two under 생각.

## Local Orbit release candidate on 2026-12-25

- Two isolated builds produced the same 22 files. Checks covered 12 pages,
  213 internal references, 152 TeX expressions and four original images.
- All nine article bodies matched the tracked HTML. URLs and dates were
  preserved. The new list combines existing fields and categories as tags.
- The local docs directory matches the reviewed 22-file export byte for byte.
  Safari review covered the home page and one article at desktop and narrow
  widths. Touch interaction on a physical phone is unverified.
- The latest confirmed successful Pages run was for 87b40da. The Orbit
  changes are local and uncommitted. No push or deployment was made.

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
