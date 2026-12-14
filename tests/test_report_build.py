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
       "sections": [{"title": "S", "blocks": [
           {"text": "Plain **bold** [link](https://example.com) <script>"},
           {"decision": DECISION},
           {"bars": {"title": "Cost", "unit": "$", "items": [{"label": "x", "value": 2}, {"label": "y", "value": 4}]}},
           {"slider": {"label": "Calls", "name": "calls", "min": 0, "max": 10, "value": 5,
                       "show": "max(0, calls * 2 - 3)", "readout": "Saves {} a day"}},
           {"line": {"title": "Trend", "points": [["a", 1], ["b", 3]], "target": 2}},
           {"steps": [{"text": "One", "state": "done"}, "Two"]}]}],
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
        self.assertIn("<b>$4</b>", page)
        self.assertIn('id="s1-out">Saves <b>7</b> a day', page)  # 5*2-3, the first value in the markup
        self.assertIn("v=>Math.max(0.0, v * 2.0 - 3.0)", page)
        self.assertIn("target 2", page)
        self.assertEqual(page.count("<script>"), 1)

    def test_no_slider_no_script(self):
        src = copy.deepcopy(SRC)
        src["sections"][0]["blocks"] = [{"text": "x"}]
        self.assertNotIn("<script", rb.build(src))

    def test_errors_name_the_bad_field(self):
        self.bad(lambda s: s.update(kind="memo"), "kind")
        self.bad(lambda s: s["sections"][0]["blocks"][2]["bars"]["items"][1].update(value="4"),
                 "sections[0].blocks[2].bars.items[1].value")
        self.bad(lambda s: s["sections"][0]["blocks"].append({"chart": {}}), "sections[0].blocks[6]")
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


if __name__ == "__main__":
    unittest.main()
