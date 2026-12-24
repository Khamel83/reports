# Handoff

## R-66 · Dec 23, 2026 PT

The morning page asked for two replies again after a session later handled them.
The ledger can record evidence for each recovered delivery. After merge, check the
installed reader with the two original references and verify the new morning output.
Keep the original rows. Do not resend the messages or change any answer.

## R-65 · Dec 22, 2026

The registered service received one signed decision at 11:26 PM PT and published its result.
The initial delivery missed the reference lookup. Repaired that local mapping once from
the original reply. A regression test reproduced the missing entry and passed after adding
the normal reference writer. All 25 report-push tests passed. After review restart the
Forge worker and verify registration on a saved reply in isolation. Never resend a decision.

## R-64 defaults live 2026-12-20 (7:38 PM PT)
Done: homepage bands (#108), 3-day default (#119, merged 6:50 PM PT; report-push restarted 7:38 PM PT on 62118da, journal clean), skill text (Infra #3546, #3550). report-push takes defaults hourly, only after a good inbox read, with 0 GitHub requests. Issues #110, #112, #114, #116, #118 closed. In flight: none. Next check: no card is 3 days old under the new mark yet, so `journalctl --user -u report-push --since today | grep -c defaulted` stays 0 until the first default is due.
Recheck: `bin/report-ledger list <repo> <slug>`; `grep -c 'source.*default' ~/.local/state/report-decisions.jsonl`.
## Needs you cleanup 2026-12-20 (2:18 to about 2:30 PM PT)
Owner asked what "needs me" means. Answer: a decision card from the last 14 days with no reply and no ledger answer; it leaves only on an answer or a silent 14-day expiry (R-64). Owner took all recommendations: 8 cards answered (ledger, 4 handoff issues; see CONTEXT.md); the device-table card was reopened. 2:27 PM PT: owner said yes to both R-64 rule changes; build in progress. Left on Needs you: one owner-only task, infra bed morning sheet, float bed (expires Dec 21), HA device table. The homepage drops the answered cards at the next publish.
Recheck: `bin/report-ledger list infra ci-weekly-2026-w50`; `grep -c 'card ask' ~/code/reports-content/index.html` after the next publish.
## Retry timer fix 2026-12-19 (4:34 to about 5:30 PM PT)
Owner asked why publishing is not reliable. Answer: 233 of 264 pages since Dec 9 went live on the first try; most others
need a later readback, which the retry timer does. The timer's monthly budget (100) was used up by Dec 17 by copies that
could never deploy (fixed Dec 18 by #88 and #93), so retries stopped with no alarm (#97). Live on forge 5:14 PM PT:
#99 (budget counts only real deploys; superseded exits 0) and Infra #3507 (8 deploys a page; alarm on refusal). Counter
reset once (owner). Owner set the cap to 500: Infra #3508 (deploy: `systemctl --user start chezmoi-update.service`).
Recheck: `journalctl --user -u reports-retry -n 5`, `cat ~/.local/state/reports/retry-budget.json`, `bin/report pending`.
## Alarm path 2026-12-18
`bin/report-alarm raise <publisher|morning|reply-push> <why>` opens one issue "Alarm: <source> is failing" in this repo (public: plain reason only; cooldown, no duplicate while one is open). Called by `bin/report` (3 failures in 2 hours), `bin/report-morning` (lock failures) and `bin/report-push` (120 polls in a row). Not live until the PR merges and forge pulls it. Recheck: `gh issue list -R Khamel83/reports --search "Alarm:"`. Way back: set `REPORT_ALARM=off`.

## Report standard and enforcement 2026-12-15 (2:20 PM PT)
Owner, Dec 15: reports were thin (19 of 224 pages had any chart). He accepted
https://reports.khamel.com/infra/forge-disk-and-watches-2026-12-15/ as the bar and said yes to two rules (CONTEXT.md).
Summary page for the owner: https://reports.khamel.com/reports/report-standard-2026-12-15/.
- Done: builder blocks `columns`, `diagram`, `choices`, `side` and `template/finished-work.yaml` (#77).
- Done: stop hook holds a "done" session that changed something and gave no report link (Infra #3344, live on forge).
- Done: the publisher refuses a thin new page (#80, merged 2:16 PM PT). Verified at 2:19 PM PT through `publish.sh`:
  a thin page was refused and not queued; the summary page was delivered. Way back: `THIN_ON = False` in `bin/report-check`.
- Done: replies to Codex-written pages (R-55; Infra #3352, then #3359, installed on forge Dec 15, 5:46 PM PT). Proven
  Dec 16, 5:48 AM PT: the pane lookup, run inside the live Janitor Codex session, returned its own pane.
- Open: R-56 to R-61 in TODO.md. The forge nightly `chezmoi-update` was stuck twice today on a
  hand-copied hook file (R-59); do not copy `~/.claude/hooks/closing-block.py` by hand.
Recheck: `python3 bin/report-check <page.html>`; `tail -3 ~/.local/state/report-origins.jsonl`;
`systemctl --user show chezmoi-update.service -p Result`; `journalctl --user -u report-push -n 5`.

## Morning report off the Mac 2026-12-14 (12:01 AM PT)
Owner: "Let's get whatever we can off the Mac. It should be running on Forge like everything else." The morning
report now runs on forge (`bed-morning.timer`, 5:00 AM PT; Infra #3274, timer live before merge). Mac launchd unload:
Infra host-step #3275. Other Mac jobs: sorted on Infra #3018 (comment Dec 14); live list asked in host-step #3276.
First forge run: Dec 14, 5:00 to 5:02 AM PT, exit 0, published https://reports.khamel.com/morning/ (4 bed pages; it
showed "0 things need you" because main cannot read the new cards until #69 merges). Infra #3274 merged.
#69 (ledger), #71 (weekly card score) and Infra #3278 merged and deployed 5:25 to 5:27 AM PT. Morning page rebuilt
5:30 AM PT: "3 things need you" and the W51 card score. Recheck: `journalctl --user -u bed-morning -n 30`, then open https://reports.khamel.com/morning/.

## Shared loop plan 2026-12-13 (11:53 PM PT; answered 11:55 PM PT)
Published https://reports.khamel.com/reports/plan-shared-loop/. Omar answered all three (CONTEXT.md, REPORTS-E8DQ):
build the ledger (R-51), lost replies open an issue in the page's repo (R-47), weekly card score through G2K at a
named threshold (R-52). Built: ledger and lost-reply issues in https://github.com/Khamel83/reports/pull/69, skill
step in https://github.com/Khamel83/infra/pull/3272. Found: the skill publisher skipped the card check (fix: Infra
#3269, open). Forge chezmoi update reconciled one-time at 11:50 PM PT, so Infra #3264 is live on forge (Infra #3265,
lasting fix open). #69 and #71 merged and deployed Dec 14, 5:25 to 5:27 AM PT (see the section above).

## Review 2026-12-13 (10:56 PM to about 11:45 PM PT)
Done and live: review https://reports.khamel.com/reports/review-reports-2026-12-13/; owner answered all four
(CONTEXT). Card-alone check and builder (#61), one Send button (#62), 16 old pages republished with closed or
rewritten cards (R-49). Skill and rule text (Infra #3264): deployed on forge at 11:50 PM PT, after a one-time fix of the
stuck chezmoi update (Infra #3265; lasting fix open). Mac, OCI and Homelab not checked.
Replies to the 16 republished pages now push to pane wD:p1 (this session). If that pane is gone, each repo's session
reads them with `bin/report-replies <repo> <slug>`. Open rewritten cards: janitor/bed-2026-12-05, infra/ci-weekly-2026-w50 (2),
g2k/free-tiers (2; answered and closed Dec 14 by the ledger, R-51). Left as they were: infra/downie-discovery (its records disagree), infra/delete-list-owner-talk and
infra/recable-day-checklist (the infra storage session owns them), float/bed-2026-12-07 (owner to-dos, still valid). Next: R-47 rest, R-48 test set (R-51 done Dec 14). Recheck: homepage "Needs you" listed 7 pages on Dec 13; g2k/free-tiers left it on Dec 14, so expect 6 unless a new page came in.

## Bed night 2026-12-10 (Dec 9, 11:47 PM to Dec 10, about 12:30 AM PT)

Done and live: sign-in check before Send (#47; Worker version c821f1f0 deployed, every page has the new box);
reply push (#49 + Infra #3176): `report-push.service` on forge polls the inbox every 5 s and types each reply into
the pane recorded at publish (`~/.local/state/report-origins.jsonl`); a test delivery to pane wD:p1 arrived.
Needs-you homepage (#51, live: 25 pages). Report builder (#52) and skill text (Infra #3177).
Not verified: a real owner reply through the push (owner tests in the morning); the reply Worker's new page text
(the verifier token is not allowed on `/_/reply`).
Recheck: `systemctl --user status report-push.service`, `journalctl --user -u report-push -n 20`,
`tail -3 ~/.local/state/report-origins.jsonl`. Way back for the push: `systemctl --user disable --now report-push.service`
(replies then wait in the inbox for `bin/report-replies`).

## Done and live

- Design v2 (#6): dark first, full-width bands, parts in `DESIGN.md`. Accepted live on Nov 24, 2026.
- Dashboard (#6): `/` by day, `/_/by-repo/` by repo. `bin/report` runs `bin/report-index` at each publish.
- The five pages published before design v2 have the hero + section layout and a `report:kind` tag; words unchanged.
- Stylesheet version and one-publish-at-a-time lock (#9): merged Nov 24, 2026, 11:30 PM PT after the reviewer's PASS.
  `bin/report` stamps `?v=<checksum>` on the stylesheet link in every page.
- Janitor docs (#7): merged 11:19 PM PT after the reviewer's PASS.
- Reply box (#10): merged 11:50 PM PT. Bed skill and morning report (#11): merged Nov 25, 12:12 AM PT; it also fixed
  main CI, red since #10 (the reply Worker's stalled-inbox test ended early on Node 22). Main CI passed on the #11
  merge commit `f2af4c9`: https://github.com/Khamel83/reports/actions/runs/45574338718.
- Rule "owner-readable output, plans included, goes out as a report link": README and the publishing skill.

## Delivery contract source checkpoint — Dec 9, 2026

The delivery branch adds a private snapshot queue, replay, and live readback receipts. A receipt requires matching
report content and the matching row on both protected index pages. The reader permits only the known edge beacon insertion. Deployment checkpoints prevent repeated deploys on read failure.
Source tests: `python3 -m unittest discover -s tests -p test_report_publish.py`. Cross-host deploys can race; use one
publisher for strict ordering. Integration and a scheduled retry remain in flight in Infra issue #34:
https://github.com/Khamel83/infra/issues/34. The new source is not deployed by this branch. Next: merge the source,
install the publisher and retry caller on the declared host, and verify a real delivery and retry end to end.
Worktree: `.worktrees/delivery`; preserve it until integration is complete.

## In flight

- Bed night Nov 24 to 25: all four PRs (#7, #9, #10, #11) merged. Report: https://reports.khamel.com/reports/bed-2026-11-25/.
- Bed (R-8): the Mac parts (the `bed` skill, its morning job at 5:00 AM PT, the log and the macOS disk-access note)
  are installed on the Mac and described in the skill, not here. The reports checkout on the Mac is on `main`; keep
  it there, because the job and every publish run from it. The Nov 25 5:00 AM PT run hung (a hard link hung on the
  Mac's project disk, for every program); I stopped it and published `/morning/` by hand at 5:54 AM PT. The job now
  avoids hard links and stops after 45 minutes. The owner must restart the Mac (or reconnect the disk) to clear the
  hang; the report asks him. Nov 25: owner asked for a combined analysis, not a list; the job now sends all bed
  reports to G2K (`bin/report-morning prompt`, then `build --analysis`); a launchd test call to G2K worked. The Nov 25
  page was written by hand in that form. Next check: the Nov 26 5:00 AM PT run (log has "analysis:" and ends with
  "live:", not "TIMEOUT").

- R-4 reply box (#10). **Live and verified:** Worker `reports-reply` has its inbox secret since Nov 24,
  2026, 10:50 PM PT (deployed from this branch), after the Factory intake change for `reports` items and the Dispatch
  exclusion were deployed. Nov 24, 10:52 PM PT the owner pressed "Works" on `/reports/r4-reply-box/`; Factory made one
  task with the page link, choice and text, at 10:55 PM PT. Way back: delete the Worker's inbox secret
  (binding name in `bin/reply-deploy`); every reply then answers "Not confirmed".
  Known effect: the first R-4 publish put the box in a "report" commit, so five older pages show Nov 24 10:00 PM PT
  on the dashboard (same day). `bin/report` now adds the box in the "restyle" commit.

- R-9 idea ledger plan (Nov 25, 2026, about 7 PM PT): https://reports.khamel.com/reports/idea-ledger/. Plan only, no code.
  It waits for the owner's button reply on the page (goes to Factory as a task). Records: PR #18.
  Worktree note: `.worktrees/bed` is now on branch `idea-ledger-plan`; the old local branch `bed-synthesis` (PR #15,
  closed) is still there. Cleanup after #18 merges: `git -C .worktrees/bed checkout --detach origin/main` and delete
  both local branches.

- Nov 25, 2026, about 8 PM PT (idea-ledger session):
  - Done: plan https://reports.khamel.com/reports/idea-ledger/ (owner decisions in CONTEXT). #20 (answer buttons on
    each decision card) merged after the reviewer's PASS. Factory made DO-905 from the owner's reply 9 minutes after it
    was sent; a comment there says this session handled it.
  - Nov 26, 2026 (reply fix session): #19 merged (`bin/report-replies`, tested on the live inbox: 3 replies read).
    The owner deployed the reply Worker from main with `bin/reply-deploy` (version 0ba1c6b5, secret kept); it now
    keeps decision-card picks. Next check: a reply with a pick on `g2k/gateway-research-review` shows in
    `bin/report-replies g2k gateway-research-review`. Open: a pick still needs the Send button (#21 item 1).
  - Worktree `.worktrees/bed` is detached at origin/main plus this records branch; local branches `report-replies`,
    `ask-buttons`, `idea-ledger-plan`, `bed-synthesis` can be deleted.

## Recheck

- Look: serve the content repo locally (`python3 -m http.server` in a copy that has `_/tokens.css`), open a page in
  headless Chrome with `--force-dark-mode` at 1440 px and in a 390 px iframe.
- Live: the host needs the owner's Google login; `curl -s -o /dev/null -w "%{http_code}" https://reports.khamel.com/`
  gives 302 without it. In the owner's browser, each page must link `/_/tokens.css?v=<checksum>`.
- A design change must be tested in a browser that already has the old stylesheet, or by the `?v=` value in the page.

Open work is in `TODO.md`.

## November 25 session status

The combined morning analysis change merged; the earlier proposal was closed as superseded. A source merge does not by itself prove a scheduled report ran.

GitHub readback November 25: [#15](https://github.com/Khamel83/reports/pull/15): closed; [#16](https://github.com/Khamel83/reports/pull/16): merged. Recheck before action.

Shared design revision: brief, research and interactive decision templates checked at 390 and 1440 px. The next release check is the reviewed merge, then shared stylesheet publication.

## Report worlds (Dec 9, 2026, 10:53 PM PT)

Each report page gets one of seven worlds from its `report:kind`, with a slug-based hue turn (DESIGN.md "Worlds").
No published HTML changes: `tokens.css` reads the meta tags with `:has()`. Each report keeps its world; the dashboard wears a new world each day (owner, Dec 9, 10:57 PM PT).
Reports may now carry their own inline style and script; start from `template/interactive.html`.
Release: merge the PR, then any publish copies `tokens.css` and `fonts/` to `/_/` and restamps every page.
Recheck: open one report per kind at 390 and 1440 px in dark and light; `python3 scripts/build-worlds.py --check`.

## Report worlds live (Dec 9, 2026, 11:16 PM PT)

Released: #41 merged (84cbc44); release report delivered at https://reports.khamel.com/reports/report-worlds/
(commit 70aae7d in the content repo). Live readback through the verifier: `/_/tokens.css` has `@layer worlds`,
`/_/fonts/*.woff2` served, the dashboard carries the daily world script (Dec 9 = dawn), every page stamped
`?v=2717215307`. The first live check failed while the CDN still served the old page; `bin/report` now rechecks up to
6 times, 15 s apart. Next: #42 (push replies to the originating session) after #37.
