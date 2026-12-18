import importlib.machinery
import importlib.util
import json
import os
import pathlib
import stat
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent


def load(state_dir):
    os.environ["XDG_STATE_HOME"] = state_dir
    loader = importlib.machinery.SourceFileLoader("report_alarm", str(HERE / ".." / "bin" / "report-alarm"))
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("report_alarm", loader))
    loader.exec_module(mod)
    return mod


def script(path, body):
    path.write_text("#!/bin/sh\n" + body)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)


class Alarm(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.environ.update, REPORT_ALARM=os.environ.get("REPORT_ALARM", "off"))  # other tests set it
        os.environ.pop("REPORT_ALARM", None)
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        self.log = self.dir / "gh.log"
        os.environ["GITHUB_APP_TOKEN_BIN"] = script(self.dir / "tok", "echo tok\n")
        self.mod = load(str(self.dir))

    def tearDown(self):
        self.tmp.cleanup()

    def gh(self, listed="[]", create_rc=0):
        os.environ["GH_BIN"] = script(self.dir / "gh", f"""echo "$@" >> {self.log}
case "$2" in list) echo '{listed}';; create) exit {create_rc};; esac
""")

    def calls(self):
        text = self.log.read_text() if self.log.exists() else ""
        return [l for l in text.splitlines() if l.startswith("issue ")]  # a body spans lines

    def test_first_failure_opens_one_issue_then_cools_down(self):
        self.gh()
        self.assertEqual(self.mod.raise_alarm("morning", "exit 4", now=1000), "made")
        self.assertEqual(self.mod.raise_alarm("morning", "exit 4", now=2000), "cooling")
        self.assertEqual(len(self.calls()), 2)  # one list, one create
        self.assertIn("Alarm: morning is failing", self.calls()[1])

    def test_open_issue_blocks_a_second(self):
        self.gh(listed='[{"title": "Alarm: morning is failing"}]')
        self.assertEqual(self.mod.raise_alarm("morning", "exit 4", now=1000), "exists")
        self.assertEqual(len(self.calls()), 1)

    def test_threshold_waits_for_repeats(self):
        self.gh()
        self.assertEqual(self.mod.raise_alarm("publisher", "x", threshold=3, now=1000), "waiting")
        self.assertEqual(self.mod.raise_alarm("publisher", "x", threshold=3, now=2000), "waiting")
        self.assertEqual(self.mod.raise_alarm("publisher", "x", threshold=3, now=3000), "made")
        self.assertEqual(self.mod.raise_alarm("publisher", "x", threshold=3, now=10000 + 7200), "waiting")

    def test_failed_attempt_is_tried_again_after_15_minutes(self):
        self.gh(create_rc=1)
        self.assertEqual(self.mod.raise_alarm("reply-push", "x", now=1000), "failed")
        self.assertEqual(self.mod.raise_alarm("reply-push", "x", now=1500), "cooling")
        self.assertEqual(self.mod.raise_alarm("reply-push", "x", now=2000), "failed")
        self.assertEqual(len(self.calls()), 4)

    def test_no_token_is_a_failed_attempt_not_a_crash(self):
        os.environ["GITHUB_APP_TOKEN_BIN"] = script(self.dir / "tok", "exit 1\n")
        self.gh()
        self.assertEqual(self.mod.raise_alarm("morning", "x", now=1000), "failed")
        self.assertEqual(self.calls(), [])

    def test_public_text_is_plain(self):
        self.assertEqual(self.mod.clean("exit 4 /home/me/secret?token=abc\n"), "exit 4 /home/me/secret token abc")
        self.assertEqual(self.mod.clean("!!!"), "no reason given")


if __name__ == "__main__":
    unittest.main()
