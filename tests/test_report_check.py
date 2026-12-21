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


def page(body, created="2026-12-01", kind="plan", extra=""):
    """An old page by default (before THIN_FROM), so the card tests do not need a picture."""
    return (f'<html><head><meta name="report:kind" content="{kind}"><meta name="report:created" content="{created}">'
            f'{extra}</head><body><main>{body}</main></body></html>')


BACKGROUND = ('<section data-part="background"><h2>Background</h2><p>' + "The worker turns each episode into text. " * 7
              + "</p></section>")
PICTURE = '<figure class="chart"><figcaption>Cost</figcaption><ul class="bars"><li style="--v:1"><span>a</span><b>1</b></li><li style="--v:.5"><span>b</span><b>2</b></li></ul></figure>'
CHOICE = '<section data-part="decisions"><h2>Decisions</h2><div class="card choice"><h3>Raise the limit</h3><dl><dt>Not chosen</dt><dd>Turn off the live watch of the library.</dd><dt>Why</dt><dd>New media would appear late.</dd></dl></div></section>'
NEW = "2026-12-16"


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
        short_card = (GOOD.replace('data-choices="Keep it|Drop it"', 'data-choices="A|No"')
                      .replace("<dt>Keep it</dt>", "<dt>A</dt>")
                      .replace("<dt>Drop it</dt>", "<dt>No</dt>"))
        for rec in ("a later review", "Do not wait"):
            embedded = short_card.replace("<b>Keep it.</b> It costs nothing to keep.", rec)
            self.assertIn('"Recommended" must name one of the choices', "\n".join(rc.problems(page(embedded))), rec)
        go_card = (GOOD.replace('data-choices="Keep it|Drop it"', 'data-choices="Go|Stop"')
                   .replace("<dt>Keep it</dt>", "<dt>Go</dt>")
                   .replace("<dt>Drop it</dt>", "<dt>Stop</dt>")
                   .replace("<b>Keep it.</b> It costs nothing to keep.", "Going ahead now."))
        self.assertIn('"Recommended" must name one of the choices', "\n".join(rc.problems(page(go_card))))
        end_match = short_card.replace("<b>Keep it.</b> It costs nothing to keep.", "I recommend A")
        self.assertEqual(rc.problems(page(end_match)), [])

    def test_more_cards_than_answer_controls(self):
        self.assertTrue(any("at most 12" in p for p in rc.problems(page(GOOD * 13))))

    def test_old_page_with_nothing_passes_and_new_page_with_nothing_fails(self):
        self.assertEqual(rc.problems(page("<p>Hi</p>", created="2026-12-15")), [])
        text = "\n".join(rc.problems(page("<p>Hi</p>", created=NEW)))
        for word in ("no picture", "no background section", "no decisions section"):
            self.assertIn(word, text)
        self.assertIn("(columns, bars, split, line, diagram, flow, timeline)", text)
        self.assertIn("section part: background", text)
        self.assertTrue(rc.problems(page("<p>Hi</p>", created="")))  # no or unreadable date: new
        self.assertTrue(rc.problems(page("<p>Hi</p>", created="Dec 20, 2026")))

    def test_a_date_that_is_not_a_real_full_date_makes_the_page_new(self):
        for bad in ("2026-02-99", "2026-01-01garbage", "2026-13-01", "Dec 1, 2026", "", "2026-1-1"):
            self.assertTrue(any("no picture" in p for p in rc.problems(page("<p>Hi</p>", created=bad))), bad)
        for bad in ("2026-12-01T99:99", "2026-12-01T24:00", "2026-12-01T10:61", "2026-12-01T10:00:00+99:00",
                    "2026-12-01T10:00:00-08:99", "2026-12-01T10", "2026-12-01Z"):
            self.assertTrue(any("no picture" in p for p in rc.problems(page("<p>Hi</p>", created=bad))), bad)
        for old in ("2026-12-01", "2026-12-01T10:00:00-08:00", "2026-12-15 09:30", "2026-12-01T10:00:00.25Z"):
            self.assertEqual(rc.problems(page("<p>Hi</p>", created=old)), [], old)

    def test_a_page_with_no_kind_is_a_report_and_needs_decisions(self):
        body = PICTURE + BACKGROUND
        no_kind = page(body, created=NEW).replace('<meta name="report:kind" content="plan">', "")
        self.assertNotIn("report:kind", no_kind)
        found = rc.problems(no_kind)
        self.assertEqual(len(found), 1)
        self.assertIn("no decisions section", found[0])
        empty_kind = page(body, created=NEW, kind=" ")
        self.assertIn("no decisions section", rc.problems(empty_kind)[0])

    def test_meta_and_markup_are_read_in_any_attribute_order_quote_style_and_case(self):
        morning = ("<html><head><META content='morning' name='report:kind'><meta content=2026-12-16 name=report:created>"
                   "</head><body><p>Hi</p></body></html>")
        self.assertEqual(rc.problems(morning), [])  # exempt kind, content before name, single quotes
        old = ('<html><head><meta content="2026-12-01" name="report:created"><meta content="plan" name="report:kind">'
               "</head><body><p>Hi</p></body></html>")
        self.assertEqual(rc.problems(old), [])  # an old page stays old
        full = ("<html><head><meta content='status' name='report:kind'><meta content='2026-12-16' name='report:created'>"
                "</head><body><SECTION class=x data-part='background'><p>" + "The worker turns each episode into text. " * 7
                + "</p></SECTION><ul id=a class='wide bars'><li>a</li><li>b</li></ul></body></html>")
        self.assertEqual(rc.problems(full), [])

    def test_text_in_script_style_and_comments_is_not_background_or_a_picture(self):
        filler = "word " * 60
        fake = page('<section data-part="background"><script>' + filler + "</script><style>" + filler + "</style><!-- "
                    + filler + ' <ul class="bars"></ul> --><p>Short.</p></section>', created=NEW, kind="status")
        found = rc.problems(fake)
        self.assertTrue(any("no picture" in p for p in found))
        self.assertTrue(any("no background" in p for p in found))

    def test_only_a_real_decision_card_counts_as_a_decision(self):
        body = PICTURE + BACKGROUND
        fake = page(body + '<span class="card ask" data-choices="A|B"></span>', created=NEW)
        self.assertTrue(any("no decisions section" in p for p in rc.problems(fake)))
        real = page(body + GOOD, created=NEW)
        self.assertEqual(rc.problems(real), [])

    def test_empty_picture_and_empty_choice_card_do_not_count(self):
        empty = page('<ul class="bars"></ul><figure class="chart"><svg role="img"></svg></figure>' + BACKGROUND,
                     created=NEW, kind="status")
        self.assertTrue(any("no picture" in p for p in rc.problems(empty)))
        hollow = page(PICTURE + BACKGROUND + '<section data-part="decisions"><div class="card choice"></div></section>',
                      created=NEW)
        self.assertTrue(any("no decisions section" in p for p in rc.problems(hollow)))
        split = page(PICTURE + BACKGROUND + '<section data-part="decisions"><div class="card choice"></div></section>'
                     '<section data-part="decisions"><p>' + "word " * 30 + "</p></section>", created=NEW)
        self.assertTrue(any("no decisions section" in p for p in rc.problems(split)))  # card and words in different sections
        outside = page(PICTURE + BACKGROUND + '<div class="card choice"><p>' + "word " * 30 + "</p></div>", created=NEW)
        self.assertTrue(any("no decisions section" in p for p in rc.problems(outside)))  # a card outside a decisions section
        nested = page(PICTURE + BACKGROUND + '<section data-part="decisions"><div class="card choice"><div><p>'
                      + "word " * 6 + "</p></div><p>" + "word " * 6 + "</p></div></section>", created=NEW)
        self.assertEqual(rc.problems(nested), [])  # nested tags inside the card are counted as the card's text

    def test_the_one_switch_turns_the_rules_off_for_every_page(self):
        undated = "<html><body><p>Hi</p></body></html>"
        builder_date = page("<p>Hi</p>", created="Dec 15, 2026")
        self.assertTrue(rc.thin_problems(undated) and rc.thin_problems(builder_date) and rc.thin_problems(undated, always=True))
        rc.THIN_ON = False
        try:
            for case in (undated, builder_date, page("<p>Hi</p>", created=NEW)):
                self.assertEqual(rc.thin_problems(case), [])
                self.assertEqual(rc.thin_problems(case, always=True), [])
            self.assertTrue(rc.problems(page('<div class="card ask" data-choices="Yes|No"><h3>Go?</h3></div>')))  # cards stay on
        finally:
            rc.THIN_ON = True

    def test_full_new_page_passes(self):
        self.assertEqual(rc.problems(page(PICTURE + BACKGROUND + CHOICE, created=NEW)), [])

    def test_each_missing_part_is_named(self):
        full = PICTURE + BACKGROUND + CHOICE
        for drop, word in ((PICTURE, "no picture"), (BACKGROUND, "no background"), (CHOICE, "no decisions")):
            found = rc.problems(page(full.replace(drop, ""), created=NEW))
            self.assertEqual(len(found), 1, found)
            self.assertIn(word, found[0])
        short = BACKGROUND.replace("The worker turns each episode into text. " * 7, "Too short.")
        self.assertIn("no background", "\n".join(rc.problems(page(PICTURE + short + CHOICE, created=NEW))))
        wrong = BACKGROUND.replace("background", "notes")
        self.assertIn("no background", "\n".join(rc.problems(page(PICTURE + wrong + CHOICE, created=NEW))))

    def test_what_counts_as_a_picture(self):
        def thin(body):
            return [p for p in rc.problems(page(body + BACKGROUND, created=NEW, kind="status")) if "picture" in p]
        self.assertEqual(thin('<figure class="chart"><svg viewBox="0 0 1 1"><rect width="1" height="1"/></svg></figure>'), [])
        self.assertEqual(thin('<svg role="img" aria-label="x"><path d="M0 0L1 1"/></svg>'), [])
        self.assertEqual(thin('<div class="wide split"><i>Download</i><i></i></div>'), [])
        self.assertEqual(thin('<div class="flow"><div><h3>a</h3></div><div><h3>b</h3></div></div>'), [])
        self.assertEqual(thin('<ol class="timeline"><li>a</li><li>b</li></ol>'), [])
        self.assertTrue(thin('<svg viewBox="0 0 1 1"><rect width="1" height="1"/></svg>'))  # an icon is not a chart
        for hollow in ('<div class="bars"><span></span></div>', '<ul class="bars"><li></li><li></li></ul>',
                       '<ul class="bars"><li>one</li></ul>', '<figure class="chart"><svg><g></g><text>x</text></svg></figure>',
                       '<div class="flow"><div></div><div></div></div>'):
            self.assertTrue(thin(hollow), hollow)
        self.assertEqual(thin('<div class="bars"><div class="bars"><i>a</i></div><i>b</i></div>'), [])  # nested same tag
        self.assertTrue(thin('<ol class="steps"><li>x</li></ol><table><tr><td>1</td></tr></table><div class="stat">3</div>'))
        self.assertTrue(thin("<style>.bars{}</style><script>var a='class=\"bars\"'</script>"))
        self.assertTrue(thin('<div class="crossbars"></div>'))

    def test_morning_is_exempt(self):
        self.assertEqual(rc.problems(page("<p>Hi</p>", created=NEW, kind="morning")), [])

    def test_decisions_in_each_of_the_three_ways(self):
        base = PICTURE + BACKGROUND
        def found(body, extra=""):
            return [p for p in rc.problems(page(base + body, created=NEW, extra=extra)) if "decisions" in p]
        self.assertTrue(found(""))
        self.assertTrue(found(CHOICE.replace(' data-part="decisions"', "")))  # no part: not a decisions section
        self.assertTrue(found('<section data-part="decisions"><h2>D</h2><p>Nothing yet.</p></section>'))
        self.assertEqual(found(CHOICE), [])                                    # (a) a choices card in the section
        self.assertEqual(found(GOOD), [])                                      # (b) a decision card anywhere
        self.assertEqual(found("", '<meta name="report:decisions" content="none: this page only reports a status">'), [])  # (c)
        self.assertTrue(found("", '<meta name="report:decisions" content="none: nothing">'))
        self.assertTrue(found("", '<meta name="report:decisions" content="yes">'))
        message = found("")[0]
        for word in ("part: decisions", "decision card", "report:decisions"):
            self.assertIn(word, message)

    def test_status_needs_picture_and_background_but_not_decisions(self):
        self.assertEqual(rc.problems(page(PICTURE + BACKGROUND, created=NEW, kind="status")), [])
        self.assertTrue(rc.problems(page(BACKGROUND, created=NEW, kind="status")))

    def test_enqueue_refuses_a_thin_new_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp, "page.html")
            src.write_text(page("<p>Hi</p>", created=NEW))
            env = dict(os.environ, REPORTS_SPOOL_DIR=str(pathlib.Path(tmp, "spool")))
            run = subprocess.run([str(HERE / ".." / "bin" / "report-queue"), "enqueue", "demo", "x", str(src)],
                                 env=env, capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("no picture", run.stderr)
            self.assertFalse(pathlib.Path(tmp, "spool", "pending").exists())

    def test_enqueue_lets_a_slug_from_before_the_rules_republish(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp, "page.html")
            src.write_text(page("<p>Hi</p>", created=NEW))
            delivered = pathlib.Path(tmp, "spool", "delivered")
            delivered.mkdir(parents=True)
            (delivered / ("a" * 32 + ".json")).write_text(
                '{"repo": "demo", "slug": "x", "state": "delivered", "created_pt": "2026-12-01T10:00:00-08:00", '
                '"delivered_at": "2026-12-01T18:05:00+00:00"}')
            # asked for before the day, first delivered on the day (07:59 UTC Dec 16 is still Dec 15 in LA; 08:01 is not)
            (delivered / ("c" * 32 + ".json")).write_text(
                '{"repo": "demo", "slug": "late", "state": "delivered", "created_pt": "2026-12-15T23:50:00-08:00", '
                '"delivered_at": "2026-12-16T08:01:00+00:00"}')
            (delivered / ("d" * 32 + ".json")).write_text(
                '{"repo": "demo", "slug": "pending", "state": "pending", "created_pt": "2026-12-01T10:00:00-08:00"}')
            (delivered / ("e" * 32 + ".json")).write_text(
                '{"repo": "demo", "slug": "edge", "state": "delivered", "created_pt": "2026-12-15T23:50:00-08:00", '
                '"delivered_at": "2026-12-16T07:59:00+00:00"}')
            (delivered / ("b" * 32 + ".json")).write_text("not json")
            env = dict(os.environ, REPORTS_SPOOL_DIR=str(pathlib.Path(tmp, "spool")))
            queue = str(HERE / ".." / "bin" / "report-queue")
            other = subprocess.run([queue, "enqueue", "demo", "y", str(src)], env=env, capture_output=True, text=True)
            self.assertEqual(other.returncode, 1)  # another slug is new: refused
            self.assertIn("no picture", other.stderr)
            same = subprocess.run([queue, "enqueue", "demo", "x", str(src)], env=env, capture_output=True, text=True)
            self.assertNotIn("the page is thin", same.stderr)
            for slug in ("late", "pending"):  # not delivered before the day: new, refused
                run = subprocess.run([queue, "enqueue", "demo", slug, str(src)], env=env, capture_output=True, text=True)
                self.assertEqual(run.returncode, 1, slug)
                self.assertIn("the page is thin", run.stderr, slug)
            edge = subprocess.run([queue, "enqueue", "demo", "edge", str(src)], env=env, capture_output=True, text=True)
            self.assertNotIn("the page is thin", edge.stderr)  # delivered Dec 15, 11:59 PM LA time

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


class Default(unittest.TestCase):  # R-64
    ALLOWED = (GOOD.replace('data-choices="Keep it|Drop it">', 'data-choices="Keep it|Pause it" data-default="allowed">')
               .replace("<dt>Drop it</dt>", "<dt>Pause it</dt>").replace("It costs nothing to keep.", "It helps the test.")
               .replace("The widget leaves the page.", "The widget hides for now.")
               .replace("Add it back in one edit.", "Show it again in one edit."))

    def test_an_allowed_default_passes(self):
        self.assertEqual(rc.problems(page(self.ALLOWED)), [])

    def test_never_subjects_and_a_recommendation_that_is_not_first_are_refused(self):
        bad = self.ALLOWED.replace("The demo widget on the test page.", "Delete the demo widget data.")
        self.assertIn('names "Delete"', "\n".join(rc.problems(page(bad))))
        second = self.ALLOWED.replace("<b>Keep it.</b> It helps the test.", "<b>Pause it.</b> Less to keep.")
        self.assertIn("exactly", "\n".join(rc.problems(page(second))))

    def test_the_recommendation_must_be_exactly_the_first_choice(self):  # reviewer, PR 109: "A|Approve"
        card = (self.ALLOWED.replace('data-choices="Keep it|Pause it"', 'data-choices="Keep|Keep it"')
                .replace("<dt>Pause it</dt>", "<dt>Keep</dt>").replace("Keep the demo widget on the test page?</h3>",
                "Keep the demo widget on the test page?</h3>"))
        self.assertIn("exactly", "\n".join(rc.problems(page(card))))

    def test_a_delete_named_anywhere_in_the_card_blocks_the_default(self):
        bad = self.ALLOWED.replace("The widget hides for now.", "Remove old backups of the widget.")
        self.assertIn('names "Remove"', "\n".join(rc.problems(page(bad))))

    def test_publish_and_donate_block_the_default(self):  # reviewer, PR 117
        for words in ("Publish the website today.", "Donate the widget to a charity."):
            bad = self.ALLOWED.replace("The widget hides for now.", words)
            self.assertIn("never default", "\n".join(rc.problems(page(bad))))

    def test_inflected_prohibited_actions_are_refused(self):
        for words in ("Deleting old backups.", "Paying the vendor.", "Removing old backups."):
            with self.subTest(words=words):
                bad = self.ALLOWED.replace("The widget hides for now.", words)
                self.assertIn("never default", "\n".join(rc.problems(page(bad))))

if __name__ == "__main__":
    unittest.main()
