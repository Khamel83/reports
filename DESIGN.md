# Design

Choose the page from the reader’s question. A short handoff opens with the answer on a quiet neutral sheet. A research report can use warm paper, serif headings and annotated evidence. A decision with measurable tradeoffs can lead with a comparison the reader can change. Use the examples as starting points. Choose a palette and composition that suit the subject. Keep dates, units, links and reply controls easy to find.

Use the shared stylesheet. An author can add a scoped report palette, a labeled inline chart, native audio or video controls for actual media, or a small local script for an editable scenario. Show measured values separately from assumptions. Label units, give charts a readable text equivalent, and keep a useful result when a script is unavailable. Never autoplay sound. Give each control a keyboard-accessible label.

The default author template uses the brief layout. Set `data-layout="comparison"` or `data-layout="fieldnotes"` on `main.reading` for the other examples. Existing banded pages can still use the following components.

Choose the layout that fits the content. A short handoff can use plain prose and a list. For other content,
counts can use `.stat`, parallel items can use `.grid`, and owner decisions can use `.card.ask`.
A sequence can use `.steps` or `.timeline`; a pipeline can use `.flow`.

## Page

`<main>` holds `<header class="hero">`, then one `<section>` for each `h2`, then `<footer class="meta">`.
Sections get alternate band colours automatically. Start from `template/report.html`.

## Parts

| Part | Markup | Use for |
|---|---|---|
| Hero | `.kicker` (repo · ticket · date), `h1`, `.lede` | The answer in one sentence |
| Numbers | `<div class="stats"><div class="stat"><b>4</b>wait on you</div>…</div>` | 2 to 4 numbers, in the hero or a section |
| Verdict | `<div class="card verdict"><strong>…</strong><p>…</p></div>` | The recommendation, first section |
| Needs you | `<div class="card ask" data-choices="A\|B"><h3>…</h3><p>…</p></div>`, link as `<a class="btn">` | Each decision or input the owner owes. `bin/report` adds its own answer picks (from `data-choices`, at most 6) and a note field; the `h3` is the question |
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

Write order: answer first, then evidence, then what to do next. Short sentences. No filler.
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
