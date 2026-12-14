import importlib.machinery
import importlib.util
import os
import pathlib
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("report_card_score", str(HERE / ".." / "bin" / "report-card-score"))
cs = importlib.util.module_from_spec(importlib.util.spec_from_loader("report_card_score", loader))
loader.exec_module(cs)

CARD = '<div class="card ask" data-choices="Keep it|Drop it"><h3>Keep the demo widget now?</h3><p>x</p></div>'


class Score(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        subprocess.run(["git", "init", "-q", self.root], check=True)

    def put(self, rel, body, when, subject=None):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(body)
        env = dict(os.environ, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when, GIT_AUTHOR_NAME="t",
                   GIT_AUTHOR_EMAIL="t@example.invalid", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
        subprocess.run(["git", "-C", self.root, "add", "-A"], check=True, env=env)
        subprocess.run(["git", "-C", self.root, "commit", "-qm", subject or f"report: {rel}"], check=True, env=env)

    def test_week_window_cap_and_checker_note(self):
        self.put("demo/new/index.html", CARD * 3, "2026-12-13T10:00:00")
        self.put("demo/old/index.html", CARD, "2026-11-01T10:00:00")
        self.put("reports/morning-2026-12-13/index.html", CARD, "2026-12-13T11:00:00")
        self.put("demo/old/index.html", CARD + " ", "2026-12-13T12:00:00", subject="restyle: stylesheet 1")
        old = cs.MAX_CARDS
        cs.MAX_CARDS = 2
        try:
            text = cs.prompt(self.root, "2026-12-14")
        finally:
            cs.MAX_CARDS = old
        self.assertEqual(text.count("===== "), 2)
        self.assertIn("/demo/new/ card 1; checker: missing \"About\"", text)
        self.assertNotIn("/demo/old/", text)
        self.assertNotIn("morning-", text)
        self.assertEqual(cs.prompt(self.root, "2026-10-01"), "")

    def test_insert_keeps_only_allowed_markup(self):
        page = "<header class=\"hero\"><h1>x</h1></header><section>rest</section>"
        answer = ('<section><h2>Decision cards this week</h2><p>3 scored.</p><script>alert(1)</script>'
                  '<div class="grid"><div class="card" onclick="x"><h3>/demo/new/ <span class="tag bad">1</span></h3></div></div></section>')
        out = cs.insert(page, answer)
        self.assertIn("Decision cards this week", out)
        self.assertNotIn("<script", out)
        self.assertNotIn("onclick", out)
        self.assertLess(out.index("Decision cards"), out.index("rest"))
        self.assertEqual(cs.insert(page, "Error: no model"), page)
        self.assertEqual(cs.insert(page, "<h2>Sorry</h2><p>I cannot score these cards.</p>"), page)  # no section
        fenced = cs.insert(page, "Here it is:\n```html\n<section><h2>Decision cards this week</h2><p>2.</p></section>\n```")
        self.assertIn("Decision cards this week", fenced)
        self.assertNotIn("Here it is", fenced)
        self.assertNotIn("```", fenced)

    def test_long_cards_are_marked_cut(self):
        self.put("demo/new/index.html", CARD.replace("</h3>", "</h3><p>" + "word " * 400 + "</p>"), "2026-12-13T10:00:00")
        text = cs.prompt(self.root, "2026-12-14")
        self.assertIn(" [cut]", text)
        self.assertIn('"[cut]"', cs.PROMPT)  # and the scorer is told not to count what follows the cut

    def test_path_that_starts_with_at_is_read(self):
        self.put("@scope/x.txt", "x", "2026-12-13T09:00:00")
        self.put("demo/new/index.html", CARD, "2026-12-13T10:00:00")
        self.assertIn("/demo/new/ card 1", cs.prompt(self.root, "2026-12-14"))

    def test_git_failure_is_not_an_empty_week(self):
        empty = tempfile.mkdtemp()
        self.assertEqual(cs.main(["prompt", empty, "2026-12-14"]), 4)


if __name__ == "__main__":
    unittest.main()
