<!-- janitor:begin:todo -->
- Open items are in "Open" below (R-1 to R-8); this block adds none.
<!-- janitor:end:todo -->

## Open

- [ ] R-1 Factory calls `bin/report-from-task` automatically at the end of a task (today a session runs it by hand).
- [ ] R-2 Agents on Homelab and OCI can publish a report or plan directly (the `report` skill is on the Mac only).
- [ ] R-3 Pages from the visual-explainer plugin publish in this design (they do not link `/_/tokens.css`, so
      `bin/report` refuses them).
- [ ] R-5 Slack thread link for every report that answers a voice note.
- [ ] R-8 Bed skill and 5 AM morning report (owner ask, Nov 24, 2026): https://github.com/Khamel83/reports/pull/11,
      merged Nov 25, 2026, 12:12 AM PT (reviewer PASS). Owner decision: no #inbox message; the newest morning report is
      at `/morning/` and on top of the dashboard. A launchd run from main at 12:16 AM PT published
      `/reports/morning-2026-11-25/` (exit 0). The first scheduled run (Nov 25, 5:00 AM PT) started on time but hung 30
      minutes in its first `git pull`: on the Mac's project disk a hard link hung for every program. I stopped it and ran
      the same script by hand; `/morning/` was published 5:54 AM PT. The job now writes git objects without hard links
      and stops after 45 minutes (details in the `bed` skill). Nov 25 (owner): the morning page must think across all bed reports, not list them;
      `bin/report-morning prompt` and `build --analysis` with one G2K request. Open: one scheduled 5 AM run that ends
      with "live:" and has the analysis.
- [ ] R-9 Idea ledger (owner blue-sky ask, Nov 25, 2026): plan at https://reports.khamel.com/reports/idea-ledger/.
      Waits for the owner's answer on the page ("Start stage 1"). Stage 1: publisher lint, `report:thread`, auto-links,
      a bar-chart part; no model calls.
