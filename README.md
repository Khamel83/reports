# reports

One standard for every report an AI agent (Claude Code, Codex, Grok, OpenCode, anything) sends its owner.
Public on purpose: this repo holds the rules, the look and the tools. It holds **no reports and no secrets**.

## The standard

- **Scope:** publish requested reports and durable handoffs, such as results, plans, research, reviews, comparisons,
  and status pages. Casual chat stays in chat unless the owner asks for a page. Give the owner the full `https://` link. Never give a relative path such as `docs/plan.md`: it does
  not say which repo it is in and it does not open on a phone.
- **URL:** `https://<host>/<repo>/<slug>/` — `<repo>` is the project that produced it, `<slug>` is short and readable
  (`desk-a-vs-desk-b`); use a ticket or date when no good name exists.
- **File:** one self-contained `index.html` per report at `<repo>/<slug>/index.html`. No external scripts or images.
- **Look:** link `/_/tokens.css` (from `tokens.css` here) and select a starter by subject: a brief, research notes, or an editable comparison. See `DESIGN.md` and `template/`.
  The publisher adds that link in `<head>` when the page has none, and adds `?v=<checksum>` to it in every page, because browsers keep the stylesheet for hours.
- **Metadata:** the `<meta name="report:*">` tags in the template: `kind` (one lowercase word: `report`, `plan`,
  `research`, `review`, `status`, `handoff`), `repo`, `ticket`, `created`.
- **Dashboard:** `https://<host>/` lists every page, newest first, by day; `/_/by-repo/` lists them by repo. Each row
  shows kind, repo, title, summary, links and the time of its last change. Queued pages retain their original request date in Pacific time; older pages retain their existing date rule.
  `bin/report-index` writes both pages at each publish.
- **Honesty:** mark anything you did not verify. Say what you could not find.
- **Access:** the host must be behind an access gate. Reports hold personal facts.

Any model can write a plain HTML file, so any model can follow this. No model-specific format is used.

## What every report holds

Owner decisions, Dec 15, 2026: explain the mechanism and the reasons (facts alone do not pass); write for a cold read
(background first; the owner did not watch the session); every decision gets a report with the option turned down, the
reason and the undo; pictures carry the page (charts, diagrams); a repeating log or status loop is not a report. The
answer fits one screen; below that there is no length limit. The bar is
`template/finished-work.yaml` (the accepted page, as a builder source). Blocks `columns` (vertical bars), `diagram`
(boxes and arrows, one or two panels), `choices` (decisions made) and `side` (picture beside text) build it:
`bin/report-build template/finished-work.yaml -o page.html`. The detail is in `DESIGN.md`. A new page with no picture, no background or no decisions is refused ("The publisher refuses").

## Decisions

Owner decision, Dec 13, 2026: every decision must make sense from its card alone, on a phone, without the rest of
the page, and the publisher refuses a page whose decision card lacks the required fields. A decision card is a
`.card.ask` with `data-choices`. It holds the full question as its `h3` (with what it is about) and a
`<dl class="brief">` with: **About**, **Why now**, one result for **each choice** (the `dt` is the exact choice
label), **Recommended** (a choice and why), **No answer** (what happens if the owner does not answer) and **Undo**.
Each field has at least 3 words; "unknown", "tbd" and "n/a" are not answers: find the fact before you ask. At most 12
decision cards on a page. The exact markup is in `bin/report-check`; `bin/report-build` writes it from a `decision`
block. `bin/report enqueue` and `publish` run the check on the submitted file before they save a snapshot: a refused
page is not queued, the command exits 1 and names each card and missing field. Cards without `data-choices` (bed
items, morning cards) are notices and are not checked. The homepage "Needs you" list shows each card's question,
About line and recommendation.

## The publisher refuses

Owner decision (Omar), Dec 15, 2026, 11:54 AM PT, in the reports session: "yes to both" to "The publisher refuses a new
page with no picture, no background section, or (for a plan or finished work) no decisions section". Why: pages were
thin (19 of 224 had any chart) and advice in the rules did not work. `bin/report-check` runs at `enqueue` and
`publish` and refuses the page; `bin/report-build` runs the same function and stops the build.

1. **Picture.** One of: an `<svg>` inside `<figure class="chart">` or with `role="img"`, or an element with class
   `bars`, `split`, `flow` or `timeline`. Builder blocks: `columns`, `bars`, `split`, `line`, `diagram`, `flow`,
   `timeline`. Steps, tables and stat tiles do not count.
2. **Background.** `<section data-part="background">` with 40 words or more: what the thing is and why this happened,
   for a reader who did not watch the session. Builder: `part: background` on the section.
