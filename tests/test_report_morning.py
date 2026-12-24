"""Tests for bin/report-morning."""
import fcntl
import importlib.machinery
import importlib.util
from html.parser import HTMLParser
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

os.environ["REPORT_ALARM"] = "off"  # bin/report-alarm must not open real issues from a test

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(HERE, "..", "bin")
# Real git commits in tests must not depend on the machine's git config (signing, hooks).
GIT_ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


def load(name, file):
    loader = importlib.machinery.SourceFileLoader(name, os.path.join(BIN, file))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(module)
    return module


rm = load("report_morning", "report-morning")
ri = load("report_index", "report-index")


def page(kind="bed", status="done", lede="Shipped the fix.", asks=()):
    cards = "".join(f'<div class="card ask"><h3>{a}</h3><p>x</p></div>' for a in asks)
    return (f'<title>Night &amp; day</title><meta name="report:kind" content="{kind}">'
            f'<meta name="bed:status" content="{status}"><p class="lede">{lede}</p>'
            f'<div class="stats"><div class="stat"><b>3</b>PRs</div></div>{cards}')


class Build(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)

    def put(self, repo, slug, body):
        os.makedirs(os.path.join(self.root, repo, slug))
        with open(os.path.join(self.root, repo, slug, "index.html"), "w") as handle:
            handle.write(body)

    def test_picks_only_bed_pages_of_that_morning(self):
        self.put("alpha", "bed-2026-11-25", page(asks=["Pick a <b>name</b>"]))
        self.put("beta", "bed-2026-11-25-api", page(status="blocked", lede="Waits on a key."))
        self.put("gamma", "bed-2026-11-24", page())             # other night
        self.put("delta", "bed-2026-11-25", page(kind="plan"))  # not a bed report
        self.put("delta", "bed-2026-11-250", page())            # not this date
        rows = rm.collect(self.root, "2026-11-25")
        self.assertEqual([r["repo"] for r in rows], ["alpha", "beta"])
        self.assertEqual(rows[0]["asks"], ["Pick a name"])
        self.assertEqual(rows[0]["stats"], [("3", "PRs")])
        self.assertEqual(rows[1]["status"], "blocked")
        out = rm.render(rows, "2026-11-25")
        self.assertIn('href="/_/tokens.css"', out)
        self.assertIn("alpha: Pick a name", out)
        self.assertIn("Night &amp; day", out)
        self.assertNotIn("Not counted", out)

    def test_unreadable_ask_warns(self):
        import contextlib, io
        self.put("alpha", "bed-2026-11-25", page() + '<div class="card ask" id="x"><p>No heading</p></div>')
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rows = rm.collect(self.root, "2026-11-25")
        self.assertEqual(rows[0]["asks"], [])
        self.assertIn("do not match the bed markup", err.getvalue())
        self.assertIn("Not counted: 1 ask cards or numbers in alpha", rm.render(rows, "2026-11-25"))

    def test_handled_reply_suppresses_only_its_own_delivery_warning(self):
        local = os.path.join(self.root, "local.jsonl")
        copy = os.path.join(self.root, rm.ledger.CONTENT_COPY)
        now = rm.datetime.now(rm.timezone.utc)
        with mock.patch.object(rm.ledger, "LEDGER", local), \
             mock.patch.dict(os.environ, REPORTS_CONTENT_DIR=self.root):
            def warn(slug, ref):
                rm.ledger.append(dict(repo="demo", slug=slug, key="lost:" + ref, ref=ref, source="lost"), copy)

            warn("a", "first")
            warn("a", "second")
            warn("b", "first")
            rm.ledger.append(dict(repo="demo", slug="a", key="pick", ref="first", source="reply"))
            rm.ledger.append(dict(repo="demo", slug="a", key="choice", ref="first", source="default"))
            command = ["handled", "demo", "a", "first", "Verified task in the merge receipt"]
            self.assertEqual(len(rm.lost_replies(self.root, now)), 3)
            self.assertNotEqual(rm.ledger.main(command[:-1] + [" "]), 0)
            self.assertNotEqual(rm.ledger.main(command[:3] + ["unknown", command[-1]]), 0)
            self.assertEqual(rm.ledger.main(command), 0)
            self.assertEqual(rm.ledger.main(command), 0)
            rows = rm.ledger.read(copy, local)
            self.assertEqual(sum(r["source"] == "handled" for r in rows), 1)
            self.assertEqual(set(rm.ledger.answered(rows)), {"pick", "choice"})
            self.assertEqual([(r["slug"], r["ref"]) for r in rm.lost_replies(self.root, now)],
                             [("a", "second"), ("b", "first")])
            self.assertEqual(len(rm.lost_replies(self.root, now, source="default")), 1)
            # A broken receipt must never suppress an owner's warning.
            rm.ledger.append(dict(repo="demo", slug="a", key="lost:second", ref="second",
                                  source="handled", evidence=""))
            self.assertEqual(len(rm.lost_replies(self.root, now)), 2)

    def test_decision_cards_count_and_answered_ones_leave(self):
        import tempfile, json as _json
        card = ('<div class="card ask" data-choices="A|B"><h3>Pick the demo plan now?</h3></div>'
                '<div class="card ask" data-choices="A|B"><h3>Keep the demo widget?</h3></div>')
        self.put("alpha", "bed-2026-11-25", page() + card)
        os.makedirs(os.path.join(self.root, "_"), exist_ok=True)
        key = rm.ledger.card_key("alpha", "bed-2026-11-25", "Keep the demo widget?")
        with open(os.path.join(self.root, "_", "decisions.jsonl"), "w") as h:
            h.write(_json.dumps({"at": "2026-11-25T01:00:00+00:00", "key": key, "source": "chat", "answer": "A",
                                 "card": rm.ledger.cards(card)[1][1]}) + "\n")
            h.write(_json.dumps({"at": "2099-01-01T00:30:00", "key": "lost:naive", "source": "lost"}) + "\n")
            h.write(_json.dumps({"at": "2099-01-01T00:00:00+00:00", "key": "lost:x", "source": "lost", "repo": "alpha",
                                 "slug": "bed-2026-11-25", "issue": "https://github.com/Khamel83/alpha/issues/1"}) + "\n")
        with tempfile.TemporaryDirectory() as empty:
            old = rm.ledger.LEDGER
            rm.ledger.LEDGER = os.path.join(empty, "none.jsonl")
            try:
                rows = rm.collect(self.root, "2026-11-25")
                lost = rm.lost_replies(self.root, now=rm.datetime.fromisoformat("2099-01-01T01:00:00+00:00"))
            finally:
                rm.ledger.LEDGER = old
        self.assertEqual(rows[0]["asks"], ["Pick the demo plan now?"])
        self.assertEqual(rows[0]["unread"], 0)
        self.assertEqual(len(lost), 2)  # a time with no offset counts as UTC
        out = rm.render(rows, "2026-11-25", lost=lost)
        self.assertIn("was not taken", out)
        self.assertIn("https://github.com/Khamel83/alpha/issues/1", out)

    def test_meta_in_any_attribute_order(self):
        self.put("alpha", "bed-2026-11-25", "<meta content='bed' name='report:kind'>"
                 "<meta  content=\"blocked\"  name=\"bed:status\">")
        rows = rm.collect(self.root, "2026-11-25")
        self.assertEqual([r["status"] for r in rows], ["blocked"])

    def test_bed_dated_page_of_another_kind_warns(self):
        import contextlib, io
        self.put("alpha", "bed-2026-11-25", page(kind="report"))
        err = io.StringIO()
        skipped = []
        with contextlib.redirect_stderr(err):
            self.assertEqual(rm.collect(self.root, "2026-11-25", skipped), [])
        self.assertIn("not in the morning report", err.getvalue())
        self.assertEqual(skipped, [("/alpha/bed-2026-11-25/", "no bed kind tag")])
        self.assertIn("Not read: <a href=\"/alpha/bed-2026-11-25/\">", rm.render([], "2026-11-25", skipped))

    def test_non_utf8_page_is_skipped(self):
        os.makedirs(os.path.join(self.root, "alpha", "bed-2026-11-25"))
        with open(os.path.join(self.root, "alpha", "bed-2026-11-25", "index.html"), "wb") as handle:
            handle.write(b"\xff\xfe bad")
        self.put("beta", "bed-2026-11-25", page())
        import contextlib, io
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual([r["repo"] for r in rm.collect(self.root, "2026-11-25")], ["beta"])

    def test_impossible_date_is_refused(self):
        self.assertFalse(rm.real_date("2026-02-30"))
        self.assertTrue(rm.real_date("2026-11-25"))

    def test_unknown_status_is_counted(self):
        self.put("alpha", "bed-2026-11-25", page(status="sleeping"))
        out = rm.render(rm.collect(self.root, "2026-11-25"), "2026-11-25")
        self.assertIn("1 with no status", out)
        self.assertIn("<b>1</b>not done", out)

    def test_restyle_commit_does_not_move_the_date(self):
        self.put("alpha", "bed-2026-11-25", page())
        git = lambda *a, **dates: subprocess.run(["git", "-C", self.root, *a], check=True, capture_output=True,
                                                 env={**GIT_ENV, **dates})
        git("init", "-q")
        git("add", "-A")
        git("commit", "-qm", "report: alpha",
            GIT_AUTHOR_DATE="2026-11-25T01:00:00-08:00", GIT_COMMITTER_DATE="2026-11-25T01:00:00-08:00")
        with open(os.path.join(self.root, "alpha", "bed-2026-11-25", "index.html"), "a") as handle:
            handle.write(" ")
        git("commit", "-qam", "restyle: stylesheet 1",
            GIT_AUTHOR_DATE="2026-11-25T04:00:00-08:00", GIT_COMMITTER_DATE="2026-11-25T04:00:00-08:00")
        when = rm.collect(self.root, "2026-11-25")[0]["when"]
        self.assertEqual(when.hour, 1)


