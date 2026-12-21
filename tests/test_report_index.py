import importlib.machinery
import importlib.util
import json
import os
import pathlib
import tempfile
import unittest
from datetime import datetime, timedelta

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("report_index", str(HERE / ".." / "bin" / "report-index"))
index = importlib.util.module_from_spec(importlib.util.spec_from_loader("report_index", loader))
loader.exec_module(index)
NOW = datetime(2026, 12, 10, 1, 0, tzinfo=index.PT)


def row(path, kind="plan", days=1, asks=("Pick one?",), tasks=()):
    return dict(path=path, repo=path.strip("/").split("/")[0], kind=kind, title=path, summary="",
                asks=list(asks), tasks=list(tasks), artifact="", when=NOW - timedelta(days=days))


class NeedsYou(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        os.environ["XDG_STATE_HOME"] = self.dir
        os.environ["XDG_CACHE_HOME"] = self.dir

    def reply(self, repo, slug, when):
        with open(os.path.join(self.dir, "report-push.json"), "w") as f:
            json.dump({"replies": [{"repo": repo, "slug": slug, "sent_at": when.isoformat()}]}, f)

    def paths(self, rows):
        return [r["path"] for r in index.needs_you(rows, NOW)]

    def test_card_alone_briefs_show_about_and_recommendation(self):
        card = ('<div class="card ask" data-choices="Keep it|Drop it"><h3>Keep the demo widget?</h3><dl class="brief">'
                '<dt>About</dt><dd data-f="about">The demo widget &amp; its page.</dd><dt>Recommended</dt>'
                '<dd data-f="recommend"><b>Keep it.</b> Costs nothing.</dd></dl></div>')
        b = index.briefs(card)
        self.assertEqual(b, [dict(q="Keep the demo widget?", about="The demo widget & its page.", rec="Keep it. Costs nothing.")])
        out = index.ask_text(dict(asks=["Keep the demo widget?"], briefs=b))
        self.assertIn("<b>Keep the demo widget?</b> The demo widget &amp; its page. <i>Recommended: Keep it. Costs nothing.</i>", out)
        self.assertEqual(index.ask_text(dict(asks=["Old?"], briefs=[])), "<p>Old?</p>")

    def test_open_asks_show_and_old_or_askless_pages_do_not(self):
        rows = [row("/a/new/"), row("/a/none/", asks=()), row("/a/old/", days=20)]
        self.assertEqual(self.paths(rows), ["/a/new/"])

    def test_a_reply_after_the_change_removes_the_page(self):
        self.reply("a", "new", NOW - timedelta(hours=1))
        self.assertEqual(self.paths([row("/a/new/")]), [])

    def test_a_reply_before_the_page_changed_does_not_count(self):
        self.reply("a", "new", NOW - timedelta(days=3))
        self.assertEqual(self.paths([row("/a/new/")]), ["/a/new/"])

    def test_answered_cards_leave_and_the_page_leaves_when_all_are_answered(self):
        r = dict(row("/a/new/", asks=("Pick one?", "Keep the demo widget?")),
                 cards={"Pick one?": "h1", "Keep the demo widget?": "h2"})
        one = {index.ledger.card_key("a", "new", "keep the  demo widget?"): {"answer": "Keep", "card": "h2"}}
        out = index.needs_you([r], NOW, done=one)
        self.assertEqual(out[0]["asks"], ["Pick one?"])
        both = dict(one, **{index.ledger.card_key("a", "new", "Pick one?"): {"answer": "A", "card": "h1"}})
        self.assertEqual(index.needs_you([r], NOW, done=both), [])
        asked_again = dict(r, cards={"Pick one?": "h1", "Keep the demo widget?": "h3"})  # same question, new card text
        self.assertEqual(index.needs_you([asked_again], NOW, done=both)[0]["asks"], ["Keep the demo widget?"])

    def test_ledger_copy_in_the_content_tree_is_merged(self):
        os.environ["REPORTS_LEDGER"] = os.path.join(self.dir, "ledger.jsonl")
        index.ledger.LEDGER = os.environ["REPORTS_LEDGER"]
        try:
            index.ledger.append({"repo": "a", "slug": "new", "key": "k1", "source": "chat", "answer": "A"})
            done = index.sync_ledger(self.dir)
            self.assertIn("k1", done)
            self.assertTrue(os.path.exists(os.path.join(self.dir, "_", "decisions.jsonl")))
            os.remove(index.ledger.LEDGER)  # a host with no ledger still reads the copy
            self.assertIn("k1", index.sync_ledger(self.dir))
        finally:
            os.environ.pop("REPORTS_LEDGER", None)

    def test_morning_and_older_bed_pages_are_left_out(self):
        rows = [row("/a/bed-2/", kind="bed"), row("/a/bed-1/", kind="bed", days=2), row("/reports/morning-1/", kind="morning")]
        self.assertEqual(self.paths(rows), ["/a/bed-2/"])

    def test_notices_are_tasks_and_old_open_items_are_stale(self):  # R-64
        rows = [row("/a/new/", tasks=("Read the demo sheet",)), row("/a/note/", asks=(), tasks=("Sign in once",)),
                row("/a/old/", days=20), row("/a/oldnote/", days=30, asks=(), tasks=("Read it",))]
        needs, tasks, stale = index.open_items(rows, NOW)
        self.assertEqual([r["path"] for r in needs], ["/a/new/"])
        self.assertEqual(needs[0]["asks"], ["Pick one?"])
        self.assertEqual([r["path"] for r in tasks], ["/a/new/", "/a/note/"])
        self.assertEqual([r["path"] for r in stale], ["/a/old/", "/a/oldnote/"])
        done = {index.ledger.card_key("a", "note", "Sign in once"): {"answer": "done", "card": "h"}}
        r = dict(rows[1], cards={"Sign in once": "h"})
        self.assertEqual(index.open_items([r], NOW, done), ([], [], []))
        page = index.render("day", [], *index.open_items(rows, NOW))
        self.assertIn("<h2>Only you can do</h2>", page)
        self.assertIn("<details><summary>2 pages</summary>", page)

    def test_collect_splits_choice_cards_from_notices(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "a", "p"))
        with open(os.path.join(root, "a", "p", "index.html"), "w") as f:
            f.write('<title>P</title><div class="card ask" data-choices="Yes|No"><h3>Ship the demo?</h3></div>'
                    '<div class="card ask"><h3>Read the demo sheet</h3></div><div class="card task"><h3>Sign in once</h3></div>')
        r = index.collect(root)[0]
        self.assertEqual(r["asks"], ["Ship the demo?"])
        self.assertEqual(r["tasks"], ["Read the demo sheet", "Sign in once"])
        self.assertEqual([q for q, _ in index.ledger.cards(open(os.path.join(root, "a", "p", "index.html")).read())],
                         ["Ship the demo?", "Read the demo sheet", "Sign in once"])

    def test_band_is_cards_not_list_rows(self):  # the delivery check needs exactly one <li> row per page
        self.assertNotIn("<li>", index.needs_band([row("/a/new/")]))