3. **Decisions**, only for kinds `plan`, `done`, `report`, `bed`, `review`, `decision` (a page with no kind is `report`). One of: (a) `<section data-part="decisions">`
   that holds a `<div class="card choice">` (builder block `choices`) or a decision card; (b) any decision card on
   the page; (c) `<meta name="report:decisions" content="none: reason of 3 or more words">` (builder top-level
   `decisions: "none: <reason>"`). Builder: `part: decisions` on the section.

Applies to a new page: `report:created` is 2026-12-16 or later, or missing, or not a full real date (`YYYY-MM-DD`, with or without a time). A page with no `report:kind` is kind `report`. The builder always applies it. A date-time must be valid in full (time and offset too). A picture is an `<svg>` (in `figure.chart` or with `role="img"`) with at least one drawn shape (`rect`, `circle`, `ellipse`, `line`, `polyline`, `polygon`, `path`), or a `bars`, `split`, `flow` or `timeline` element with at least two items (`li`, `i`, `div`, `section`, `article`) and at least one word of text. This is a structural minimum; the check cannot judge whether a chart is a good one. A choices card counts only inside a decisions section and when the card itself holds 10 or more words, and only a real decision card (the card check's own selection) counts as a decision card.
Kind `morning` is exempt (`EXEMPT_KINDS`). Way back: in `bin/report-check`, set `THIN_ON = False`.
That one switch turns the three rules off in the publisher and in the builder, for every page (dated, undated, any kind);
the decision-card check stays on. `THIN_FROM` only moves the start day for dated pages and is not the way back.
Record the change in CONTEXT.md.

A slug with a receipt in state `delivered` whose `delivered_at` is before the start day (LA date) still republishes without these rules; the request time is not used (`published_before` in `bin/report-queue`), so a job that updates one old page keeps working until its owner changes it. Kind `report` needs decisions too: finished work uses it.

## Decision ledger

Homepage bands (owner, Dec 20, 2026, R-64): **Needs you** shows only decision cards (`data-choices`) from the last 14 days; **Only you can do** shows tasks and reading (`.card task`, or `.card ask` without choices) from the same days; **Stale** folds every open item older than 14 days into one line, so nothing leaves the homepage silently. A task closes with `bin/report-ledger decide <repo> <slug> "<title>" done`.

Defaults (owner, Dec 20, 2026, 2:27 PM PT, R-64): a decision card marked `data-default="allowed"` (builder:
`default: allowed`) takes its recommended choice when the owner has not answered or replied for 3 days after the page
changed. The recommended choice must be the first of `data-choices`. The homepage shows "No answer by <date>: takes
<choice>". Once an hour `bin/report-push` writes a `default` row to the ledger (the card closes). The page's age is its
`report:delivery-created` tag, and the last check reads the page once under the ledger's lock, so the sha, age, card
and choice all come from the same bytes; a page without the tag never defaults. The row keeps that tag, and a default
closes the card only while the page still has it. A publish with a new tag opens the card again and starts its 3 days
again. Restoring old page bytes (for example by reset or fast-forward) can restore an old tag: an old default can
close the card again, or the restored card can be immediately due. An identical republish that keeps the tag does
not restart the wait. No default is taken in a poll whose inbox read failed. It makes no GitHub request: the
homepage shows the date a card will default, and the morning report lists each default so the owner can overrule
it. A card without the mark never defaults, so older pages are not affected. Money, public exposure, deletes and legal
steps never default: a card that names such a subject anywhere in its text never defaults, and `bin/report-check`
refuses it when it asks to (the word list is a net, not a proof). The recommended choice must be exactly the first choice, in bold.  Way back: drop the mark (`default: never`), or set `DEFAULT_DAYS` very high in `bin/report-index`.

Owner decisions, Dec 13, 2026, 11:55 PM PT: an answer closes its card everywhere, and a reply whose session is gone
opens an issue in the page's repo. `bin/report-ledger` keeps one JSON line per answer on forge
(`~/.local/state/report-decisions.jsonl`), keyed by page and card question, with a hash of the card's text. An answer closes the card only while the card text
stays the same: a card asked again with new text opens again, and a restyle does not. Only an answer with a choice is
recorded; a note alone leaves the card open. `bin/report-push` writes each page reply's
card answers when the reply arrives, and a "lost" row plus a GitHub issue in the page's repo when no pane takes it
within 10 minutes (the issue holds the reply text and the delivery error only for a private repo; a bare "Got it, keep going" gets no issue and no row). **When the owner answers a card in chat**,
the session records it: `bin/report-ledger decide <repo> <slug> "<part of the question>" "<answer>"`, and its repo's
CONTEXT.md as usual. `bin/report-ledger list <repo> <slug>` shows each card and its answer. At each publish (any page, and the 5 AM morning report)
`bin/report-index` merges the ledger into the content tree (`_/decisions.jsonl`), leaves answered cards off "Needs
you", and `bin/report-morning` (5 AM PT on forge) drops answered asks and lists lost replies. GitHub cost: three requests per try (App token, repo visibility, issue), at most 12 tries 15
minutes apart for one lost reply; none otherwise.

When a worker later verifies a missed reply, run
`bin/report-ledger handled <repo> <slug> <reply-ref> "<evidence>"` with the delivery reference
from the lost row. Cite the verified result. The morning report checks the exact page and
reply reference. A repeated command is safe. The ledger keeps the original warning and the
answer. A saved choice alone does not prove that anyone acted on it. Revert R-66 to restore
the previous warning list.

## Publish

```sh
bin/report publish <repo> <slug> <file.html>
```

It copies the file into the content tree, commits it to the **private** content repo, and deploys the whole tree to
Cloudflare Pages with [Pagecast](https://github.com/Amal-David/pagecast)'s `pages deploy` (MIT, telemetry off).
The publisher saves a private snapshot before it needs credentials or a content checkout. It then attempts delivery.
A nonzero exit means delivery is not confirmed. The snapshot keeps the same URL for retry. After deploy, the publisher
reads the protected report and both dashboards. It compares the report with the deployed artifact, allowing only the recognized Cloudflare beacon insertion. It checks
the exact report row in each dashboard, including its title, summary, artifact link and request date. The delivery receipt records the content commit and verified artifact digest.
A read failure leaves the item pending. The deploy checkpoint makes later retries read only; they do not redeploy.

```sh
bin/report enqueue <repo> <slug> <file.html> [--id <32-hex-id>] # local only
bin/report pending                          # one JSON object per pending item
bin/report status <id>                      # JSON: pending, delivered, or superseded
bin/report lookup <repo> <slug>              # newest operations first
bin/report retry <id>                       # deploy the saved snapshot
```

The private spool defaults to `${XDG_STATE_HOME:-$HOME/.local/state}/reports`; `REPORTS_SPOOL_DIR` overrides it.
An external scheduler can retry pending IDs. The commands do not schedule a retry by themselves. Reuse the same ID
for retries. Supply a caller-generated ID before enqueue so the caller can recover after a lost response. Reuse the ID
only with the same repo, slug and content. `lookup` also finds prior operations. Enqueue a new snapshot only for a new version.
Origin availability is a precondition for a new deploy: the publisher must check canonical content first.
A failed backup push is recorded when the subsequent origin check succeeds.
The queue lock orders operations on one publisher host. Separate hosts do not share this lock. Current-content guards
reject older requests when they see a newer published version, but concurrent deploys on separate hosts can still race.
Use one publisher for strict ordering.
A copy retired as `superseded` (a newer copy is delivered or queued) ends with exit 0 and no alarm.
`REPORTS_DEPLOY_GATE`, when set, is a command (words split on spaces) that runs with the receipt ID just before each provider deploy; a
non-zero exit stops the run with that code and keeps the page queued. The retry timer uses it for its budget, so
readbacks and superseded copies cost no budget (reports#97). A lightweight handoff uses `template/handoff.html`: set `<title>`, `report:kind` to `handoff`, and
`report:summary` to the short conclusion. Add `report:artifact` with an HTTPS URL when an original artifact exists.
Put the answer, owner actions, and next checkpoint in the page. Use the same enqueue and delivery commands as a full report.

Settings come from the environment, never from this repo:

| Variable | Meaning |
|---|---|
| `REPORTS_CONTENT_DIR` | Local clone of the private content repo |
| `REPORTS_PROJECT` | Cloudflare Pages project name |
| `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` | Pages-edit token; not needed for checkpoint readback |
| `REPORTS_READ_CLIENT_ID`, `REPORTS_READ_CLIENT_SECRET` | Read-only access identity; passed as headers to the configured host |
| `REPORTS_READ_HOST` | Exact HTTPS hostname allowed for readback; defaults to `reports.khamel.com` |
| `REPORTS_READ_HEADER_NAME`, `REPORTS_READ_HEADER_VALUE`, `REPORTS_READ_HEADER2_NAME`, `REPORTS_READ_HEADER2_VALUE` | Optional alternative read headers supplied by the private caller |
| `REPORTS_READ_COMMAND` | Optional executable with the same host and redirect restrictions; receives one URL and returns bytes |

## Bed reports and the morning report

The `bed` skill (on the owner's Mac) is for work that runs while the owner sleeps. The session asks all its
questions first, then works alone and publishes a bed report at `<repo>/bed-<date>/` (or `<repo>/bed-<date>-<topic>/`
for a second one in the same repo that night), where `<date>` is the date of the next 5 AM. A bed report has `report:kind` `bed`, a `<meta name="bed:status">` of `done`, `working` or
`blocked`, a `.lede`, `.stats` and one `.card.ask` for each thing the owner must do.

At 5:00 AM PT the morning job makes one page, `reports/morning-<date>/`, that thinks across all bed reports of that
date. Each bed report sees only its own project; the morning report finds what they do not see: one chain of causes
under several reports, two sessions that did the same work, a change in one project that affects another, facts that
do not agree, and one merged list of owner actions. `bin/report-morning prompt <content-dir> <date>` prints the full
text of every bed report with those instructions. The job sends it as one tool-free request through G2K
(`g2k-review`) and gives the answer to `bin/report-morning build <content-dir> <date> <out.html> --analysis <file>`,
which keeps only a small set of tags, the stylesheet's classes and safe links, and adds one card for each project.
If the model call fails, the page still goes out with a note and the project cards. `bin/report-index` copies the newest morning report to `/morning/` and puts a
link to it at the top of the dashboard. No bed reports: no page. The morning page is a snapshot at 5 AM. A session still working then is in it with
status `working` (each session publishes its first bed report when it starts), and its card links to the live bed
report; changes after 5 AM show only there. A session that starts after 5 AM has the next day's date, so it is in the
next morning report.

## Reply

Every report page ends with a reply box (the dashboard pages, `/` and `/_/`, have none): a text field, one button for each answer in
`<meta name="report:choices" content="A|B">` (optional, at most 6), and **Send**. It is a plain form with no
script. Each decision card (`.card.ask`) gets its own answer: one pick for each choice in its `data-choices` and a note
field. These fields belong to the same form (HTML `form` attribute), so one **Send** sends all answers. A page with decision cards has one button, **Send N answers**; a page without them has **Got it, keep going** (you read it) and **Send** (sends your text). Owner note, Dec 13, 2026: two buttons that both sent the answers were confusing. The Worker
keeps them as `answers` (question, choice, note) and also writes them into `text` under "Decisions:". `bin/report` adds the box to every report page at each publish (`bin/report-reply-box`).

The form posts to `/_/reply`. The reply Worker (`worker/reply.js`) saves the reply as one JSON item
(`schema` `reports.reply.v1`, `reply_id`, `repo`, `slug`, `page_url`, `ticket`, `title`, `choice`, `text`, `sent_at`,
`sender`) in the owner's inbox with client name `reports`, then shows a "sent" page (its link carries an HMAC of the inbox receipt, so only a saved reply shows "Reply sent"). `reply_id` is a hash of page,
choice and text. **Read replies:** `bin/report-replies [<repo> [<slug>]]` prints every reply to your pages from the inbox. The session that wrote a page reads its replies here. **Push:** `bin/report-push` (forge user service `report-push.service`, unit in Infra) checks the inbox every 5 s and types each new reply into the Herdr pane that last published the page (Infra's `publish.sh` records it from `HERDR_PANE_ID`, Infra #3176). It runs all the time: one inbox request every 5 s (about 518,000 a month, own inbox API, no paid provider). When `herdr agent prompt` fails (pane gone, or `agent_blocked`), it tries again for 10 minutes; then the reply stays in the inbox for `bin/report-replies`. It needs `REPORTS_DROP_API` (the inbox read API; the value is in the `report` skill) and `bin/report-replies` runs on demand only, with a cached cursor. An exact opt-in file at `~/.local/state/report-handlers/<repo>/<slug>/enabled` routes a valid named decision reply to that service instead of a session. It requires the Reports reply schema, exact repo and slug, matching canonical page URL, nonempty sender/reply ID/Drop ID, and at least one answer with a question and named choice. The private `reply-<sha256-of-drop-id>.json` file is written atomically in the same directory with mode `0600`; repeated delivery of the same Drop item does not overwrite it. The receiver path comes from the local handler tree, not reply text. Replies that fail validation or cannot be persisted use the normal session and lost-issue fallback. Factory's inbox intake (in the Factory repo, not here) keys its tasks on that hash, so it opens one task for each reply and the same reply sent twice counts once. This is permanent: the same choice and text sent to the same page later (also after a republish) opens no second task; change the text to send it again. When the
inbox does not confirm it, the page says "Not confirmed" and shows the text again. The host's access gate covers
`/_/reply` too; the Worker refuses a post without the gate's identity header or from another site. Deploy: `bin/reply-deploy` (settings in its header, from the environment; it needs its own token with Workers Scripts and Workers Routes write, not the Pages-edit token).

## Rules for this repo

Never commit a token, a key, a report, a vault path, a stored credential's name, or a private hostname/ID (tailnet or
provider-default addresses). CI fails a commit that does (`scripts/check.sh`); environment variable names such as
`CLOUDFLARE_API_TOKEN` are the interface and stay.
