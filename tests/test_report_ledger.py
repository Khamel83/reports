import importlib.machinery
import importlib.util
import json
import os
import pathlib
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent


class Ledger(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        os.environ["REPORTS_LEDGER"] = os.path.join(self.dir, "ledger.jsonl")
        os.environ["REPORTS_CONTENT_DIR"] = self.dir
        loader = importlib.machinery.SourceFileLoader("report_ledger", str(HERE / ".." / "bin" / "report-ledger"))
        self.l = importlib.util.module_from_spec(importlib.util.spec_from_loader("report_ledger", loader))
        loader.exec_module(self.l)
        os.makedirs(os.path.join(self.dir, "demo", "page"))
        with open(os.path.join(self.dir, "demo", "page", "index.html"), "w") as f:
            f.write('<div class="card ask" data-choices="A|B"><h3>Keep the demo <b>widget</b>?</h3></div>'
                    '<div class="card ask" data-choices="A|B"><h3>Move the demo page?</h3></div>')

    def tearDown(self):
        for k in ("REPORTS_LEDGER", "REPORTS_CONTENT_DIR"):
            os.environ.pop(k, None)

    def test_key_ignores_case_tags_and_spaces(self):
        self.assertEqual(self.l.card_key("demo", "page", "Keep the demo <b>widget</b>?"),
                         self.l.card_key("demo", "page", "keep  the demo widget?"))
        self.assertNotEqual(self.l.card_key("demo", "page", "Keep?"), self.l.card_key("demo", "other", "Keep?"))

    def test_decide_needs_one_match_and_closes_the_card(self):
        self.assertEqual(self.l.main(["decide", "demo", "page", "demo", "A"]), 1)  # two cards match
        self.assertEqual(self.l.main(["decide", "demo", "page", "widget", "Keep it"]), 0)
        done = self.l.answered(self.l.read(self.l.LEDGER))
        self.assertIn(self.l.card_key("demo", "page", "Keep the demo widget?"), done)
        self.assertNotIn(self.l.card_key("demo", "page", "Move the demo page?"), done)

    def test_reply_rows_and_duplicate_reads(self):
        rows = self.l.from_reply({"repo": "demo", "slug": "page", "drop_id": "d1", "answers": [
            {"question": "Keep the demo widget?", "choice": "A", "note": ""}, {"question": "Move?", "choice": "", "note": ""}]})
        self.assertEqual(len(rows), 1)
        self.l.append(rows[0])
        copy = os.path.join(self.dir, "copy.jsonl")
        with open(self.l.LEDGER) as src, open(copy, "w") as dst:
            dst.write(src.read())
        self.assertEqual(len(self.l.read(self.l.LEDGER, copy)), 1)  # the same row from two files counts once


    def test_lines_that_are_not_objects_are_skipped(self):
        with open(self.l.LEDGER, "w") as f:
            f.write('null\n[]\n"x"\n3\n{"key": "k", "source": "chat", "at": "2026-12-14T00:00:00"}\n')
        self.assertEqual([r["key"] for r in self.l.read(self.l.LEDGER)], ["k"])


if __name__ == "__main__":
    unittest.main()