class Defaults(unittest.TestCase):  # R-64
    CARD = ('<div class="card ask" data-choices="Keep it|Pause it"{mark}><h3>Keep the demo widget?</h3><dl class="brief">'
            '<dt>Recommended</dt><dd data-f="recommend"><b>{rec}.</b> It helps.</dd></dl></div>')

    def test_only_marked_cards_whose_recommendation_is_first_may_default(self):
        self.assertEqual(index.defaults(self.CARD.format(mark=' data-default="allowed"', rec="Keep it")),
                         {"Keep the demo widget?": "Keep it"})
        self.assertEqual(index.defaults(self.CARD.format(mark="", rec="Keep it")), {})
        self.assertEqual(index.defaults(self.CARD.format(mark=' data-default="allowed"', rec="Pause it")), {})

    def test_due_after_three_days_and_not_after_a_reply_or_an_answer(self):
        os.environ["XDG_STATE_HOME"] = os.environ["XDG_CACHE_HOME"] = tempfile.mkdtemp()
        r = dict(row("/a/p/", days=2, asks=("Keep it?",)), cards={"Keep it?": "h"}, defaults={"Keep it?": "Keep it"})
        self.assertEqual(index.due_defaults([r], NOW), [])
        old = dict(r, when=NOW - timedelta(days=3, minutes=1))
        self.assertEqual([(q, c) for _, q, c in index.due_defaults([old], NOW)], [("Keep it?", "Keep it")])
        done = {index.ledger.card_key("a", "p", "Keep it?"): {"answer": "Drop it", "card": "h"}}
        self.assertEqual(index.due_defaults([old], NOW, done), [])
        self.assertIn("No answer by Dec 11: takes <b>Keep it</b>.", index.needs_band([r]))

    def test_a_prefix_or_a_never_subject_does_not_default(self):
        prefix = self.CARD.replace('data-choices="Keep it|Pause it"', 'data-choices="Keep|Keep it"')
        self.assertEqual(index.defaults(prefix.format(mark=' data-default="allowed"', rec="Keep it")), {})
        spend = self.CARD.replace("It helps.", "Spend $40 a month.")
        self.assertEqual(index.defaults(spend.format(mark=' data-default="allowed"', rec="Keep it")), {})

    def test_inflected_prohibited_actions_do_not_default(self):
        for words in ("Deleting old backups.", "Paying the vendor.", "Removing old backups."):
            with self.subTest(words=words):
                card = self.CARD.replace("It helps.", words)
                self.assertEqual(index.defaults(card.format(mark=' data-default="allowed"', rec="Keep it")), {})

    def test_all_open_defaults_are_identified_on_the_homepage(self):
        questions = [f"Decision {n}?" for n in range(5)]
        defaults = {q: f"Choice {n}" for n, q in enumerate(questions)}
        r = dict(row("/a/p/", days=2, asks=questions[:4]), defaults=defaults)
        rendered = index.needs_band([r])
        for n, q in enumerate(questions[:4]):
            self.assertIn(f'{q}: No answer by Dec 11: takes <b>Choice {n}</b>.', rendered)
        self.assertNotIn("Decision 4?", rendered)
        self.assertNotIn("Choice 4", rendered)

if __name__ == "__main__":
    unittest.main()
