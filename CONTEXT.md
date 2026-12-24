<!-- janitor:begin:recent -->
### Owner decisions

- 2026-12-20, 2:27 PM PT: "r64- yes on both" (R-64). A decision card with no answer after 3 days takes its recommended choice; the ledger records source `default`, bound to the page version (`page_time`), and the morning report lists it. Money, public exposure, deletes and legal steps never default. Owner tasks have their own homepage band; nothing ages off silently. Live Dec 20, 2026 (#108, #119; Infra #3546, #3550).
- 2026-12-19, 5:13 PM PT: reset the December retry counter to 0 once (done 5:14 PM PT; old file kept as `~/.local/state/reports/retry-budget.json.2026-12-19-before-reset`). 5:14 PM PT: "100 reports is arbitrary, make it 500": the retry timer may make 500 deploys a month, at most 8 for one page (Khamel83/infra#3508). Issue #97.
- 2026-11-24: Reports are dark first and use the band layout in `DESIGN.md`. The old narrow warm-paper column is retired.
- 2026-11-24: Everything the owner is meant to read, including plans, goes out as a report link. No relative paths (Khamel83/infra#2421, merged).
- 2026-11-24: `reports.khamel.com/` is a dashboard of all pages, newest first, by day or by repo.

### Recent source activity (past commits, not open tasks)
- 2026-12-22 · #123 is live. A named reply reached its service once. The service updated the page and the verifier confirmed delivery. This route originally skipped local reference registration. It must use the same lookup as session delivery.
- 054be465b3aa45b5e03e3d688d4ed67fcd283dc9: Handoff recorded design v2 and the dashboard as live, and recorded open gaps (#8).
- 1610c99fec9e663c8503facd276c1975003a840f: Design v2 (dark first, bands, layout parts) and the dashboard at / (#6).
- a0d83f229f8084f5706142128a2022d3d4d24378: Deploy runs from the content directory.
- dc3d5cf276adb8b16cf351f12979f77f50e43292: Added report-from-task publisher and narrowed the ID check to exact 32-hex.
- 01345f5ac18d57d45e8f7c1a13999fb0321fda10: Tables are swipeable and the layout is tighter on phones.
- cc72ecbcf60de057ba9cdd23c7733d6e99c4e254: Added reports standard, design tokens, template, publisher and secrets check.

Source commit: 16a226033e1953fb0f90cac4e9c94608af73e9de

Deployed runtime state is not verified by this remote evidence.
<!-- janitor:end:recent -->

## Delivery checks · Dec 23, 2026 PT

An answer, delivery to a session and a later verified recovery are separate events.
The morning report can retire one warning after the worker records a matching recovery.
The decision and default rules stay the same.

## Owner decisions

- Nov 25, 2026, 6:56 PM PT (reply on https://reports.khamel.com/reports/idea-ledger/): republish in place; the no-scripts rule is not strict; the agent chooses the thread ID. Each decision on a page gets its own answer buttons, not one reply box at the end. Owner, 7 PM PT: replies must reach the repo whose page it is, not only Factory (`bin/report-replies` reads them; the reply-routing change is open as R-10).

- Nov 24, 2026: reports are dark first and use the band layout in `DESIGN.md` (wide bands, heavy condensed capitals,
  stat tiles, cards). The owner reads in dark mode only. The old narrow warm-paper column is retired.
- Nov 24, 2026: everything the owner is meant to read, plans included, goes out as a report link. No relative paths.
  The same rule is in the shared agent rules (in Infra, merged) and in the `report` skill on the Mac.
- Nov 24, 2026: `reports.khamel.com/` is a dashboard of all pages, newest first, by day or by repo, with kind, repo,
  title, link and date for each page.
- Nov 24, 2026: `bed` = ask the owner everything first, write the handoff, work alone for 1 to 1999 minutes (the owner's
  range: from one minute up to about 33 hours), end
  with a bed report. At 5 AM PT all bed reports of the night become one morning report. Owner decision, same
  night: no #inbox message; the newest morning report is at `/morning/` and at the top of the dashboard. The morning job runs on the Mac, because the publish credential is there only (R-2).
- Nov 25, 2026 (owner): the morning report is one combined analysis, not a list of the bed reports. Each session
  reports only its own work; the morning report thinks across them (one chain under several reports, duplicate work,
  conflicts, facts that do not agree, one list of owner actions), also when projects work on the same thing without
  knowing it.
- Nov 24, 2026, 11:06 PM PT (bed): land all four open PRs (#7, #9, #10, #11). A branch with a push in the last hour
  belongs to its own session; leave it. The reply Worker (#10) does not check the Access token itself: Access
  guards the path (rule 8, no extra security inside the moat).
- Nov 24, 2026: the owner accepted design v2. A browser can hold an old stylesheet; cause and fix are in `INFRA.md`
  (Cache).

Owner decision, Dec 9, 2026: vary report palettes and layouts by subject. Use charts, playable material and editable data where they help the reader. Atlas was an example.

Owner decisions, Dec 9, 2026, 10:53 PM PT: individualize every report (existing ones too, words unchanged); allow
per-report inline scripts for charts, sliders and players; each report keeps one fixed look, and the homepage changes its world every day (10:57 PM PT). Implemented as worlds in
`tokens.css` (DESIGN.md "Worlds").

Owner decisions, Dec 9, 2026, 11:25 PM PT (given in chat, because the reply box lost his reply; see #37), on
https://reports.khamel.com/reports/rethink/: agents write reports as data files rendered by one builder; replies reach
the writing session by forge pulling over an outgoing connection (no tunnel); finished reports leave the homepage 14
days after done (archived, same link, still searchable; open decisions never move).

Owner decisions, Dec 9, 2026, 11:47 PM PT (bed night 2026-12-10): tonight finish the reply fixes (#47 sign-in, #49
push), then rethink step 2 (needs-you homepage, summary required) and step 3 (data-file builder for new reports; old
pages untouched). Keep the daily homepage look. Test the push in parts tonight; the owner's first reply in the morning is
the live test. Simple push shape (11:35 PM PT): forge polls the inbox every 5 s and types the reply into the writing pane.

Owner decisions, Dec 13, 2026, 11:22 PM PT (reply REPORTS-HASM on https://reports.khamel.com/reports/review-reports-2026-12-13/):
(1) every decision must make sense from its card alone, on a phone, without the rest of the page; (2) the publisher
refuses a page whose decision card lacks the required fields; (3) rewrite the decisions still open on the homepage in
the new format; (4) owner-facing pages go to reports.khamel.com only, also when a tool says to publish a claude.ai
artifact. Owner note, same reply: on long reports he cannot tell "Got it, keep going" from "Send" (both send the same
form today; R-47).

Owner decisions, Dec 13, 2026, 11:55 PM PT (reply REPORTS-E8DQ on https://reports.khamel.com/reports/plan-shared-loop/):
build the decision ledger (an answer on the page or in chat closes the card everywhere); a reply whose session is gone
opens an issue in the page's repo; card quality is scored weekly in the morning report. Owner on the scoring: "Don't
select the model. Select 'Use G2K' and select a specific threshold, and we'll select a model." Agents name a G2K
quality threshold, never a model.

Owner decisions, Dec 20, 2026, 2:21 PM PT (chat, "take all recommendations"): the recommended choice on 8 open decision cards: atlas phone-downloads, atlas bed, atlas adcore exception, janitor brief, HA phase 0 rebuild, HA phase 1 bridges, CI-weekly W50 school mail, CI-weekly W50 Janitor CI wait. Recorded with `bin/report-ledger decide`; handed off as https://github.com/Khamel83/atlas/issues/1500, https://github.com/Khamel83/janitor/issues/957, https://github.com/Khamel83/infra/issues/3545 and https://github.com/Khamel83/third-street/issues/94. The HA device-table card stays open (a fact check, not a preference). Read as covering the cards only.

Owner decision, Dec 20, 2026, 2:27 PM PT (chat, "r64- yes on both", on https://reports.khamel.com/reports/needs-you-exit-2026-12-20/): (1) an unanswered decision card takes its recommended answer after 3 days and the ledger records it; money, public exposure, deletes and legal steps never default; (2) owner-only tasks get their own homepage band, and reading items are not decisions. With (1), no card leaves the homepage silently: the 14-day cut ends for open decisions (matches Dec 9: open decisions never move).

Owner decisions, Dec 15, 2026: reports were too thin (little explanation, no charts or diagrams). Every report explains the
mechanism and the reasons (facts alone do not pass); is written for a cold read (background first); every decision gets a
report with the option turned down, the reason and the undo; pictures carry the page; a repeating log or status loop is
not a report. The answer fits one screen and nothing else is capped: length follows the subject. The bar is the page he
called "much better" (11:36 AM PT), https://reports.khamel.com/infra/forge-disk-and-watches-2026-12-15/, now
`template/finished-work.yaml` (R-53). 
Owner decision, Dec 15, 2026, 11:54 AM PT (reports session, "yes to both"): the publisher refuses a new page with no picture,
no background section, or (for a plan or finished work) no decisions section; a stop-hook rule in Infra is the second part
(R-54). The check is in `bin/report-check` (`THIN_FROM` 2026-12-16; kind `morning` exempt; rules in README "The publisher refuses").

Verified state, Dec 15, 2026, 1:16 PM PT: the stop-hook rule is live on forge (Infra #3344). Owner replies to pages
written by Codex sessions went to the wrong pane (Codex's shared daemon carries one stale `HERDR_PANE_ID`); the fix is
Infra #3352, and until it is live a Codex page's reply must be checked with `bin/report-replies`.
