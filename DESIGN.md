# Design

Every report has its own look. `tokens.css` holds a shared base and seven **worlds**; the page's `report:kind`
tag picks its world, and the last character of its slug turns the world's colour, so two reports of the same
kind still differ. A report keeps its world for good. The dashboard (`/`, `/_/by-repo/`) is the exception: a small script in
`bin/report-index` picks a new world each day (LA date), so the homepage changes daily; with scripts off it keeps
the base look.
Each report may add its own inline `<style>` and `<script>` for charts, sliders, players and editable numbers.
No external scripts, fonts or images: the worlds' fonts are self-hosted at `/_/fonts/`.

Choose the layout that fits the content. A short handoff can use plain prose and a list. For other content,
counts can use `.stat`, parallel items can use `.grid`, and owner decisions can use `.card.ask`.
A sequence can use `.steps` or `.timeline`; a pipeline can use `.flow`. When the evidence is numbers over
time or across things, draw it (`.bars`, `.split`, an SVG `.chart`). When the owner would ask "what if", give
a control that answers it (`.control` with a slider). Start from `template/interactive.html`.

## Worlds

| World | Picked by `report:kind` | Look |
|---|---|---|
| proof | `review` | Cool slate proof paper, teal correcting ink, a heavy rule under the title, no bands |
| night | `bed` | Dusk violet sky, one warm lamp colour, rounded hero |
| dawn | `morning` | Pre-dawn blue page under a sunrise band |
| route | `plan` | Forest green; milestones are stops on a line |
| instrument | `status` | Graphite panel; numbers are mono readouts in a signal colour |
| library | `research` | Serif text on blue-grey paper, read like a book |
| studio | any other kind | One saturated colour field, its hue chosen by the slug |

Pick another world with `<meta name="report:world" content="library">`. Set a report's own hue with
`<style>:root{--hue:200;--shift:0}</style>`: a report's unlayered styles win over both layers
(`@layer base, worlds`). Use the world tokens (`--bg`, `--surface`, `--ink`, `--muted`, `--line`, `--accent`,
`--accent-fill`, `--accent-soft`, `--hot`, `--good`, `--warn`, `--bad`, `--h` for the hue) so the page follows
light and dark mode. To change a world, edit `design/worlds.css` and run `scripts/build-worlds.py`
(CI fails if `tokens.css` is out of date).

## Charts and controls

| Part | Markup | Use for |
|---|---|---|
| Figure | `<figure class="chart"><figcaption>Title <small>source, unit</small></figcaption>…</figure>` | Wrap every chart |
| Bars | `<ul class="bars"><li style="--v:.42"><span>Label</span><b>42 s</b></li>…</ul>` (`--v` 0 to 1; `.hot`, `.mute`) | Compare a few values |
| Split | `<div class="split"><i style="--v:.6">Download</i><i style="--v:.4">Cut ads</i></div>` | Shares of one whole |
| Columns | `<figure class="chart"><svg class="v" role="img" aria-label="…">` with `rect.bar-old`, `.bar-now`, `.bar-next` (dashed, planned), a `.target` line, number above each bar | Values step by step, before and after, against a line. Builder block `columns` |
| Diagram | inline `<svg class="v">` with `.d-box` (actor), `.d-disk` (container), `.d-full` `.d-ok` `.d-empty` (item states), `.d-arrow` with `marker-end` `.d-head`, text `.t-ink` `.t-sm` | Before and after, or how the parts connect. Builder block `diagram` |
| Side by side | `<div class="side">` of a figure and a `<div>` of text or cards; side by side from 900 px, stacked below | A picture and the words about it. Builder block `side` |
| SVG chart | inline `<svg role="img" aria-label="…">` with classes `.grid` `.line` `.area` `.dot` `.target` `.s2` `.s3` | Lines over time, targets |
| Control | `<div class="control"><label for=x>…</label><input id=x type=range><output for=x>…</output></div>` | A "what if" the owner can change |
| Readout | `<p class="readout">` | The number a control changes |
| Audio | `<audio controls src="…">` in the report folder | Before and after, a sample to hear |

A script only improves the page: the markup holds the first values, so the report still reads with the
script off. Say in the footer when data is fictional or sampled.

## Write data, not HTML

Prefer a data file: `bin/report-build <source.yaml|json> -o page.html`, then publish `page.html`. The source has the
title, a one-sentence `summary`, optional `stats`, and `sections` of typed blocks (`text`, `note`, `verdict`,
`decision`, `cards`, `steps`, `flow`, `timeline`, `bars`, `split`, `table`, `line`, `slider`, `code`, and the visual blocks `columns`, `diagram`, `choices`, `side`). The kind picks
the world; each `decision` becomes a `.card ask` with `data-choices` (recommended first); a `slider` gets its first
value in the markup and a formula of its input, numbers, `+ - * / ( )`, `min` and `max`. A bad field stops the build
and names its path. Example: `template/source.yaml`. The bar for a finished-work report is `template/finished-work.yaml`: the page the owner
accepted on Dec 15, 2026, written as a source. Start from it. The visual blocks write their own `<style>` block, once per
page, and `hue: 205` in the source sets the report's colour. Hand-written HTML still publishes for what the blocks cannot show.

## What every report holds

Owner decisions, Dec 15, 2026. He called the forge disk report "much better" at 11:36 AM PT; it is the bar, and
`template/finished-work.yaml` is that page as a builder source:

