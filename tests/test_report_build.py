import copy
import importlib.machinery
import importlib.util
import pathlib
import re
import unittest

import json

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("report_build", str(HERE / ".." / "bin" / "report-build"))
rb = importlib.util.module_from_spec(importlib.util.spec_from_loader("report_build", loader))
loader.exec_module(rb)
_check = importlib.machinery.SourceFileLoader("report_check", str(HERE / ".." / "bin" / "report-check"))
rc = importlib.util.module_from_spec(importlib.util.spec_from_loader("report_check", _check))
_check.exec_module(rc)

DECISION = {"question": "Pick a demo plan now?", "about": "The demo plan for the test page.",
            "why_now": "The next demo step waits on it.",
            "choices": [{"label": "A", "result": "The demo keeps plan A."}, {"label": "B", "result": "The demo moves to plan B."}],
            "recommended": "B", "why": "B is the cheaper demo plan.", "if_no_answer": "The demo keeps plan A.",
            "undo": "Pick again at any time."}

SRC = {"kind": "plan", "repo": "demo", "ticket": "T", "date": "Dec 10, 2026", "title": "A <title>",
       "summary": "One answer.", "stats": [{"n": 3, "label": "a"}, {"n": "$1", "label": "b"}],
       "sections": [{"title": "S", "part": "background", "blocks": [
           {"text": "Plain **bold** [link](https://example.com) <script>"},
           {"decision": DECISION},
           {"bars": {"title": "Cost", "unit": "$", "items": [{"label": "x", "value": 2}, {"label": "y", "value": 4}]}},
           {"slider": {"label": "Calls", "name": "calls", "min": 0, "max": 10, "value": 5,
                       "show": "max(0, calls * 2 - 3)", "readout": "Saves {} a day"}},
           {"line": {"title": "Trend", "points": [["a", 1], ["b", 3]], "target": 2}},
           {"steps": [{"text": "One", "state": "done"}, "Two"]},
           {"text": "The demo worker turns each episode into text. " * 6}]}],
       "footer": {"author": "Claude", "unverified": ["x"]}}


