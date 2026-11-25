<!-- janitor:begin:recent -->
- `a0d83f229f8084f5706142128a2022d3d4d24378`: Run the deploy from the content directory (Pagecast writes .pagecast/ in cwd)
- `dc3d5cf276adb8b16cf351f12979f77f50e43292`: Add report-from-task publisher; narrow ID check to exact 32-hex
- `01345f5ac18d57d45e8f7c1a13999fb0321fda10`: Make tables swipeable and tighten layout on phones
- `cc72ecbcf60de057ba9cdd23c7733d6e99c4e254`: Add reports standard, design tokens, template, publisher and secrets check
<!-- janitor:end:recent -->

## Owner decisions

- Nov 24, 2026: reports are dark first and use the band layout in `DESIGN.md` (wide bands, heavy condensed capitals,
  stat tiles, cards). The owner reads in dark mode only. The old narrow warm-paper column is retired.
- Nov 24, 2026: everything the owner is meant to read, plans included, goes out as a report link. No relative paths.
  The same rule is in the shared agent rules (in Infra, merged) and in the `report` skill on the Mac.
- Nov 24, 2026: `reports.khamel.com/` is a dashboard of all pages, newest first, by day or by repo, with kind, repo,
  title, link and date for each page.
- Nov 24, 2026: `bed` = ask the owner everything first, write the handoff, work alone for 1 to 1999 minutes, end
  with a bed report. At 5 AM PT all bed reports of the night become one morning report. Owner decision, same
  night: no #inbox message; the newest morning report is at `/morning/` and at the top of the dashboard. The morning job runs on the Mac, because the publish credential is there only (R-2).
- Nov 24, 2026, 11:06 PM PT (bed): land all four open PRs (#7, #9, #10, #11). A branch with a push in the last hour
  belongs to its own session; leave it. The reply Worker (#10) does not check the Access token itself: Access
  guards the path (rule 8, no extra security inside the moat).
- Nov 24, 2026: the owner accepted design v2. A browser can hold an old stylesheet; cause and fix are in `INFRA.md`
  (Cache).