- Reports were too thin: little explanation, no charts, no diagrams. Facts alone do not pass.
- Explain the mechanism and the reasons. Say how it works and why it was done this way.
- Write for a cold read. The owner did not watch the session. Give the background first.
- Every decision gets a report. It names the option turned down, the reason and the undo (`choices` block).
- Pictures carry the page. Use charts, diagrams and before and after views (`columns`, `diagram`, `bars`, `split`).
- A repeating log or status loop is not a report.
- The answer fits on one screen. There is no limit below that: length follows the subject.

The publisher does not enforce this yet (TODO R-54 waits for an owner decision).

## Page

`<main>` holds `<header class="hero">`, then one `<section>` for each `h2`, then `<footer class="meta">`.
Sections get the world's band colours automatically. Start from `template/report.html`.

## Parts

| Part | Markup | Use for |
|---|---|---|
| Hero | `h1`, `.lede`, `.kicker` (repo · ticket · date; shown after the lede as metadata) | The answer in one sentence |
| Numbers | `<div class="stats"><div class="stat"><b>4</b>wait on you</div>…</div>` | 2 to 4 numbers, in the hero or a section |
| Verdict | `<div class="card verdict"><strong>…</strong><p>…</p></div>` | The recommendation, first section |
| Needs you | `<div class="card ask" data-choices="A\|B"><h3>…</h3><dl class="brief">…</dl></div>` | Each decision the owner owes, answerable from the card alone (README "Decisions"; fields in `bin/report-check`). `bin/report` adds its own answer picks (from `data-choices`, at most 6) and a note field. Without `data-choices` it is a notice |
| Only you can do | `<div class="card task"><h3>…</h3><p>…</p></div>` | A task or reading only the owner can do (a sign-in, a sheet to fill). Not a decision: it goes to the homepage band "Only you can do", never to Needs you, and closes on a page reply or `bin/report-ledger decide <repo> <slug> "<title>" done`. A `.card ask` without `data-choices` counts the same (owner, Dec 20, 2026, R-64) |
| Decisions made | `<div class="grid">` of `<div class="card choice"><h3>…</h3><dl class="picks"><dt>Not chosen</dt><dd>…</dd><dt>Why</dt>…<dt>Undo</dt>…</dl></div>` | A decision already taken: the option turned down, the reason, the undo. Builder block `choices`. It does not ask the owner; `.card.ask` does |
| Cards | `<div class="grid">` of `<div class="card"><h3>…</h3><p>…</p></div>` | Parallel items, options, findings |
| Two columns | `<div class="cols"><div>…</div><div>…</div></div>` | Two things side by side |
| Table | `table` with `th` row | Comparisons with 3 or more columns |
| Status | `<span class="tag">`, with `.good` `.warn` `.bad` | A state word in a table or card |
| Progress | `<progress value="4" max="11"></progress>` | Share done |
| Tracker | `<ol class="steps"><li class="done">Name <span>Done</span></li>…` (`.done`, `.now`, none) | Stages of one job |
| Flow | `<div class="flow"><div><h3>…</h3><p>…</p></div>…</div>` | 2 to 4 boxes joined in order |
| Timeline | `<ol class="timeline"><li class="done"><b>M0</b><h3>…</h3><p>…</p></li>…` | Milestones or dates in a row |
| Rows | `<ul class="rows"><li><span class="tag">plan</span><span>repo</span><span><a href="…">Title</a><small>full link</small></span><time>Nov 24</time></li>…` | A list of links with a label, a source and a date |
| Reply box | Added by `bin/report`; answer buttons from `<meta name="report:choices" content="A\|B">` | Owner answers. Do not write your own form |
| Caveat | `<p class="note">` | Limits of the evidence |
| Footer | `<footer class="meta">` | Author, date, sources, what is unverified |

A plan is a report. Put `plan` in the `report:kind` meta tag and the kicker, the goal in the `.lede`, the steps in `.steps` or `.timeline`,
and each decision the owner must make in a `.card.ask`.

Write order: answer first, then evidence, then what to do next. Use short, plain sentences, but length follows the
subject: there is no limit below the one-screen answer. See "What every report holds".
Use a descriptive `<title>` and a concise `<meta name="report:summary" content="…">` for both indexes.
When the original artifact is elsewhere, add `<meta name="report:artifact" content="https://…">`.
Otherwise the report itself is the artifact.
Check the page at 1440 px and 390 px in dark mode before you publish.

## Content-led reports

Use `<main class="reading">` when the report is best read as a short explanation. This is opt-in;
existing report markup and URLs keep their styles. The reading layout keeps a single 760 px measure,
uses plain section headings, and removes alternating bands. Put the answer in the header's `.lede`.
Use a `.report-meta` paragraph for date or source context when useful.

Choose structure from the evidence. A short handoff can use ordinary paragraphs and a list of next
steps. A decision can use `.decision` for the recommendation and `.comparison` for options with the
same criteria. Exploratory research can use `.evidence-list` for findings and separate known facts
from open questions. A table remains appropriate when its row and column relationships matter.
Do not add metrics, cards, or a decision prompt when the content does not need them. The existing
`.card.ask` still provides an answer control when a real owner decision is needed.

See `template/handoff.html`, `template/decision.html`, and `template/research.html` for public,
fictional examples. Check each report at 1440 px and 390 px, in light and dark mode; verify keyboard
focus and table overflow when present.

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
