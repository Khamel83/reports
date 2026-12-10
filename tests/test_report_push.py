import importlib.machinery
import importlib.util
import json
import os
import pathlib
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent


def load(state_dir, herdr):
    os.environ["XDG_STATE_HOME"] = state_dir
    os.environ["HERDR_BIN"] = herdr
    os.environ["REPORT_PUSH_RETRY"] = "60"
    os.environ["REF_MAP"] = os.path.join(state_dir, "refs.jsonl")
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
        with open(herdr, "w") as f:  # fake herdr: pane "gone" fails, any other pane records the prompt
            f.write(f'#!/bin/sh\n[ "$3" = gone ] && exit 1\nprintf "%s|%s\\n" "$3" "$4" >> {self.log}\n')
        os.chmod(herdr, 0o755)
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

    def test_page_without_origin_is_left_in_the_inbox(self):
        self.inbox.add("a", "nobody", "hi")
        self.push.step("x", self.state, 0)
        self.assertEqual((self.pushed(), self.state["pending"]), ([], []))

    def test_one_idle_hour_costs_720_inbox_requests(self):
        for n in range(720):  # one hour at the 5 s poll
            self.push.step("x", self.state, n * 5)
        self.assertEqual(self.inbox.calls, 720)


if __name__ == "__main__":
    unittest.main()
