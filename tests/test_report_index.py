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


def row(path, kind="plan", days=1, asks=("Pick one?",)):
    return dict(path=path, repo=path.strip("/").split("/")[0], kind=kind, title=path, summary="",
                asks=list(asks), artifact="", when=NOW - timedelta(days=days))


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

    def test_morning_and_older_bed_pages_are_left_out(self):
        rows = [row("/a/bed-2/", kind="bed"), row("/a/bed-1/", kind="bed", days=2), row("/reports/morning-1/", kind="morning")]
        self.assertEqual(self.paths(rows), ["/a/bed-2/"])

    def test_band_is_cards_not_list_rows(self):  # the delivery check needs exactly one <li> row per page
        self.assertNotIn("<li>", index.needs_band([row("/a/new/")]))


if __name__ == "__main__":
    unittest.main()