class Build(unittest.TestCase):
    def bad(self, change, path):
        src = copy.deepcopy(SRC)
        change(src)
        with self.assertRaises(rb.Bad) as err:
            rb.build(src)
        self.assertTrue(str(err.exception).startswith(path), str(err.exception))

    def test_page_has_meta_escaped_text_and_parts(self):
        page = rb.build(copy.deepcopy(SRC))
        self.assertIn('<meta name="report:kind" content="plan">', page)
        self.assertIn('<meta name="report:summary" content="One answer.">', page)
        self.assertIn("<title>A &lt;title&gt;</title>", page)
        self.assertIn("<strong>bold</strong>", page)
        self.assertIn('<a href="https://example.com">link</a>', page)
        self.assertNotIn("<script> ", page)
        self.assertIn('&lt;script&gt;', page)
        self.assertIn('<div class="card ask" data-choices="B|A"><h3>Pick a demo plan now?</h3><dl class="brief">', page)  # recommended first
        self.assertEqual(rc.problems(page), [])  # the builder's card passes the publish check
        self.assertIn('<section data-part="background">', page)
        self.assertIn("<b>$4</b>", page)
        self.assertIn('id="s1-out">Saves <b>7</b> a day', page)  # 5*2-3, the first value in the markup
        self.assertIn("v=>Math.max(0.0, v * 2.0 - 3.0)", page)
        self.assertIn("target 2", page)
        self.assertEqual(page.count("<script>"), 1)

    def test_no_slider_no_script(self):
        src = copy.deepcopy(SRC)
        src["sections"][0]["blocks"] = [{"text": "x"}, {"decision": DECISION}, {"bars": SRC["sections"][0]["blocks"][2]["bars"]},
                                        {"text": "The demo worker turns each episode into text. " * 6}]
        self.assertNotIn("<script", rb.build(src))

    def test_errors_name_the_bad_field(self):
        self.bad(lambda s: s.update(kind="memo"), "kind")
        self.bad(lambda s: s["sections"][0]["blocks"][2]["bars"]["items"][1].update(value="4"),
                 "sections[0].blocks[2].bars.items[1].value")
        self.bad(lambda s: s["sections"][0]["blocks"].append({"chart": {}}), "sections[0].blocks[7]")
        self.bad(lambda s: s["sections"][0]["blocks"][1]["decision"].update(recommended="C"),
                 "sections[0].blocks[1].decision.recommended")
        self.bad(lambda s: s["sections"][0]["blocks"][1]["decision"].update(choices=["A", "B"]),
                 "sections[0].blocks[1].decision.choices[0]")
        self.bad(lambda s: s["sections"][0]["blocks"][1]["decision"].update(undo="unknown"),
                 "sections[0].blocks[1].decision.undo")
        self.bad(lambda s: s["sections"][0]["blocks"][1]["decision"].pop("why_now"),
                 "sections[0].blocks[1].decision.why_now")
        self.bad(lambda s: s["sections"][0]["blocks"][1]["decision"].update(question="Pick?"),
                 "sections[0].blocks[1].decision.question")

    def test_formula_allows_only_the_input_numbers_and_min_max(self):
        for f in ("calls + alert(1)", "calls.constructor", "this", "calls ** 2 ; x", "round(calls)",
                  "calls // 2", "calls / * 2", "2 3", "(calls, 2)", "calls ** 2", "min(calls)", "calls / 0"):
            self.bad(lambda s, f=f: s["sections"][0]["blocks"][3]["slider"].update(show=f),
                     "sections[0].blocks[3].slider.show")

    def test_formula_page_and_build_agree(self):
        src = copy.deepcopy(SRC)
        src["sections"][0]["blocks"][3]["slider"]["show"] = "calls - -01 * (2 - calls) / 004.0"
        page = rb.build(src)
        self.assertIn("v=>v - (-1.0) * (2.0 - v) / 4.0", page)
        self.assertIn('id="s1-out">Saves <b>4.25</b>', page)  # 5 - (-1)*(2-5)/4 = 5 - 0.75

    def test_small_and_huge_literals(self):
        src = copy.deepcopy(SRC)
        src["sections"][0]["blocks"][3]["slider"]["show"] = "calls * 0.0000025"
        self.assertIn("v * 2.5e-06", rb.build(src))  # exact in the page, not rounded to 0
        self.bad(lambda s: s["sections"][0]["blocks"][3]["slider"].update(show="min(calls, " + "9" * 400 + ")"),
                 "sections[0].blocks[3].slider.show")

    def test_numbers_print_without_exponent_and_bad_state_is_named(self):
        self.assertEqual(rb.fmt(1234567), "1234567")
        self.assertEqual(rb.fmt(0.1 + 0.2), "0.3")
        self.bad(lambda s: s["sections"][0]["blocks"][5]["steps"][0].update(state=["x"]),
                 "sections[0].blocks[5].steps[0].state")
        self.bad(lambda s: s["sections"][0]["blocks"][3]["slider"].update(value=4.5),
                 "sections[0].blocks[3].slider.value")

    def test_example_source_builds(self):
        path = HERE / ".." / "template" / "source.yaml"
        try:
            src = rb.load(str(path))
        except SystemExit:
            self.skipTest("no PyYAML in this python")
        self.assertIn("report:kind", rb.build(src))


COLUMNS = {"title": "Used space", "source": "GB, from `df`", "max": {"value": 100, "label": "100 full"},
           "target": {"value": 60, "label": "alarm 60"},
           "items": [{"label": "Start", "value": 80, "state": "old"}, {"label": "Old images", "value": 50},
                     {"label": "After", "value": 40, "state": "planned"}]}
