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


    def test_note_alone_is_not_an_answer(self):
        rows = self.l.from_reply({"repo": "demo", "slug": "page", "drop_id": "d2", "answers": [
            {"question": "Keep the demo widget?", "choice": "", "note": "explain the options first"}]})
        self.assertEqual(rows, [])

    def write_page(self, body):
        with open(os.path.join(self.dir, "demo", "page", "index.html"), "w") as f:
            f.write(body)

    def test_a_card_asked_again_with_other_text_opens_again_and_a_restyle_does_not(self):
        self.write_page('<section><div class="card ask" data-choices="A|B"><h3>Keep the demo widget?</h3>'
                        '<dl class="brief"><dd data-f="now">It is on.</dd></dl></div></section>')
        for row in self.l.from_reply({"repo": "demo", "slug": "page", "drop_id": "d3", "answers": [
                {"question": "Keep the demo widget?", "choice": "A", "note": ""}]}):
            self.l.append(row)
        done = self.l.answered(self.l.read(self.l.LEDGER))
        def closed(page):
            (q, card), = self.l.cards(page)
            return self.l.is_closed(done, "demo", "page", q, card)
        self.assertTrue(closed('<section><div class="card ask" data-choices="A|B"><h3>Keep the demo widget?</h3>'
                               '<dl class="brief"><dd data-f="now">It is on.</dd></dl></div></section>'))
        self.assertTrue(closed('<section><div class="card ask" data-choices="A|B"><h3>Keep the demo widget?</h3>'
                               '<dl class="brief"><dd data-f="now">It is on.</dd></dl><!-- ask-answer --><label>A</label>'
                               '<label>B</label><!-- /ask-answer --></div></section>'))  # the reply box added at publish
        self.assertTrue(closed('<section><div class="card ask" data-choices="A|B" id="c1"><h3 class="q">Keep the demo '
                               'widget?</h3><dl class="brief"><dd data-f="now"><span>It is on.</span></dd></dl></div></section>'))
        self.assertFalse(closed('<section><div class="card ask" data-choices="A|B"><h3>Keep the demo widget?</h3>'
                                '<dl class="brief"><dd data-f="now">It is off now; asked again.</dd></dl></div></section>'))

    def test_answer_to_a_page_that_cannot_be_read_closes_nothing(self):
        os.remove(os.path.join(self.dir, "demo", "page", "index.html"))
        rows = self.l.from_reply({"repo": "demo", "slug": "page", "drop_id": "d4", "answers": [
            {"question": "Keep the demo widget?", "choice": "A", "note": ""}]})
        self.assertEqual(rows[0]["card"], "")
        done = self.l.answered(rows)
        self.assertFalse(self.l.is_closed(done, "demo", "page", "Keep the demo widget?", ""))

    def test_lines_that_are_not_objects_are_skipped(self):
        with open(self.l.LEDGER, "w") as f:
            f.write('null\n[]\n"x"\n3\n{"key": "k", "source": "chat", "at": "2026-12-14T00:00:00"}\n')
        self.assertEqual([r["key"] for r in self.l.read(self.l.LEDGER)], ["k"])


if __name__ == "__main__":
    unittest.main()
