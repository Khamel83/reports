import importlib.machinery
import importlib.util
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("report_check", str(HERE / ".." / "bin" / "report-check"))
rc = importlib.util.module_from_spec(importlib.util.spec_from_loader("report_check", loader))
loader.exec_module(rc)

GOOD = ('<div class="card ask" data-choices="Keep it|Drop it"><h3>Keep the demo widget on the test page?</h3>'
        '<dl class="brief"><dt>About</dt><dd data-f="about">The demo widget on the test page.</dd>'
        '<dt>Why now</dt><dd data-f="now">The test page goes out tomorrow.</dd>'
        '<dt>Keep it</dt><dd data-f="choice">The widget stays on the page.</dd>'
        '<dt>Drop it</dt><dd data-f="choice">The widget leaves the page.</dd>'
        '<dt>Recommended</dt><dd data-f="recommend"><b>Keep it.</b> It costs nothing to keep.</dd>'
        '<dt>No answer</dt><dd data-f="none">The widget stays on the page.</dd>'
        '<dt>Undo</dt><dd data-f="undo">Add it back in one edit.</dd></dl></div>')


def page(body):
    return f'<html><head><meta name="report:kind" content="plan"></head><body><main>{body}</main></body></html>'


class Check(unittest.TestCase):
    def test_full_card_passes_and_notices_are_not_checked(self):
        self.assertEqual(rc.problems(page(GOOD + '<div class="card ask"><h3>Restart</h3><p>x</p></div>')), [])

    def test_old_style_card_is_refused_with_each_missing_field(self):
        found = rc.problems(page('<div class="card ask" data-choices="Yes|No"><h3>Is this the plan now?</h3><p>If yes, go.</p></div>'))
        text = "\n".join(found)
        for word in ("About", "Why now", "Recommended", "No answer", "Undo", 'choice "Yes"', 'choice "No"'):
            self.assertIn(word, text)
        self.assertIn('"Is this the plan now?"', text)  # names the card

    def test_placeholders_short_questions_and_label_mismatch(self):
        bad = GOOD.replace("Add it back in one edit.", "Unknown.").replace("<dt>Drop it</dt>", "<dt>Drop</dt>")
        bad = bad.replace("Keep the demo widget on the test page?", "Keep it?")
        text = "\n".join(rc.problems(page(bad)))
        self.assertIn('"Undo" says too little', text)
        self.assertIn('no result for choice "Drop it"', text)
        self.assertIn("not one of data-choices", text)
        self.assertIn("full question", text)

    def test_recommendation_must_name_a_choice(self):
        bad = GOOD.replace("<b>Keep it.</b> It costs nothing to keep.", "It costs nothing at all.")
        self.assertIn('"Recommended" must name one of the choices', "\n".join(rc.problems(page(bad))))

    def test_more_cards_than_answer_controls(self):
        self.assertTrue(any("at most 12" in p for p in rc.problems(page(GOOD * 13))))

    def test_enqueue_refuses_before_any_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp, "page.html")
            src.write_text(page('<div class="card ask" data-choices="Yes|No"><h3>Approve the plan?</h3></div>'))
            env = dict(os.environ, REPORTS_SPOOL_DIR=str(pathlib.Path(tmp, "spool")))
            run = subprocess.run([str(HERE / ".." / "bin" / "report-queue"), "enqueue", "demo", "x", str(src)],
                                 env=env, capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("decision cards are incomplete", run.stderr)
            self.assertFalse(pathlib.Path(tmp, "spool", "pending").exists())
            src.write_text(page(GOOD))
            run = subprocess.run([str(HERE / ".." / "bin" / "report-queue"), "enqueue", "demo", "x", str(src)],
                                 env=env, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(run.stdout)["slug"], "x")


if __name__ == "__main__":
    unittest.main()