- [ ] R-10 Replies (owner, Nov 25, 2026): each `.card.ask` gets its own answer buttons (done in #20; a small script is allowed, CONTEXT Nov 25);
      the reply goes to the page's repo first (its session reads it with `bin/report-replies`), Factory only when no
      session takes it. Needs a Factory intake change; decide the hand-over rule with Factory.
- [ ] R-6 Look at light mode and at a real phone after design v2 (the owner uses dark mode; tokens only).
## Done

- [x] R-66 · Keep the delivery warning until a worker records evidence for that exact reply. All 20 morning tests passed. See HANDOFF.md for the live check.

- [x] R-65 · [#123](https://github.com/Khamel83/reports/pull/123) deployed. One signed choice reached its service and the updated page passed readback Dec 22. Save the reply reference on this route too.

- [x] R-4 Reply box on each page, with a Worker that sends the reply to the agent: https://github.com/Khamel83/reports/pull/10,
      merged Nov 24, 2026, 11:50 PM PT. Live since 10:50 PM PT; first real reply made one Factory task at 10:55 PM PT.

- [x] R-7 Version the stylesheet link at publish: https://github.com/Khamel83/reports/pull/9. Done in effect: live from the
      branch since Nov 24, 2026, 8:39 PM PT (content commit `fe5ec7f`). Merged Nov 24, 2026, 11:30 PM PT
      with the one-publish-at-a-time lock.

- [x] Design v2, dashboard, `report:kind`, plans as reports: https://github.com/Khamel83/reports/pull/6, live
      Nov 24, 2026, 8:32 PM PT, accepted by the owner.
- [x] Shared agent rule for report links (in Infra, merged).


- [ ] R-40 Release and verify the shared editorial report layouts and interactive comparison starter.
- [x] R-41 Release report worlds (per-report looks, charts, per-report scripts) and verify every kind live at 390 and 1440 px. Implementation merged in https://github.com/Khamel83/reports/pull/41; open: publish, then check one report per kind at both widths. Done: https://github.com/Khamel83/reports/pull/41
- [x] R-11 Replies survive an expired sign-in (page checks sign-in before Send, keeps answers): https://github.com/Khamel83/reports/issues/39. Done: https://github.com/Khamel83/reports/pull/47
- [x] R-42 Replies reach the originating session within seconds by push, without Factory: https://github.com/Khamel83/reports/issues/42 (after #37). Done: https://github.com/Khamel83/reports/pull/49
- [x] R-43 Needs-you homepage: open decision cards at the top of `/` with age and link; `report:summary` required for new pages (owner, Dec 9, 2026, rethink step 2). Done: https://github.com/Khamel83/reports/pull/51
- [x] R-44 Data-file builder: agents write a YAML/JSON report source with typed blocks; one builder renders it (kind picks the world); new reports only (owner, Dec 9, 2026, rethink step 3). Done: https://github.com/Khamel83/reports/pull/52
- [x] R-53 Visual blocks (columns, diagram, choices) and the finished-work template (owner, Dec 15, 2026): https://github.com/Khamel83/reports/pull/77 Done: https://github.com/Khamel83/reports/pull/77
- [x] R-54 Enforce the report standard (owner said yes to both, Dec 15, 2026, 11:54 AM PT). Stop-hook part: https://github.com/Khamel83/infra/pull/3344 (live on forge 12:07 PM PT). Publish-check part: https://github.com/Khamel83/reports/pull/80 (merged 2:16 PM PT). Verified 2:19 PM PT through the real publisher: a thin new page was refused with all three messages and nothing was queued; https://reports.khamel.com/reports/report-standard-2026-12-15/ was delivered (REPORTS-QPW8). Done: https://github.com/Khamel83/reports/pull/80
- [x] R-55 Owner replies reach the Codex session that wrote the page (owner report, Dec 15, 2026, 12:38 PM PT: JANITOR-TZWZ and MAYA-H9F5 went to an Atlas pane, because Codex's shared daemon carries one stale HERDR_PANE_ID). Both replies delivered by hand. Lasting fix: https://github.com/Khamel83/infra/pull/3352 (merged 1:20 PM PT, installed on forge 1:24 PM PT; the publisher records no pane when it cannot tell). Live proof failed at 2:35 PM PT: `janitor/engineering-care` was recorded under the Atlas pane again, because Herdr held the Janitor thread's session id on the daemon's own pane and `herdr-say --whoami` trusted that id. Second fix: https://github.com/Khamel83/infra/pull/3359 (merged 5:45 PM PT after a cancelled check was run again; installed on forge 5:46 PM PT; the title and the session id must not disagree, and an id on the daemon pane proves nothing). Checked read-only against the four live Codex sessions: correct pane for all four. 8 wrong rows in `~/.local/state/report-origins.jsonl` corrected by hand (one-time). Proven Dec 16, 2026, 5:48 AM PT: `herdr-say --whoami`, run inside the live Janitor Codex session, returned its own pane (`w8:p1`), while the daemon pane was still `w6:p7`; the publisher records that output. No full publish from a Codex session was observed after the install. Two more Janitor rows written before the install were corrected by hand at 5:47 AM PT. A publish that cannot tell its pane writes no row, so an older row for the same page stays in force. Not known: why Herdr puts one thread's id on another pane. Done: https://github.com/Khamel83/infra/pull/3359
- [ ] R-56 Report skill text, the weekly CI page and the `recable-status` log page do not meet the new standard: https://github.com/Khamel83/infra/issues/3345. The next weekly CI page (Dec 20, 2026) is refused until its generator adds a background section.
- [ ] R-57 Stop-hook rule covers Claude sessions only: Codex transcripts have no Claude tool rows, so a Codex session that changes something is not held. Also not checked on the Mac, OCI and Homelab.
- [ ] R-58 Weekly score of new pages in the morning report (pictures per page, pages refused), next to the decision-card score (R-52). Pictures and background per new page: built into `bin/report-morning` (a plain count, no model); live after merge and the next 5 AM run. Pages refused: not counted, the publisher keeps no list (still open).
- [ ] R-59 (repo part done in the alarm PR: `bin/report-alarm`; the `chezmoi-update` timer must call it, Infra work) A stuck nightly `chezmoi-update` on forge raises no alarm: it failed from Dec 15, 3:41 AM PT to 12:07 PM PT (a hand-copied hook file) and nobody was told. Belongs to Infra; no Infra issue yet.
- [ ] R-60 Forge journal cap (`/etc/systemd/journald.conf.d/60-size.conf`, 500M) was set by hand on Dec 14, 2026 and is not in Infra's ansible. Belongs to Infra; no Infra issue yet.
- [ ] R-61 Forge main disk grows by old worktrees: 168 GB used on Dec 16, 2026, 5:51 AM PT (alarm line 138 GB). 85 worktrees in `~/code/infra` and `~/code/atlas` (about 16 GB) are clean, their branch is gone from GitHub and their pull request is merged. Attempt: measured and listed, nothing deleted (a worktree can hold ignored files; needs an owner decision). Next check: the owner's answer on https://github.com/Khamel83/infra/issues/3391, then the one-time removal and a weekly job.
- [x] R-62 One alarm path (`bin/report-alarm`, an issue in this repo) for the publisher, the morning job and the reply push. Not covered: the reply Worker (the owner sees its error on the page) and the Infra timers, which must call `bin/report-alarm raise <source> <why>` (R-59). Done: https://github.com/Khamel83/reports/pull/89
- [x] R-63 Retry timer on forge stopped Dec 17, 2026 (monthly budget used up by copies that could never deploy; no alarm). https://github.com/Khamel83/reports/issues/97. Fixed: the budget counts only real deploys and superseded exits 0 (https://github.com/Khamel83/reports/pull/99), 8 deploys per page and an alarm on refusal (https://github.com/Khamel83/infra/pull/3507), 500 a month (owner, Dec 19; https://github.com/Khamel83/infra/pull/3508). Counter reset once Dec 19, 5:14 PM PT (owner). Live on forge 5:14 PM PT: a timer run exited 0. Done: https://github.com/Khamel83/reports/pull/99
- [x] R-64 "Needs you" has no exit but answer or silent 14-day expiry (found Dec 20, 2026, 2:19 PM PT: 10 pages; 7 real decisions with a recommendation, 1 owner-only task, 2 reading items marked as decisions; answers given in chat stay open when the session skips `bin/report-ledger decide`; `float/bed-2026-12-07` expires unanswered Dec 21). Proposed, waits for the owner: (1) each card names a default and a date (3 days); no answer by then = agent takes the recommendation and the ledger records "defaulted"; money, public exposure, deletes and legal steps never default; (2) owner tasks go to an "Only you can do" band and reading items are refused as decision cards; (3) nothing ages off silently (default or a visible stale line). Owner approved (1) and (2) Dec 20, 2026, 2:27 PM PT ("r64- yes on both"); (3) follows from them. Done Dec 20, 2026: homepage bands https://github.com/Khamel83/reports/pull/108 (live 3:27 PM PT); 3-day default https://github.com/Khamel83/reports/pull/119 (merged 6:50 PM PT, live on forge 7:38 PM PT after the report-push restart; 6th attempt after #109, #111, #113, #115, #117); report skill https://github.com/Khamel83/infra/pull/3546 and https://github.com/Khamel83/infra/pull/3550 (deployed 5:28 PM PT).
- [ ] R-45 `bin/report-build` can make bed pages (emit `bed:status` meta) so the bed skill can use the builder (found Dec 10, 2026).
- [x] R-46 Decision standard (review Dec 13, 2026: https://reports.khamel.com/reports/review-reports-2026-12-13/): required fields on every decision card (about, why now, result of each choice, no answer, undo), checked at publish for builder and hand-written pages. Done: https://github.com/Khamel83/reports/pull/61 (merged Dec 13, 11:30 PM PT; live: publisher refuses, tokens.css has .brief, homepage shows About and Recommended). Skill publisher: https://github.com/Khamel83/infra/pull/3269 merged Dec 13, 11:55 PM PT; deployed `~/.agents/skills/report/publish.sh` on forge runs `report-check` before enqueue (checked Dec 17, 2026).
- [ ] R-47 Reply loop shows state. Done: one Send button (https://github.com/Khamel83/reports/pull/62). Done Dec 14, 2026, 5:25 AM PT: a reply no session takes opens an issue in the page's repo and shows in the morning report (owner, Dec 13, 2026, 11:55 PM PT; https://github.com/Khamel83/reports/pull/69, merged and deployed). Still to do: the Got it page echoes the answers; the page marks answered cards; the reply box caps answer controls at 12 over choice cards only.
- [ ] R-48 Decision test set: score the 124 existing decision cards (checker plus a G2K call at a named quality threshold, never a named model: owner, Dec 13, 2026, 11:55 PM PT), rewrite in a worktree, score again; keep rules that raise the score.
- [ ] R-49 Rewrite the decisions still open on the homepage in the card-alone format (owner, Dec 13, 2026). Dec 13, 11:50 PM PT: 16 pages republished; of 27 cards, 22 were already decided or done and now say so, 5 rewritten. Four pages are left; HANDOFF lists them.
- [ ] R-50 Shared agent rule: owner pages go to reports.khamel.com only, also when a tool says to publish a claude.ai artifact (owner, Dec 13, 2026); change in Infra/docs with the dated decision. Source merged: https://github.com/Khamel83/infra/pull/3264 (Dec 13, 11:30 PM PT); live on forge since 11:50 PM PT (one-time fix of https://github.com/Khamel83/infra/issues/3265). Open: Mac, OCI and Homelab not checked.
- [x] R-51 Decision ledger (owner chose "Build the ledger", Dec 13, 2026, 11:55 PM PT): an answer on the page or in chat closes its card on the homepage and in the morning report. Done: https://github.com/Khamel83/reports/pull/69 (merged Dec 14, 5:25 AM PT, deployed: report-push restarted; the two G2K free-tiers answers recorded and the page left Needs you) and the skill step https://github.com/Khamel83/infra/pull/3272 (merged Dec 14, 12:12 AM PT).
- [x] R-52 Weekly decision-card score in the morning report (owner, Dec 13, 2026, 11:55 PM PT): one G2K request a week at quality `high` (G2K picks the model), cards of the last 7 days, shows count scored, count failing card-alone, worst three. Done: https://github.com/Khamel83/reports/pull/71, https://github.com/Khamel83/infra/pull/3274 and https://github.com/Khamel83/infra/pull/3278 (all merged). First score: 2026-W51, Dec 14, 5:30 AM PT, on https://reports.khamel.com/morning/ (22 cards).

## Stack fit

- [ ] Stack fit: Notify the owner (non-critical) — bin/report-from-task:10 uses another tool; estate default is Drop ([drop-slack skill](https://github.com/Khamel83/infra/blob/main/skills/drop-slack/SKILL.md) for authorized Slack threads) (https://github.com/Khamel83/infra/blob/main/docs/reference/USING_SHARED_SERVICES.md). Switch, or record why in CONTEXT.md with `stack-exception: drop`. <!-- janitor:stack-fit:drop -->