DIAGRAM = {"title": "Before and after", "panels": [
    {"title": "Before", "left": [{"id": "a", "label": "App"}, {"id": "b", "label": "Backup", "note": "checks it"}],
     "right": [{"label": "Main disk", "items": [{"id": "f", "label": "Folder", "note": "18 GB", "state": "bad"}]},
               {"label": "SSD", "note": "not used"}],
     "arrows": [{"from": "a", "to": "f"}, {"from": "b", "to": "f"}]},
    {"title": "After", "left": [{"id": "a", "label": "App"}],
     "right": [{"label": "Main disk", "items": [{"id": "f", "label": "Folder", "state": "empty"}]},
               {"label": "SSD", "items": [{"id": "d", "label": "Data", "state": "good"}]}],
     "arrows": [{"from": "a", "to": "f"}, {"from": "f", "to": "d", "label": "mount", "note": "each start"}]}]}
CHOICES = [{"title": "Raise the limit", "not_chosen": "Turn off live watching.", "why": "That delays new media.",
            "undo": "Delete one settings file."}]


class Visual(unittest.TestCase):
    def page(self, *blocks):
        src = copy.deepcopy(SRC)
        src["kind"] = "status"  # a status page needs a picture and a background, not decisions
        src["sections"] = [{"title": "S", "blocks": list(blocks)},
                           {"title": "B", "part": "background", "blocks": [
                               {"text": "The demo worker turns each episode into text. " * 6},
                               {"bars": {"title": "Cost", "items": [{"label": "x", "value": 2}, {"label": "y", "value": 4}]}}]}]
        return rb.build(src)

    def bad(self, block, path):
        with self.assertRaises(rb.Bad) as err:
            self.page(block)
        self.assertTrue(str(err.exception).startswith(path), str(err.exception))

    def test_columns_build_with_aria_label_and_one_style_block(self):
        page = self.page({"columns": COLUMNS}, {"columns": COLUMNS})
        self.assertEqual(page.count("<style>"), 1)  # two charts, one style block
        self.assertIn('<figure class="chart">', page)
        self.assertIn('class="bar-old"', page)
        self.assertIn('class="bar-now"', page)
        self.assertIn('class="bar-next"', page)
        self.assertIn('class="target"', page)
        aria = re.search(r'aria-label="([^"]+)"', page).group(1)
        self.assertIn("Start 80, Old images 50, After 40 (planned).", aria)
        self.assertIn("alarm 60: 60.", aria)
        self.assertIn(">Old</text>", page)  # a label over 9 characters wraps to two lines
        self.assertIn(">images</text>", page)
        self.assertEqual(rc.problems(page), [])

    def test_no_visual_block_no_style_block(self):
        self.assertNotIn("<style>", rb.build(copy.deepcopy(SRC)))

    def test_columns_errors_name_the_bad_field(self):
        base = "sections[0].blocks[0].columns"
        for change, path in ((lambda c: c["items"][1].update(value="5"), base + ".items[1].value"),
                             (lambda c: c["items"][0].update(state="soon"), base + ".items[0].state"),
                             (lambda c: c.update(max=10), base + ".max"),
                             (lambda c: c["target"].update(label=""), base + ".target.label"),
                             (lambda c: c.pop("items"), base + ".items")):
            c = copy.deepcopy(COLUMNS)
            change(c)
            self.bad({"columns": c}, path)

    def test_diagram_builds_with_arrows_aria_label_and_one_style_block(self):
        page = self.page({"diagram": DIAGRAM}, {"diagram": DIAGRAM})
        self.assertEqual(page.count("<style>"), 1)
        self.assertEqual(page.count("<marker "), 2)  # one arrowhead definition for each diagram, with its own id
        self.assertIn('id="ah1"', page)
        self.assertIn('id="ah2"', page)
        for cls in ("d-box", "d-disk", "d-full", "d-ok", "d-empty", "d-arrow"):
            self.assertIn(f'class="{cls}"', page)
        self.assertEqual(page.count('class="d-arrow"'), 8)  # 4 arrows, 2 diagrams
        aria = re.search(r'aria-label="([^"]+)"', page).group(1)
        self.assertIn("Before: Main disk holds Folder (bad)", aria)
        self.assertIn("Folder points to Data (mount)", aria)
        self.assertIn(">mount</text>", page)

    def test_diagram_errors_name_the_bad_field(self):
        base = "sections[0].blocks[0].diagram.panels[1]"
        for change, path in ((lambda d: d["panels"][1]["arrows"][0].update(to="zzz"), base + ".arrows[0].to"),
                             (lambda d: d["panels"][1]["right"][0]["items"][0].update(state="red"), base + ".right[0].items[0].state"),
                             (lambda d: d["panels"][1]["right"][0]["items"][0].update(state=["bad"]), base + ".right[0].items[0].state"),
                             (lambda d: d["panels"][1]["right"][0]["items"][0].update(state={"a": 1}), base + ".right[0].items[0].state"),
                             (lambda d: d["panels"][1]["left"][0].update(id="d"), base + ".right[1].items[0].id"),
                             (lambda d: d["panels"][1]["arrows"][0].update(label="x"), base + ".arrows[0].label"),
                             (lambda d: d["panels"][1]["arrows"][1].update(to="a"), base + ".arrows[1]"),
                             (lambda d: d["panels"].append(d["panels"][0]) or d["panels"].append(d["panels"][0]),
                              "sections[0].blocks[0].diagram.panels")):
            d = copy.deepcopy(DIAGRAM)
            change(d)
            self.bad({"diagram": d}, path)

    def test_choices_build_as_cards_with_a_dl_and_one_style_block(self):
        page = self.page({"choices": CHOICES})
        self.assertEqual(page.count("<style>"), 1)
        self.assertIn('<div class="card choice"><h3>Raise the limit</h3><dl class="picks">', page)
        self.assertIn("<dt>Not chosen</dt><dd>Turn off live watching.</dd><dt>Why</dt>", page)
        self.assertIn("<dt>Undo</dt>", page)
        self.assertNotIn("data-choices", page)  # a decision already made does not ask the owner

    def test_choices_need_not_chosen_and_why(self):
        for key in ("not_chosen", "why"):
            c = copy.deepcopy(CHOICES)
            c[0].pop(key)
            self.bad({"choices": c}, f"sections[0].blocks[0].choices[0].{key}")
        c = copy.deepcopy(CHOICES)
        c[0]["why"] = "n/a"
        self.bad({"choices": c}, "sections[0].blocks[0].choices[0].why")

    def test_side_puts_the_picture_beside_the_text(self):
        page = self.page({"side": {"visual": {"columns": COLUMNS}, "blocks": [{"text": "Beside it."}, {"choices": CHOICES}]}})
        self.assertRegex(page, r'<div class="side"><figure class="chart">.*</figure><div><p>Beside it\.</p>')
        self.assertIn(".side{display:grid", page)
        self.assertEqual(page.count("<style>"), 1)

    def test_side_errors_name_the_bad_field(self):
        p = "sections[0].blocks[0].side"
        self.bad({"side": {"visual": {"text": "x"}, "blocks": [{"text": "y"}]}}, p + ".visual")
        self.bad({"side": {"visual": {"columns": COLUMNS}, "blocks": [{"side": {}}]}}, p + ".blocks[0]")
        bad = copy.deepcopy(COLUMNS)
        bad["items"][0]["value"] = "x"
        self.bad({"side": {"visual": {"columns": bad}, "blocks": [{"text": "y"}]}}, p + ".visual.columns.items[0].value")

    def test_hue_and_finished_work_template(self):
        src = copy.deepcopy(SRC)
        src["hue"] = 205
        self.assertIn(":root{--hue:205;--shift:0}", rb.build(src))
        src["hue"] = 400
        with self.assertRaises(rb.Bad) as err:
            rb.build(src)
        self.assertTrue(str(err.exception).startswith("hue"))
        try:
            tpl = rb.load(str(HERE / ".." / "template" / "finished-work.yaml"))
        except SystemExit:
            self.skipTest("no PyYAML in this python")
        page = rb.build(tpl)
        self.assertEqual(page.count("<style>"), 2)  # the hue and the visual blocks
        self.assertEqual(page.count("<svg"), 2)
        self.assertEqual(rc.problems(page), [])


