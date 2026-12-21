import importlib.machinery
import importlib.util
import json
import os
import pathlib
import re
import shutil
import tempfile
import unittest

os.environ["REPORT_ALARM"] = "off"  # bin/report-alarm must not open real issues from a test

HERE = pathlib.Path(__file__).resolve().parent


def load(state_dir, herdr):
    os.environ["XDG_STATE_HOME"] = state_dir
    os.environ["HERDR_BIN"] = herdr
    os.environ["REPORT_PUSH_RETRY"] = "60"
    os.environ["REF_MAP"] = os.path.join(state_dir, "refs.jsonl")
    os.environ["REPORTS_CONTENT_DIR"] = os.path.join(state_dir, "content")  # never the real content tree
    loader = importlib.machinery.SourceFileLoader("report_push", str(HERE / ".." / "bin" / "report-push"))
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("report_push", loader))
    loader.exec_module(mod)
    return mod


class FakeInbox:
    """The inbox list and content API: counts every request."""
    def __init__(self):
        self.items, self.content, self.calls = [], {}, 0

    def add(self, repo, slug, text):
        n = len(self.items) + 1
        self.items.append({"sequence_id": n, "drop_id": f"d{n}", "client": "reports"})
        self.content[f"d{n}"] = {"schema": "reports.reply.v1", "repo": repo, "slug": slug, "text": text,
                                 "page_url": f"https://r/{repo}/{slug}/"}

    def get(self, base, path):
        self.calls += 1
        if path.startswith("/v1/drops?"):
            after = int(path.split("after=")[1].split("&")[0])
            items = [i for i in self.items if i["sequence_id"] > after]
            return {"items": items, "next_after": items[-1]["sequence_id"] if items else after, "has_more": False}
        return self.content[path.rsplit("/", 2)[1]]