class Analysis(unittest.TestCase):
    def test_prompt_has_each_report_text_without_the_reply_box(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        for repo in ("alpha", "beta"):
            os.makedirs(os.path.join(root, repo, "bed-2026-11-25"))
            with open(os.path.join(root, repo, "bed-2026-11-25", "index.html"), "w") as handle:
                handle.write("<html><head><title>T</title><style>x{}</style></head><body>"
                             + page(lede=f"{repo} fixed the release tests.") +
                             '<div class="reply"><form><textarea>reply here</textarea></form></div></body></html>')
        text = rm.prompt(rm.collect(root, "2026-11-25"), "2026-11-25")
        self.assertIn("Overlaps", text)
        self.assertIn("===== Report /alpha/bed-2026-11-25/", text)
        self.assertIn("beta fixed the release tests.", text)
        self.assertNotIn("reply here", text)
        self.assertNotIn("x{}", text)

    def test_clean_keeps_only_safe_parts(self):
        out = rm.clean('```html\n<section onclick="x()"><h2>Story</h2><script>alert(1)</script>'
                       '<div class="card evil ask"><h3>Do <img src=x onerror=y>it</h3></div>'
                       '<a href="javascript:x()">bad</a><a href="//evil.example/">bad2</a>'
                       '<a href="https://github.com/Khamel83/g2k/pull/1">ok</a><a href="/g2k/bed-2026-11-25/">r</a>'
                       '<p>1 < 2 & <b>open</p>\n```')
        self.assertNotIn("script", out)
        self.assertNotIn("alert", out)
        self.assertNotIn("onclick", out)
        self.assertNotIn("img", out)
        self.assertNotIn("evil", out)
        self.assertNotIn("javascript", out)
        self.assertNotIn("```", out)
        self.assertIn('<div class="card ask"><h3>Do it</h3></div>', out)
        self.assertIn('<a href="https://github.com/Khamel83/g2k/pull/1">ok</a>', out)
        self.assertIn('<a href="/g2k/bed-2026-11-25/">r</a>', out)
        self.assertIn("<a>bad2</a>", out)
        for href in ("/\\evil.example/", "https://x/\\y", "/a b", "/&#92;evil.example/", "/\x01/evil.example/",
                     "/a\x7fb", "HTTPS://x/", " /x"):
            self.assertEqual(rm.clean(f'<h2>h</h2><a href="{href}">x</a>'), "<section><h2>h</h2><a>x</a></section>")
        self.assertEqual(rm.clean('<script><a href="/r/">in</a></script><h2>after</h2>'),
                         "<section><h2>after</h2></section>")
        self.assertIn("1 &lt; 2 &amp; <b>open</b></p>", out)
        self.assertTrue(out.endswith("</section>"))
        self.assertEqual(rm.clean("Error: no provider answered"), "")
        self.assertEqual(rm.clean("## Story\n- a *b*"), "")
        nested = rm.clean('<div class="card verdict"><p>V<section><h2>S</h2></section>')
        self.assertEqual(nested, '<section><div class="card verdict"><p>V</p></div></section>'
                                 '<section><h2>S</h2></section>')
        loose = rm.clean('<section><h2>A</h2></section>\n<p>loose</p> text <section><h2>B</h2></section>')
        self.assertEqual(loose, '<section><h2>A</h2></section>\n<section><p>loose</p> text </section>'
                                '<section><h2>B</h2></section>')
        self.assertEqual(rm.clean('<h2>A</h2></div></section></p><p>x</p>'),   # stray end tags stay balanced
                         '<section><h2>A</h2></section><section><p>x</p></section>')

    def test_render_with_analysis_and_without(self):
        rows = [dict(repo="alpha", path="/alpha/bed-2026-11-25/", title="T", lede="L", status="done", stats=[],
                     asks=["Pick a name"], unread=0, when=rm.datetime(2026, 11, 25, 1, tzinfo=rm.PT))]
        with_it = rm.render(rows, "2026-11-25", analysis=rm.clean(
            '<div class="card verdict"><strong>V</strong></div><section><h2>Overlaps</h2></section>'))
        self.assertIn('<section><div class="card verdict"><strong>V</strong></div></section>'
                      '<section><h2>Overlaps</h2></section>', with_it)
        self.assertIn("<h2>Overlaps</h2>", with_it)
        self.assertIn("alpha: Pick a name", with_it)   # the plain ask list always stays
        self.assertIn("Asks in each report", with_it)
        self.assertIn("one model's reading of all 1 bed reports", with_it)
        failed = rm.render(rows, "2026-11-25", analysis="")
        self.assertIn("No combined analysis this morning", failed)
        self.assertIn("alpha: Pick a name", failed)
        self.assertNotIn("No combined analysis", rm.render(rows, "2026-11-25"))


    def test_messy_analysis_gives_balanced_top_level_bands(self):
        class Tree(HTMLParser):
            def __init__(self):
                super().__init__()
                self.stack, self.errors, self.parents = [], [], set()

            def handle_starttag(self, tag, attrs):
                if tag not in ("meta", "link", "br"):
                    if tag == "section":
                        self.parents.add(self.stack[-1] if self.stack else None)
                    self.stack.append(tag)

            def handle_endtag(self, tag):
                if self.stack and self.stack[-1] == tag:
                    self.stack.pop()
                else:
                    self.errors.append(tag)

        rows = [dict(repo="alpha", path="/alpha/bed-2026-11-25/", title="T", lede="L", status="done", stats=[],
                     asks=["Pick a name"], unread=0, when=rm.datetime(2026, 11, 25, 1, tzinfo=rm.PT))]
        analysis = rm.clean('<div class="card verdict"><strong>V</strong><ul><li>x<section><h2>S</h2><div><p>y'
                            '</section>loose text<div>z</p></li>')
        tree = Tree()
        tree.feed(rm.render(rows, "2026-11-25", analysis=analysis))
        self.assertEqual((tree.errors, tree.stack, tree.parents), ([], [], {"main"}))


class Cli(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.out = os.path.join(self.root, "out.html")

    def run_build(self, *args):
        return subprocess.run([sys.executable, os.path.join(BIN, "report-morning"), *args],
                              capture_output=True, text=True).returncode

    def test_exit_codes(self):
        self.assertEqual(self.run_build("build", self.root, "2026-02-30", self.out), 2)
        self.assertEqual(self.run_build("build", self.root, "2026-11-25", self.out), 4)  # no .git: no lock
        os.makedirs(os.path.join(self.root, ".git"))
        self.assertEqual(self.run_build("build", self.root, "2026-11-25", self.out), 3)
        os.makedirs(os.path.join(self.root, "alpha", "bed-2026-11-25"))
        with open(os.path.join(self.root, "alpha", "bed-2026-11-25", "index.html"), "w") as handle:
            handle.write(page())
        self.assertEqual(self.run_build("build", self.root, "2026-11-25", self.out), 0)
        self.assertTrue(os.path.getsize(self.out))
        missing = os.path.join(self.root, "none.html")
        self.assertEqual(self.run_build("build", self.root, "2026-11-25", self.out, "--analysis", missing), 0)
        self.assertIn("No combined analysis", open(self.out).read())
        self.assertEqual(self.run_build("prompt", self.root, "2026-11-25"), 0)
        self.assertEqual(self.run_build("prompt", self.root, "2026-11-25", self.out), 2)

    def test_ask_cards_stay_whatever_the_model_file_holds(self):
        os.makedirs(os.path.join(self.root, ".git"))
        os.makedirs(os.path.join(self.root, "alpha", "bed-2026-11-25"))
        with open(os.path.join(self.root, "alpha", "bed-2026-11-25", "index.html"), "w") as handle:
            handle.write(page(asks=["Restart the Mac"]))
        answer = os.path.join(self.root, "answer.html")
        for body, failed in (("Error: provider timeout after 300 s", True), ("## Story\n- **a**", True),
                             ("<p>partial", True), ("", True),
                             ('<div class="card verdict"><strong>V</strong></div><section><h2>S</h2></section>', False)):
            with open(answer, "w") as handle:
                handle.write(body)
            self.assertEqual(self.run_build("build", self.root, "2026-11-25", self.out, "--analysis", answer), 0)
            out = open(self.out).read()
            self.assertIn('<div class="card ask"><h3>alpha: Restart the Mac</h3>', out, body)
            self.assertEqual("No combined analysis" in out, failed, body)
            self.assertNotIn("provider timeout", out)

    def test_busy_lock_gives_up_with_4(self):
        os.makedirs(os.path.join(self.root, ".git"))
        with open(os.path.join(self.root, ".git", "report-publish.lock"), "a") as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            with mock.patch.object(rm.time, "sleep"), \
                    mock.patch.object(sys, "argv", ["report-morning", "build", self.root, "2026-11-25", self.out]), \
                    self.assertRaises(SystemExit) as stop:
                rm.main()
        self.assertEqual(stop.exception.code, 4)


class Index(unittest.TestCase):
    def test_morning_copy_and_banner_follow_the_newest_morning_page(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        page_dir = os.path.join(root, "reports", "morning-2026-11-25")
        os.makedirs(page_dir)
        with open(os.path.join(page_dir, "index.html"), "w") as handle:
            handle.write('<title>While you slept</title><meta name="report:kind" content="morning">')
        with mock.patch.object(sys, "argv", ["report-index", root]):
            ri.main()
        self.assertIn("While you slept", open(os.path.join(root, "morning", "index.html")).read())
        self.assertIn('href="/morning/"', open(os.path.join(root, "index.html")).read())
        shutil.rmtree(page_dir)
        with mock.patch.object(sys, "argv", ["report-index", root]):
            ri.main()
        self.assertFalse(os.path.exists(os.path.join(root, "morning", "index.html")))
        self.assertNotIn('href="/morning/"', open(os.path.join(root, "index.html")).read())


class PageQuality(unittest.TestCase):
    """R-58: the weekly count of new pages with a picture and a background."""

    def make(self, day):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        git = lambda *a: subprocess.run(["git", "-C", root, *a], check=True, capture_output=True, env=GIT_ENV)
        git("init", "-q")
        good = ('<meta name="report:kind" content="done"><meta name="report:decisions" content="none: nothing to decide"><meta name="report:created" content="%s">'
                '<svg role="img"><rect width="4" height="4"/></svg><section data-part="background">%s</section>' % (day, "word " * 45))
        bare = '<meta name="report:kind" content="done"><meta name="report:created" content="%s"><p>text</p>' % day
        old = bare.replace(day, "2020-01-01")
        for rel, body in (("a/good/index.html", good), ("a/bare/index.html", bare), ("a/old/index.html", old)):
            os.makedirs(os.path.join(root, os.path.dirname(rel)))
            with open(os.path.join(root, rel), "w") as handle:
                handle.write(body)
        git("add", "-A")
        git("commit", "-qm", "pages")
        return root

    def test_counts_new_pages_only(self):
        day = rm.datetime.now(rm.PT).strftime("%Y-%m-%d")
        out = rm.page_quality(self.make(day), day)
        self.assertIn("2 new pages", out)  # the page made in 2020 is not new
        self.assertIn("1 have a picture, 1 have a background section, 1 pass every thin-page rule", out)
        self.assertIn('href="/a/bare/"', out)
        self.assertNotIn("/a/good/", out)
        self.assertIn("<section>", rm.render([], day, quality=out))

    def test_no_new_pages_or_a_broken_tree_gives_nothing(self):
        day = rm.datetime.now(rm.PT).strftime("%Y-%m-%d")
        self.assertEqual(rm.page_quality(tempfile.mkdtemp(), day), "")  # not a git tree
        self.assertEqual(rm.page_quality(self.make("2020-01-01"), day), "")


if __name__ == "__main__":
    unittest.main()
