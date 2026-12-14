"""python3 -m unittest discover -s tests"""
import importlib.machinery
import importlib.util
import os
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("reply_box", os.path.join(HERE, "..", "bin", "report-reply-box"))
spec = importlib.util.spec_from_loader("reply_box", loader)
box = importlib.util.module_from_spec(spec)
loader.exec_module(box)

PAGE = ('<!doctype html><html><head><title>Pick &amp; go</title>'
        '<meta name="report:ticket" content="DO-7"><meta name="report:choices" content="A|B &lt;x&gt;">'
        '</head><body><main><h1>x</h1></main></body></html>')


class ReplyBox(unittest.TestCase):
    def test_box_has_page_fields_and_choices(self):
        page = box.apply(PAGE, "infra", "pick-go")
        self.assertEqual(page.count(box.START), 1)
        self.assertIn('<input type="hidden" name="repo" value="infra">', page)
        self.assertIn('<input type="hidden" name="slug" value="pick-go">', page)
        self.assertIn('<input type="hidden" name="ticket" value="DO-7">', page)
        self.assertIn('<input type="hidden" name="title" value="Pick &amp; go">', page)
        self.assertIn('<button class="choice" name="choice" value="A">A</button>', page)
        self.assertIn('value="B &lt;x&gt;">B &lt;x&gt;</button>', page)
        self.assertLess(page.index(box.END), page.index("</main>"))
        self.assertEqual(page.count("<script"), 1)  # only the sign-in check (test below)

    def test_box_checks_the_sign_in_before_send(self):
        page = box.apply(PAGE, "demo", "a-page")
        self.assertEqual(page.count("<script>"), 1)
        self.assertIn('redirect:"manual"', page)
        self.assertIn('fetch("/_/reply?probe=1"', page)  # the reply route has its own sign-in
        self.assertIn('/_/reply?signin=1&back=', page)
        self.assertIn('r.type!=="opaqueredirect"', page)  # only a sign-in redirect reloads
        self.assertIn("reply-draft:", page)
        self.assertEqual(box.apply(page, "demo", "a-page").count("<script>"), 1)

    def test_second_run_replaces_the_box(self):
        once = box.apply(PAGE, "infra", "pick-go")
        self.assertEqual(box.apply(once, "infra", "pick-go"), once)
        moved = box.apply(once.replace("DO-7", "DO-8"), "infra", "pick-go")
        self.assertEqual(moved.count(box.START), 1)
        self.assertIn('value="DO-8"', moved)

    def test_box_goes_before_the_footer(self):
        page = box.apply(PAGE.replace("</main>", '<footer class="meta">by x</footer></main>'), "infra", "x")
        self.assertLess(page.index(box.END), page.index('<footer class="meta">'))

    def test_choices_in_a_comment_are_ignored(self):
        page = box.apply('<head><!-- <meta name="report:choices" content="A|B"> --></head><main></main>', "infra", "x")
        self.assertNotIn('value="A"', page)  # only the always-there "Got it" button

    def test_one_send_with_decisions_and_got_it_without(self):
        plain = box.apply(PAGE, "infra", "pick-go")
        self.assertIn(f'value="{box.ACK}"', plain)
        self.assertIn('>Send</button>', plain)
        cards = PAGE.replace("<h1>x</h1>", '<div class="card ask" data-choices="A|B"><h3>Q one</h3></div>'
                             '<div class="card ask" data-choices="A|B"><h3>Q two</h3></div>')
        page = box.apply(cards, "infra", "pick-go")
        self.assertNotIn(f'value="{box.ACK}"', page)
        self.assertIn('>Send 2 answers</button>', page)

    def test_each_decision_card_gets_its_own_answer(self):
        src = PAGE.replace("<h1>x</h1>", '<div class="card ask" data-choices="Keep|Drop &amp; go"><h3>Keep <b>it</b>?</h3>'
                           '<div class="cols"><p>a</p></div></div><div class="card ask"><h3>Second</h3><p>b</p></div>')
        page = box.apply(src, "infra", "x")
        self.assertIn('id="reply-form"', page)
        self.assertIn('<input type="hidden" form="reply-form" name="q1" value="Keep it?">', page)
        self.assertIn('<input type="radio" form="reply-form" name="a1" value="Drop &amp; go">', page)
        self.assertIn('name="q2" value="Second"', page)
        self.assertNotIn('name="a2"', page)  # no data-choices: a note only
        self.assertIn('name="n2"', page)
        first = page.index('name="q1"')
        self.assertLess(page.index('<div class="cols">'), first)  # after the nested div, inside the card
        self.assertLess(first, page.index('<div class="card ask"><h3>Second'))
        self.assertEqual(box.apply(page, "infra", "x"), page)  # a second run changes nothing

    def test_no_main_no_box(self):
        self.assertEqual(box.apply("<p>x</p>", "infra", "x"), "<p>x</p>")

    def test_no_main_keeps_an_existing_box(self):
        page = box.apply(PAGE, "infra", "x").replace("</main>", "")
        self.assertEqual(box.apply(page, "infra", "x"), page)

    def test_limits_follow_the_worker(self):
        self.assertEqual(box.cut("\U0001F600" * 150, 200), "\U0001F600" * 100)
        self.assertIsNone(box.SLUG.match("a" * 129))

    def test_layout_only_sees_box_and_stamp_but_not_text(self):
        with tempfile.TemporaryDirectory() as root:
            git = lambda *a: subprocess.run(["git", "-C", root, *a], check=True, capture_output=True)
            os.makedirs(os.path.join(root, "infra", "x"))
            path = os.path.join(root, "infra", "x", "index.html")
            first = PAGE.replace("</title>", '</title><link rel="stylesheet" href="/_/tokens.css?v=1">')
            with open(path, "w") as stream:
                stream.write(first)
            git("init", "-q"); git("add", "-A"); git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x")
            self.assertFalse(box.layout_only(root))
            with open(path, "w") as stream:
                stream.write(box.apply(first.replace("?v=1", "?v=2"), "infra", "x"))
            self.assertTrue(box.layout_only(root))
            with open(path, "a") as stream:
                stream.write("<p>new text</p>")
            self.assertFalse(box.layout_only(root))

    def test_tree_skips_dashboard_pages(self):
        with tempfile.TemporaryDirectory() as root:
            for rel in ("index.html", "_/by-repo/index.html", "infra/one/index.html", ".git/x/index.html"):
                os.makedirs(os.path.join(root, os.path.dirname(rel)), exist_ok=True)
                with open(os.path.join(root, rel), "w") as handle:
                    handle.write(PAGE)
            self.assertEqual(box.main(root), 1)
            self.assertEqual(box.main(root), 0)
            for rel in ("index.html", "_/by-repo/index.html"):
                with open(os.path.join(root, rel)) as handle:
                    self.assertNotIn(box.START, handle.read())


if __name__ == "__main__":
    unittest.main()