class ReportPush(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.log = os.path.join(self.dir, "herdr.log")
        herdr = os.path.join(self.dir, "herdr")
        with open(herdr, "w") as f:  # fake herdr: pane "gone" fails and echoes the prompt, any other pane records it
            f.write(f'#!/bin/sh\n[ "$3" = gone ] && {{ echo "failed: $4" >&2; exit 1; }}\nprintf "%s|%s\\n" "$3" "$4" >> {self.log}\n')
        os.chmod(herdr, 0o755)
        self.gh_log = os.path.join(self.dir, "gh.log")  # every fake GitHub request, one line each
        self.fixture = os.path.join(self.dir, "issues.json")  # what the issue list request returns
        self.create = getattr(self, "create", "echo https://github.com/Khamel83/x/issues/9")
        for name, body in (("token", 'echo "token $*" >> {log}; echo tok'),
                           ("gh", 'echo "gh $*" >> {log}; case "$1$2" in api*issues\\?*) cat {fix} 2>/dev/null | jq -r "$4" || echo;; '
                                  'api*) echo true;; issue*) {create};; esac')):
            path = os.path.join(self.dir, name)
            with open(path, "w") as f:
                f.write("#!/bin/sh\n" + body.format(log=self.gh_log, fix=self.fixture, create=self.create) + "\n")
            os.chmod(path, 0o755)
        os.environ["GITHUB_APP_TOKEN_BIN"] = os.path.join(self.dir, "token")
        os.environ["GH_BIN"] = os.path.join(self.dir, "gh")
        self.push = load(self.dir, herdr)
        self.inbox = FakeInbox()
        self.push.replies.get = self.inbox.get
        self.state = {"cursor": 0, "replies": [], "pending": []}

    def origin(self, repo, slug, pane):
        with open(os.path.join(self.dir, "report-origins.jsonl"), "a") as f:
            f.write(json.dumps({"repo": repo, "slug": slug, "pane": pane}) + "\n")

    def pushed(self):
        return open(self.log).read().splitlines() if os.path.exists(self.log) else []

    def test_reply_goes_to_the_pane_that_last_published_the_page(self):
        self.origin("reports", "rethink", "wA:p1")
        self.origin("reports", "rethink", "wD:p1")
        self.inbox.add("reports", "rethink", "All recommendations, yes.")
        self.push.step("x", self.state, 0)
        self.assertEqual(len(self.pushed()), 1)
        self.assertRegex(self.pushed()[0], r"^wD:p1\|REPORTS-[A-HJ-NP-Z2-9]{4}: Omar replied on https://r/reports/rethink/")
        self.push.step("x", self.state, 5)
        self.assertEqual(len(self.pushed()), 1)  # sent once

    def gh_calls(self):
        """One string per fake GitHub request (an issue body can have several lines)."""
        text = open(self.gh_log).read() if os.path.exists(self.gh_log) else ""
        calls = []
        for row in text.splitlines():
            if row.startswith(("token ", "gh ")):
                calls.append(row)
            elif calls:
                calls[-1] += "\n" + row
        return calls

    def test_answers_go_in_the_ledger_and_a_lost_reply_opens_one_issue(self):
        self.origin("reports", "rethink", "gone")
        self.inbox.add("reports", "rethink", "Decisions: ...")
        self.inbox.content["d1"]["answers"] = [{"question": "Keep  the Demo widget?", "choice": "Keep it", "note": ""}]
        self.push.step("x", self.state, 0)
        rows = self.push.ledger.read(self.push.ledger.LEDGER)
        self.assertEqual([r["source"] for r in rows], ["reply"])
        self.assertEqual(rows[0]["key"], self.push.ledger.card_key("reports", "rethink", "keep the demo widget?"))
        self.assertEqual(self.gh_calls(), [])  # no GitHub request while the reply is still pending
        for t in range(5, 3600, 5):  # one simulated hour of polls
            self.push.step("x", self.state, t)
        calls = self.gh_calls()
        self.assertEqual(len(calls), 3, calls)  # App token, repo visibility, issue: once, never again
        lost = [r for r in self.push.ledger.read(self.push.ledger.LEDGER) if r["source"] == "lost"]
        self.assertEqual(len(lost), 1)
        self.assertEqual(lost[0]["issue"], "https://github.com/Khamel83/x/issues/9")
        issue = [c for c in calls if c.startswith("gh issue")][0]
        self.assertIn("Decisions: ...", issue)  # the fake repo is private, so the text is in the issue

    def test_public_repo_issue_has_no_reply_text(self):
        with open(os.path.join(self.dir, "gh"), "w") as f:
            f.write(f'#!/bin/sh\necho "gh $*" >> {self.gh_log}; case "$1" in api) echo false;; issue) echo u;; esac\n')
        self.origin("reports", "rethink", "gone")
        self.inbox.add("reports", "rethink", "secret words")
        for t in range(0, 120, 5):
            self.push.step("x", self.state, t)
        issue = [c for c in self.gh_calls() if c.startswith("gh issue")][0]
        self.assertNotIn("secret words", issue)  # not even in the delivery error, which echoes the reply
        self.assertIn("public", issue)
        self.assertIn("see the report-push log on forge", issue)

    def test_failed_issue_is_tried_again_later(self):
        flag = os.path.join(self.dir, "fail-once")
        open(flag, "w").close()
        with open(os.path.join(self.dir, "token"), "w") as f:  # no token while the flag file exists
            f.write(f'#!/bin/sh\necho "token $*" >> {self.gh_log}\nif [ -e {flag} ]; then rm {flag}; exit 1; fi\necho tok\n')
        self.origin("reports", "rethink", "gone")
        self.inbox.add("reports", "rethink", "words")
        for t in range(0, 600, 5):
            self.push.step("x", self.state, t)
        self.assertEqual(len(self.gh_calls()), 1)  # the failed try only
        self.assertEqual([r for r in self.push.ledger.read(self.push.ledger.LEDGER) if r["source"] == "lost"], [])
        for t in range(600, 600 + self.push.ISSUE_RETRY + 10, 5):
            self.push.step("x", self.state, t)
        self.assertEqual(len(self.gh_calls()), 4)  # then one full try: token, visibility, issue
        lost = [r for r in self.push.ledger.read(self.push.ledger.LEDGER) if r["source"] == "lost"]
        self.assertEqual(lost[0]["issue"], "https://github.com/Khamel83/x/issues/9")

    def test_bad_answers_field_does_not_stop_other_replies(self):
        self.origin("reports", "rethink", "wD:p1")
        self.inbox.add("reports", "rethink", "one")
        self.inbox.content["d1"]["answers"] = 7
        self.inbox.add("reports", "rethink", "two")
        self.push.step("x", self.state, 0)
        self.assertEqual(len(self.pushed()), 2)

    def test_empty_reply_and_bad_repo_open_no_issue(self):
        self.origin("reports", "rethink", "gone")
        self.inbox.add("reports", "rethink", "")
        self.inbox.add("../x", "rethink", "words")
        self.origin("../x", "rethink", "gone")
        for t in range(0, 120, 5):
            self.push.step("x", self.state, t)
        self.assertEqual(self.gh_calls(), [])
        lost = [r for r in self.push.ledger.read(self.push.ledger.LEDGER) if r["source"] == "lost"]
        self.assertEqual([r["repo"] for r in lost], ["../x"])  # the empty reply needs no action: no row

    def test_choice_only_reply_gets_an_issue_with_the_choice(self):
        self.origin("reports", "rethink", "gone")
        self.inbox.add("reports", "rethink", "")
        self.inbox.content["d1"]["choice"] = "Drop it"
        for t in range(0, 700, 5):
            self.push.step("x", self.state, t)
        issue = [c for c in self.gh_calls() if c.startswith("gh issue")][0]
        self.assertIn("button: Drop it", issue)
        self.assertIn("in 10 minutes", issue)

    def test_failed_ledger_write_never_opens_a_second_issue(self):
        self.origin("reports", "rethink", "gone")
        self.inbox.add("reports", "rethink", "words")
        real, calls = self.push.ledger.append, []

        def broken(row, path=None):
            if row.get("source") == "lost" and not calls:
                calls.append(1)
                raise OSError("disk full")
            return real(row, path)
        self.push.ledger.append = broken
        try:
            for t in range(0, 600 + 2 * self.push.ISSUE_RETRY, 5):
                self.push.step("x", self.state, t)
        finally:
            self.push.ledger.append = real
        self.assertEqual(len([c for c in self.gh_calls() if c.startswith("gh issue")]), 1)
        lost = [r for r in self.push.ledger.read(self.push.ledger.LEDGER) if r["source"] == "lost"]
        self.assertEqual(len(lost), 1)
        self.assertEqual(lost[0]["issue"], "https://github.com/Khamel83/x/issues/9")

    def test_message_is_one_printable_line(self):
        msg = self.push.message({"repo": "a", "slug": "b", "text": "yes\x1b[2J\x03\nno " + "x" * 5000, "choice": "Go\x04"})
        self.assertTrue(msg.isprintable())
        self.assertIn("yes [2J no", msg)
        self.assertLess(len(msg), 2300)

    def test_every_field_is_one_printable_line(self):
        msg = self.push.message({"repo": "a\nb", "slug": "c\x1bd", "page_url": "https://r/\r\x03x", "text": 5})
        self.assertTrue(msg.isprintable())

    def test_a_bad_reply_does_not_block_or_repeat_others(self):
        self.origin("a", "b", "wA:p1")
        self.state["pending"] = [{"reply": "not a mapping", "since": 0},
                                 {"reply": {"repo": "a", "slug": "b", "text": "ok"}, "since": 0}]
        self.push.step("x", self.state, 0)
        self.push.step("x", self.state, 5)
        self.assertEqual(len(self.pushed()), 1)
        self.assertEqual(self.state["pending"], [])

    def test_reference_matches_the_worker(self):
        self.assertEqual(self.push.ref_for("reports", "61da2d71-9865-4dfc-9028-447798174fec"), "REPORTS-U7KE")  # worker/reply.js gives the same

    def test_gone_pane_is_retried_then_left_in_the_inbox(self):
        self.origin("a", "b", "gone")
        self.inbox.add("a", "b", "hi")
        self.push.step("x", self.state, 0)
        self.assertEqual(len(self.state["pending"]), 1)
        self.push.step("x", self.state, 61)
        self.assertEqual(self.state["pending"], [])
        self.assertEqual(self.pushed(), [])

    def test_page_without_origin_waits_the_retry_time_then_is_lost(self):
        self.inbox.add("a", "nobody", "hi")
        self.push.step("x", self.state, 0)
        self.assertEqual(len(self.state["pending"]), 1)  # a publish may record its session in the meantime
        self.push.step("x", self.state, 61)
        self.assertEqual((self.pushed(), self.state["pending"]), ([], []))
        self.assertEqual(len(self.gh_calls()), 3)  # then one issue

    def test_alarm_is_raised_again_after_a_failed_first_try(self):
        n = self.push.ALARM_POLLS
        hits = [b for b in range(1, 3 * n + 1) if self.push.should_alarm(b)]
        self.assertEqual(hits, [n, 2 * n, 3 * n])

    def test_one_idle_hour_costs_720_inbox_requests(self):
        for n in range(720):  # one hour at the 5 s poll
            self.push.step("x", self.state, n * 5)
        self.assertEqual(self.inbox.calls, 720)


    def due_page(self, slug="p", body=""):
        content = os.environ["REPORTS_CONTENT_DIR"]
        os.makedirs(os.path.join(content, "demo", slug), exist_ok=True)
        with open(os.path.join(content, "demo", slug, "index.html"), "w") as f:
            f.write(f'<title>{slug}</title><meta name="report:delivery-created" content="2026-01-01T00:00:00+00:00">{body}'
                    '<div class="card ask" data-choices="Keep it|Drop it" data-default="allowed"><h3>Keep the demo widget?</h3>'
                    '<dl class="brief"><dt>Recommended</dt><dd data-f="recommend"><b>Keep it.</b> Costs nothing.</dd></dl></div>')

    def sources(self):
        return [(r["source"], r.get("answer") or r.get("issue")) for r in self.push.ledger.read(self.push.ledger.LEDGER)]

    def test_a_due_default_is_recorded_then_one_issue_opens_and_costs_3_requests_an_hour(self):  # R-64
        self.due_page()
        for n in range(720):  # one hour at the 5 s poll
            self.push.step("x", self.state, n * 5)
        self.assertEqual(len(self.gh_calls()), 3)  # App token, visibility, issue
        self.assertEqual(self.sources(), [("default", "Keep it"), ("default-notice", None),
                                          ("default-issue", "https://github.com/Khamel83/x/issues/9")])
        for n in range(720, 1440):  # the next hour: the card is closed and noticed, nothing more
            self.push.step("x", self.state, n * 5)
        self.assertEqual(len(self.gh_calls()), 3)

    def test_a_failed_issue_keeps_the_default_and_retries_hourly_from_the_ledger(self):
        self.due_page()
        with open(os.environ["GH_BIN"], "w") as f:
            f.write("#!/bin/sh\necho \"gh $*\" >> " + self.gh_log + "\nexit 1\n")
        for n in range(720):
            self.push.step("x", self.state, n * 5)
        self.assertEqual(len(self.gh_calls()), 2)  # token, then the failed visibility read; no issue
        self.assertEqual(self.sources(), [("default", "Keep it")])  # recorded; the issue is still owed
        self.push.step("x", self.state, 3600)
        self.assertEqual(len(self.gh_calls()), 4)  # tried again the next hour, not sooner

    def test_an_owner_answer_wins_before_and_after_the_default(self):  # reviewer, PRs 109 and 111
        self.due_page()
        content = os.environ["REPORTS_CONTENT_DIR"]
        L = self.push.ledger
        card = dict(L.cards(open(os.path.join(content, "demo", "p", "index.html")).read()))["Keep the demo widget?"]
        L.append(dict(repo="demo", slug="p", key=L.card_key("demo", "p", "Keep the demo widget?"), card=card,
                      answer="Drop it", source="chat"))
        self.assertEqual(self.push.record_defaults(content, {}), [])  # answered: no default
        self.due_page("q")
        self.assertEqual(len(self.push.record_defaults(content, {})), 1)
        L.append(dict(repo="demo", slug="q", key=L.card_key("demo", "q", "Keep the demo widget?"), card=card,
                      answer="Drop it", source="chat"))  # the owner answers after the default, before its issue
        self.push.notify_defaults(content, {}, 0)
        self.assertEqual(self.gh_calls(), [])  # nothing to act on: no issue
        self.assertEqual(self.sources()[-1], ("default-issue", ""))

    def test_a_reply_stops_the_default(self):
        content = os.environ["REPORTS_CONTENT_DIR"]
        self.due_page()
        unsaved = {"replies": [{"repo": "demo", "slug": "p", "sent_at": "2099-01-01T00:00:00"}]}
        self.assertEqual(self.push.record_defaults(content, unsaved), [])

    def test_a_republish_between_scan_and_write_restarts_the_clock(self):  # reviewer, PR 113
        content = os.environ["REPORTS_CONTENT_DIR"]
        self.due_page()
        page = os.path.join(content, "demo", "p", "index.html")
        real = self.push.index.collect

        def collect_then_republish(root):
            rows = real(root)  # the scan sees the old page; the same card is then published again, today
            text = open(page).read().replace("2026-01-01T00:00:00+00:00", self.push.index.datetime.now(
                self.push.index.timezone.utc).isoformat(timespec="seconds"))
            with open(page, "w") as f:
                f.write(text)
            return rows
        self.push.index.collect = collect_then_republish
        try:
            self.assertEqual(self.push.record_defaults(content, {}), [])
        finally:
            self.push.index.collect = real
        self.assertEqual(self.sources(), [])

    def test_a_page_without_a_publish_time_never_defaults(self):
        content = os.environ["REPORTS_CONTENT_DIR"]
        self.due_page()
        page = os.path.join(content, "demo", "p", "index.html")
        text = open(page).read().replace('<meta name="report:delivery-created" content="2026-01-01T00:00:00+00:00">', "")
        with open(page, "w") as f:
            f.write(text)
        os.utime(page, (0, 0))  # an old file time alone is not enough
        self.assertEqual(self.push.record_defaults(content, {}), [])

    def test_a_page_changed_after_the_default_voids_it_and_opens_no_issue(self):  # reviewer, PR 113
        content = os.environ["REPORTS_CONTENT_DIR"]
        self.due_page()
        self.assertEqual(len(self.push.record_defaults(content, {})), 1)
        page = os.path.join(content, "demo", "p", "index.html")
        text = open(page).read().replace("2026-01-01T00:00:00", "2026-01-02T00:00:00")  # republished, same card
        with open(page, "w") as f:
            f.write(text)
        self.push.notify_defaults(content, {}, 0)
        self.assertEqual(self.gh_calls(), [])
        self.assertEqual([s for s, _ in self.sources()], ["default", "void", "default-issue"])
        L = self.push.ledger
        card = dict(L.cards(text))["Keep the demo widget?"]
        self.assertFalse(L.is_closed(L.answered(L.read(L.LEDGER)), "demo", "p", "Keep the demo widget?", card))
        self.push.notify_defaults(content, {}, 3600)  # nothing owed any more
        self.assertEqual(self.gh_calls(), [])

    def test_a_restyle_stamp_does_not_void_a_default(self):
        content = os.environ["REPORTS_CONTENT_DIR"]
        self.due_page()
        self.push.record_defaults(content, {})
        self.due_page(body='<link rel="stylesheet" href="/_/tokens.css?v=2">')  # new bytes, same card and time
        self.push.notify_defaults(content, {}, 0)
        self.assertEqual(self.sources()[-1], ("default-issue", "https://github.com/Khamel83/x/issues/9"))

    def bot_issue(self, author_type, marker):
        with open(self.fixture, "w") as f:
            json.dump([{"user": {"type": author_type}, "body": f"text\n{marker}",
                        "html_url": "https://github.com/Khamel83/demo/issues/7"}], f)

    def lose_first_create(self):
        """Hour one: the create request is sent, and its answer is lost (exit 1). Returns the default row."""
        content = os.environ["REPORTS_CONTENT_DIR"]
        self.due_page()
        row = self.push.record_defaults(content, {})[0]
        self.set_create("exit 1")
        self.push.notify_defaults(content, {}, 0)
        self.assertEqual(len(self.gh_calls()), 3)
        self.assertEqual([s for s, _ in self.sources()], ["default", "default-notice"])
        self.set_create("echo https://github.com/Khamel83/x/issues/9")
        return row

    def set_create(self, command):
        text = open(os.environ["GH_BIN"]).read()
        text = re.sub(r"issue\*\) [^;]*;;", f"issue*) {command};;", text)
        with open(os.environ["GH_BIN"], "w") as f:
            f.write(text)

    @unittest.skipUnless(shutil.which("jq"), "needs jq")
    def test_a_lost_create_answer_finds_the_issue_and_never_opens_a_second(self):  # reviewer, PR 113
        row = self.lose_first_create()
        self.bot_issue("Bot", self.push.default_marker(row))  # GitHub made it after all
        self.push.notify_defaults(os.environ["REPORTS_CONTENT_DIR"], {}, 3600)
        self.assertEqual(sum("issue create" in c for c in self.gh_calls()), 1)
        self.assertIn("issues?state=all&per_page=100&since=", self.gh_calls()[-1])
        self.assertNotIn("+", self.gh_calls()[-1].split("since=")[1].split()[0])
        self.assertEqual(self.sources()[-1], ("default-issue", "https://github.com/Khamel83/demo/issues/7"))

    @unittest.skipUnless(shutil.which("jq"), "needs jq")
    def test_a_marker_issue_by_a_person_is_ignored_and_a_clean_failure_is_retried(self):
        row = self.lose_first_create()
        self.bot_issue("User", self.push.default_marker(row))  # anyone can open an issue in a public repo
        self.push.notify_defaults(os.environ["REPORTS_CONTENT_DIR"], {}, 3600)
        self.assertEqual(sum("issue create" in c for c in self.gh_calls()), 2)  # not found: created again
        self.assertEqual(self.sources()[-1], ("default-issue", "https://github.com/Khamel83/x/issues/9"))

    @unittest.skipUnless(shutil.which("jq"), "needs jq")
    def test_create_requests_stop_after_three_tries(self):
        self.lose_first_create()
        self.set_create("exit 1")
        content = os.environ["REPORTS_CONTENT_DIR"]
        for hour in range(1, 6):
            self.push.notify_defaults(content, {}, hour * 3600)
        self.assertEqual(sum("issue create" in c for c in self.gh_calls()), 3)
        self.assertEqual(self.sources()[-1], ("default-issue", ""))

    @unittest.skipUnless(shutil.which("jq"), "needs jq")
    def test_a_crash_after_the_create_request_looks_before_it_creates_again(self):
        content = os.environ["REPORTS_CONTENT_DIR"]
        self.due_page()
        row = self.push.record_defaults(content, {})[0]
        real = self.push.gh

        def crash(args, token):
            if args[:2] == ["issue", "create"]:
                raise KeyboardInterrupt  # the process dies with the request sent and no answer read
            return real(args, token)
        self.push.gh = crash
        try:
            with self.assertRaises(KeyboardInterrupt):
                self.push.notify_defaults(content, {}, 0)
        finally:
            self.push.gh = real
        self.bot_issue("Bot", self.push.default_marker(row))
        self.push.notify_defaults(content, {}, 3600)
        self.assertEqual(sum("issue create" in c for c in self.gh_calls()), 0)  # the notice row came first
        self.assertEqual(self.sources()[-1], ("default-issue", "https://github.com/Khamel83/demo/issues/7"))

    def test_failed_pages_go_to_the_back_so_others_get_a_turn(self):
        for n in range(7):
            self.due_page(f"p{n}")
        with open(os.environ["GH_BIN"], "w") as f:  # every issue fails
            f.write("#!/bin/sh\necho \"gh $*\" >> " + self.gh_log + "\nexit 1\n")
        self.push.take_defaults(self.state, 0)
        self.assertEqual(len(self.state["defaults_failed"]), 5)
        self.push.take_defaults(self.state, 3600)
        self.assertTrue({"demo/p5", "demo/p6"} <= set(self.state["defaults_failed"]))


if __name__ == "__main__":
    unittest.main()
