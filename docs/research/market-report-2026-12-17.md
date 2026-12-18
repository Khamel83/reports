# Market report, December 17, 2026: reports

## What it is

Reports is a small publishing standard and toolset. An AI agent writes one self-contained HTML page. A publisher checks it, adds the shared stylesheet, deploys it behind a sign-in gate, and lists it on a dashboard. Each page can carry decision cards. The owner answers a card on a phone, and a Worker sends the answer back to the agent session that wrote the page. A morning job collects the night's pages into one summary.

The repo holds rules, design tokens, templates, a YAML-to-HTML builder, a publish checker, a reply Worker and tests. It holds no reports and no secrets.

## Current state

Open issues on Dec 17, 2026: 5 at the start of this review.

| Class | Count | Items |
|---|---|---|
| Closed in this review | 2 | #46 (landed as commit 13fbcb9), #66 (duplicate of #64) |
| Auto (labeled for the issue-to-PR worker) | 1 | #27 (`report-replies --wait`) |
| Direct (an agent can do it) | 1 | #64 (update the R-46 TODO line) |
| Blocked | 1 | #32 (carries a `stopped` label) |

Recent activity: the repo shipped visual report blocks, a thin-page refusal in the publisher, a decision ledger, a weekly decision-card score and the morning report in the last two weeks. TODO.md still lists open items R-56 to R-61 and several older ones. Most open work is about the standard being enforced in other tools, not about this repo's code.

One observation: issue #32 reports a bug in `bin/report-morning` that the current code already handles (cards with extra attributes are parsed through the ledger module, and a test covers them). The issue is stopped, so it was left alone. It likely needs a human to close it.

## What similar tools and projects do

- **Observable Framework** builds a static site from Markdown with data loaders that run at build time, so pages load fast and need no server. Source: [Observable Framework](https://observablehq.com/framework/what-is-framework).
- **Quarto** renders one Markdown or Jupyter source into HTML, PDF and other formats. It is a publishing system more than a dashboard tool. Its interactivity is limited. Source: [Quarto](https://quarto.org/).
- **Evidence** builds data pages from Markdown and SQL with ready-made chart components. Its own comparison page is the main source, so treat its claims as promotion. Source: [Evidence](https://evidence.dev/blog/business-intelligence-tools).
- **Agent-focused publishers.** Tools such as Pagecast publish one HTML or Markdown report to Cloudflare Pages and can add a password. Source: [Revdoku comparison](https://revdoku.com/blog/pagecast-cloudflare-pages-revdoku-ai-report-publishing/) (vendor content).
- **Cloudflare hosting.** Cloudflare now points new projects to Workers static assets and offers a Pages migration guide. Source: [Cloudflare Pages docs](https://developers.cloudflare.com/pages/llms.txt). I did not verify the exact Access setup for static assets; check the Access docs before a move.

What is different here: none of these close the loop. They publish a page. They do not return the reader's decision to the agent that wrote it, and they do not enforce a standard (pictures, background, decision fields) at publish time. That loop is the real asset.

## What could be done better

Ranked by value for effort.

1. **Close the stale issues and records.** Close #32 after a human check, and update R-46 now that its last dependency merged. Effort: small. Value: clean signal for the automation, which now creates follow-up issues from closed PRs.
2. **Ship `report-replies --wait` (#27).** An agent can then block on an answer instead of polling. Effort: small. Value: medium. The earlier branch is stale; redo it on current main.
3. **Make failures loud.** Several TODO items (R-57, R-59) are cases where a check or job fails and nobody is told. Add one alarm path for the publisher, the morning job and the reply Worker. Effort: medium. Value: high.
4. **Cover Codex and other agents in the enforcement hook (R-57).** The refusal at publish works for all agents. The stop-hook check covers one agent family. Effort: medium. Value: medium.
5. **Add a link and size check to the publisher.** Reject dead internal links and pages over a size cap. Effort: small. Value: medium.
6. **Weekly page-quality score (R-58).** Pictures per page and refusals, next to the decision-card score. Effort: small. Value: medium.
7. **Add a fixture-based visual test.** Render the builder's finished-work template at phone and desktop widths and compare. Effort: medium. Value: medium, because the design rules are the product.

## Reuse instead of build

- **Hosting and gating:** keep Cloudflare. Move toward Workers static assets only when Pages stops receiving fixes; the current setup works.
- **Charts and diagrams:** the builder already makes inline SVG. For richer charts, a build-time step with an existing library (Observable Plot, for example) could replace hand-written blocks. Only worth it if blocks grow past four or five types.
- **Index and search:** a static search index library such as Pagefind could replace a custom dashboard search if one is ever needed.
- **Source format:** the YAML builder is small and fits the need. Do not replace it with Quarto; Quarto would add a heavy toolchain for little gain here.
- **Decision capture:** the reply Worker is custom but small. Keep it. No upstream tool returns answers to an agent session.

Not verified: star counts, licenses and pricing for the tools above. Check each before adopting one.