class Thin(unittest.TestCase):
    """Parts, the decisions meta tag and the thin-page check (owner decision, Dec 15, 2026; bin/report-check)."""
    bad = Build.bad

    def test_part_writes_data_part_and_a_bad_part_names_the_path(self):
        page = rb.build(copy.deepcopy(SRC))
        self.assertEqual(page.count("<section data-part="), 1)
        self.assertIn('<section data-part="background">', page)
        src = copy.deepcopy(SRC)
        src["sections"].append({"title": "D", "part": "decisions", "blocks": [{"text": "x"}]})
        self.assertIn('<section data-part="decisions">', rb.build(src))
        self.bad(lambda s: s["sections"][0].update(part="notes"), "sections[0].part")

    def test_decisions_none_writes_the_meta_tag_and_is_validated(self):
        src = copy.deepcopy(SRC)
        src["kind"], src["decisions"] = "status", "none: this page only reports a status"
        src["sections"][0]["blocks"] = [b for b in src["sections"][0]["blocks"] if "decision" not in b]
        self.assertIn('<meta name="report:decisions" content="none: this page only reports a status">', rb.build(src))
        self.bad(lambda s: s.update(decisions="none: no"), "decisions")
        self.bad(lambda s: s.update(decisions="yes"), "decisions")

    def test_builder_refuses_a_thin_source_whatever_its_date(self):
        def thin(change, word):
            src = copy.deepcopy(SRC)
            src["date"] = "2026-12-01"  # an old date: the builder still checks
            change(src)
            with self.assertRaises(rb.Bad) as err:
                rb.build(src)
            self.assertIn(word, str(err.exception))
        thin(lambda s: s["sections"][0].update(blocks=[b for b in s["sections"][0]["blocks"] if not {"bars", "line"} & set(b)]),
             "no picture")
        thin(lambda s: s["sections"][0].pop("part"), "no background section")
        thin(lambda s: (s.update(kind="review"), s["sections"][0]["blocks"].remove({"decision": DECISION})), "no decisions section")

    def test_every_template_source_builds(self):
        try:
            sources = sorted((HERE / ".." / "template").glob("*.yaml"))
            self.assertTrue(sources)
            for path in sources:
                rb.build(rb.load(str(path)))
        except SystemExit:
            self.skipTest("no PyYAML in this python")


class Default(unittest.TestCase):  # R-64
    def test_allowed_marks_the_card_and_names_the_default(self):
        src = copy.deepcopy(SRC)
        src["sections"][0]["blocks"][1]["decision"]["default"] = "allowed"
        page = rb.build(src)
        self.assertIn('<div class="card ask" data-choices="B|A" data-default="allowed">', page)
        self.assertIn("After 3 days with no answer I take <b>B</b>.", page)
        self.assertEqual(rc.problems(page), [])
        self.assertNotIn("data-default", rb.build(copy.deepcopy(SRC)))  # no field: never

    def test_default_must_be_allowed_or_never(self):
        src = copy.deepcopy(SRC)
        src["sections"][0]["blocks"][1]["decision"]["default"] = "yes"
        with self.assertRaises(rb.Bad) as err:
            rb.build(src)
        self.assertTrue(str(err.exception).startswith("sections[0].blocks[1].decision.default"))

if __name__ == "__main__":
    unittest.main()
