"""A page with no /_/tokens.css link is published with the design stylesheet."""
import os
import json
import runpy
from concurrent.futures import ThreadPoolExecutor
import shutil
import stat
import subprocess
import tempfile
import unittest

os.environ["REPORT_ALARM"] = "off"  # bin/report-alarm must not open real issues from a test

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
REPORT = os.path.join(ROOT, "bin", "report")
GIT_ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

# A visual-explainer page: kit.css in <head>, no /_/tokens.css (the case bin/report used to refuse).
EXPLAINER = """<!doctype html>
<html lang="en" data-register="ink">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="report:created" content="2026-12-01">
<title>How the queue works</title>
<link rel="stylesheet" href="kit.css" data-ve-kit>
<style>body{margin:0}</style>
</head>
<body><main>
<header><h1>How the queue works</h1><p class="lede">One job, then the next.</p></header>
<section><h2>The path</h2><p>The page links kit.css only.</p></section>
</main></body></html>
"""


class PublishStylesheet(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.content = os.path.join(self.tmp, "content")
        self.bare = os.path.join(self.tmp, "origin.git")
        self.page = os.path.join(self.tmp, "explainer.html")
        stub = os.path.join(self.tmp, "bin")
        os.makedirs(stub)
        npx = os.path.join(stub, "npx")
        with open(npx, "w") as handle:
            handle.write("#!/bin/sh\nexit 0\n")
        os.chmod(npx, os.stat(npx).st_mode | stat.S_IEXEC)
        reader = os.path.join(stub, "read-report")
        with open(reader, "w") as handle:
            handle.write("#!/usr/bin/env python3\nimport os, sys\nfrom urllib.parse import urlsplit\n"
                         "path = urlsplit(sys.argv[1]).path.lstrip('/')\n"
                         "sys.stdout.buffer.write(open(os.path.join(os.environ['REPORTS_CONTENT_DIR'], path, 'index.html'), 'rb').read())\n")
        os.chmod(reader, os.stat(reader).st_mode | stat.S_IEXEC)
        subprocess.run(["git", "init", "-q", "--bare", self.bare], check=True, env=GIT_ENV)
        subprocess.run(["git", "init", "-q", self.content], check=True, env=GIT_ENV)
        subprocess.run(["git", "-C", self.content, "remote", "add", "origin", self.bare], check=True, env=GIT_ENV)
        self.env = {**GIT_ENV, "PATH": stub + os.pathsep + os.environ["PATH"],
                    "REPORTS_SPOOL_DIR": os.path.join(self.tmp, "spool"), "REPORTS_READ_COMMAND": reader, "REPORTS_VERIFY_TRIES": "1", "REPORTS_VERIFY_DELAY": "0",
                    "REPORTS_CONTENT_DIR": self.content, "REPORTS_PROJECT": "test",
                    "CLOUDFLARE_API_TOKEN": "test", "CLOUDFLARE_ACCOUNT_ID": "test"}

    def publish(self, html, slug):
        with open(self.page, "w") as handle:
            handle.write(html)
        return subprocess.run([REPORT, "publish", "demo", slug, self.page],
                              capture_output=True, text=True, env=self.env)

    def test_visual_explainer_page_is_published_with_the_design_stylesheet(self):
        before = EXPLAINER
        result = self.publish(before, "how-the-queue-works")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("published: /demo/how-the-queue-works/", result.stdout)
        with open(self.page) as handle:
            self.assertEqual(handle.read(), before)
        published = os.path.join(self.content, "demo", "how-the-queue-works", "index.html")
        with open(published) as handle:
            page = handle.read()
        with open(os.path.join(ROOT, "tokens.css"), "rb") as handle:
            version = subprocess.run(["cksum"], input=handle.read(),
                                     capture_output=True, check=True).stdout.split()[0].decode()
        link = f'href="/_/tokens.css?v={version}"'
        self.assertEqual(page.count(link), 1)
        self.assertLess(page.index("<head>"), page.index(link))
        self.assertLess(page.index(link), page.index("</head>"))
        self.assertIn('href="kit.css" data-ve-kit', page)
        with open(os.path.join(self.content, "_", "tokens.css"), "rb") as handle:
            stylesheet = handle.read()
        with open(os.path.join(ROOT, "tokens.css"), "rb") as handle:
            self.assertEqual(stylesheet, handle.read())


    def test_failed_deploy_keeps_snapshot_and_retry_records_both_indexes(self):
        with open(self.page, "w") as handle:
            handle.write(EXPLAINER)
        enqueue = subprocess.run([REPORT, "enqueue", "demo", "delivery", self.page],
                                 capture_output=True, text=True, env={"PATH": os.environ["PATH"],
                                 "REPORTS_SPOOL_DIR": self.env["REPORTS_SPOOL_DIR"]})
        self.assertEqual(enqueue.returncode, 0, enqueue.stderr)
        request = json.loads(enqueue.stdout)
        npx = os.path.join(self.tmp, "bin", "npx")
        with open(npx, "w") as handle:
            handle.write("#!/bin/sh\nexit 1\n")
        failure = subprocess.run([REPORT, "retry", request["id"]], capture_output=True, text=True, env=self.env)
        self.assertNotEqual(failure.returncode, 0)
        self.assertIn("ALARM publisher: a publish exited with code", failure.stderr)  # the failure is raised, not silent
        status = subprocess.run([REPORT, "status", request["id"]], capture_output=True, text=True, env=self.env)
        self.assertEqual(json.loads(status.stdout)["state"], "pending")
        with open(npx, "w") as handle:
            handle.write("#!/bin/sh\nexit 0\n")
        success = subprocess.run([REPORT, "retry", request["id"]], capture_output=True, text=True, env=self.env)
        self.assertEqual(success.returncode, 0, success.stderr)
        status = subprocess.run([REPORT, "status", request["id"]], capture_output=True, text=True, env=self.env)
        receipt = json.loads(status.stdout)
        self.assertEqual(receipt["state"], "delivered")
        self.assertEqual(receipt["url"], request["url"])
        self.assertEqual(receipt["indexes"], ["/", "/_/by-repo/"])
        for index in ("index.html", "_/by-repo/index.html"):
            with open(os.path.join(self.content, index)) as handle:
                self.assertIn('href="/demo/delivery/"', handle.read())


    def test_duplicate_operation_and_lost_receipt_recover_by_id(self):
        with open(self.page, "w") as handle:
            handle.write(EXPLAINER)
        identifier = "a" * 32
        cmd = [REPORT, "enqueue", "demo", "stable", self.page, "--id", identifier]
        first = subprocess.run(cmd, capture_output=True, text=True, env=self.env, check=True)
        second = subprocess.run(cmd, capture_output=True, text=True, env=self.env, check=True)
        self.assertEqual(json.loads(first.stdout)["id"], json.loads(second.stdout)["id"])
        delivered = subprocess.run([REPORT, "retry", identifier], capture_output=True, text=True, env=self.env)
        self.assertEqual(delivered.returncode, 0, delivered.stderr)
        lookup = subprocess.run([REPORT, "lookup", "demo", "stable"], capture_output=True, text=True, env=self.env, check=True)
        self.assertEqual(len(lookup.stdout.splitlines()), 1)
        self.assertEqual(json.loads(lookup.stdout)["state"], "delivered")
        again = subprocess.run(cmd, capture_output=True, text=True, env=self.env, check=True)
        self.assertEqual(json.loads(again.stdout)["url"], json.loads(first.stdout)["url"])

    def test_live_index_failure_rechecks_without_redeploy(self):
        with open(self.page, "w") as handle:
            handle.write(EXPLAINER)
        identifier = "b" * 32
        subprocess.run([REPORT, "enqueue", "demo", "stale", self.page, "--id", identifier],
                       capture_output=True, text=True, env=self.env, check=True)
        counter = os.path.join(self.tmp, "deploy-count")
        npx = os.path.join(self.tmp, "bin", "npx")
        with open(npx, "w") as handle:
            handle.write(f"#!/bin/sh\necho deployed >> '{counter}'\n")
        reader = self.env["REPORTS_READ_COMMAND"]
        with open(reader) as handle:
            original = handle.read()
        with open(reader, "w") as handle:
            handle.write(original.replace("path = urlsplit", "path = urlsplit").replace(
                "sys.stdout.buffer.write(open(", "if path == '_/by-repo/': sys.stdout.write('stale'); sys.exit(0)\nsys.stdout.buffer.write(open("))
        failed = subprocess.run([REPORT, "retry", identifier], capture_output=True, text=True, env=self.env)
        self.assertNotEqual(failed.returncode, 0)
        state = subprocess.run([REPORT, "status", identifier], capture_output=True, text=True, env=self.env, check=True)
        self.assertEqual(json.loads(state.stdout)["state"], "pending")
        with open(reader, "w") as handle:
            handle.write(original)
        read_only_env = {k: v for k, v in self.env.items() if k not in
                         ("REPORTS_PROJECT", "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID")}
        success = subprocess.run([REPORT, "retry", identifier], capture_output=True, text=True, env=read_only_env)
        self.assertEqual(success.returncode, 0, success.stderr)
        with open(counter) as handle:
            self.assertEqual(len(handle.readlines()), 1)

    def test_older_pending_version_cannot_replace_newer_delivery(self):
        with open(self.page, "w") as handle:
            handle.write(EXPLAINER)
        for identifier in ("c" * 32, "d" * 32):
            subprocess.run([REPORT, "enqueue", "demo", "same", self.page, "--id", identifier],
                           capture_output=True, text=True, env=self.env, check=True)
        result = subprocess.run([REPORT, "retry", "d" * 32], capture_output=True, text=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        older = subprocess.run([REPORT, "retry", "c" * 32], capture_output=True, text=True, env=self.env)
        self.assertEqual(older.returncode, 0, older.stderr)  # superseded is a clean end, not an alarm (reports#97)
        self.assertIn("superseded", older.stderr)
        status = subprocess.run([REPORT, "status", "c" * 32], capture_output=True, text=True, env=self.env, check=True)
        self.assertEqual(json.loads(status.stdout)["state"], "superseded")


    def test_older_copy_from_another_queue_is_retired_when_live_is_newer(self):
        with open(self.page, "w") as handle:
            handle.write(EXPLAINER)
        other = dict(self.env, REPORTS_SPOOL_DIR=os.path.join(self.tmp, "other-spool"))
        subprocess.run([REPORT, "enqueue", "demo", "two", self.page, "--id", "e" * 32],
                       capture_output=True, text=True, env=other, check=True)
        subprocess.run([REPORT, "enqueue", "demo", "two", self.page, "--id", "f" * 32],
                       capture_output=True, text=True, env=self.env, check=True)
        result = subprocess.run([REPORT, "retry", "f" * 32], capture_output=True, text=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        older = subprocess.run([REPORT, "retry", "e" * 32], capture_output=True, text=True, env=other)
        self.assertEqual(older.returncode, 0, older.stderr)
        self.assertIn("superseded", older.stderr)
        status = subprocess.run([REPORT, "status", "e" * 32], capture_output=True, text=True, env=other, check=True)
        self.assertEqual(json.loads(status.stdout)["state"], "superseded")
        pending = subprocess.run([REPORT, "pending"], capture_output=True, text=True, env=other, check=True)
        self.assertNotIn("e" * 32, pending.stdout)

    def gate(self, code):
        """A deploy gate that logs each call and answers `code` (the retry timer's budget, reports#97)."""
        log = os.path.join(self.tmp, "gate-calls")
        gate = os.path.join(self.tmp, "bin", "gate")
        with open(gate, "w") as handle:
            handle.write(f"#!/bin/sh\necho \"$1\" >> '{log}'\nexit {code}\n")
        os.chmod(gate, os.stat(gate).st_mode | stat.S_IEXEC)
        return dict(self.env, REPORTS_DEPLOY_GATE="sh " + gate), log  # command words, like "python3 retry-budget.py"

    def test_closed_deploy_gate_stops_the_deploy_and_keeps_the_page_queued(self):
        with open(self.page, "w") as handle:
            handle.write(EXPLAINER)
        identifier = "a1" * 16
        subprocess.run([REPORT, "enqueue", "demo", "gated", self.page, "--id", identifier],
                       capture_output=True, text=True, env=self.env, check=True)
        counter = os.path.join(self.tmp, "deploy-count")
        with open(os.path.join(self.tmp, "bin", "npx"), "w") as handle:
            handle.write(f"#!/bin/sh\necho deployed >> '{counter}'\n")
        env, log = self.gate(75)
        result = subprocess.run([REPORT, "retry", identifier], capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 75, result.stderr)
        self.assertFalse(os.path.exists(counter))
        with open(log) as handle:
            self.assertEqual(handle.read().split(), [identifier])
        status = subprocess.run([REPORT, "status", identifier], capture_output=True, text=True, env=self.env, check=True)
        self.assertEqual(json.loads(status.stdout)["state"], "pending")

    def test_deploy_gate_is_not_asked_for_free_work(self):
        """A readback after a recorded deploy and a superseded copy cost no budget."""
        with open(self.page, "w") as handle:
            handle.write(EXPLAINER)
        env, log = self.gate(0)
        for identifier in ("b1" * 16, "b2" * 16):
            subprocess.run([REPORT, "enqueue", "demo", "free", self.page, "--id", identifier],
                           capture_output=True, text=True, env=self.env, check=True)
        newer = subprocess.run([REPORT, "retry", "b2" * 16], capture_output=True, text=True, env=env)
        self.assertEqual(newer.returncode, 0, newer.stderr)
        older = subprocess.run([REPORT, "retry", "b1" * 16], capture_output=True, text=True, env=env)
        self.assertEqual(older.returncode, 0, older.stderr)
        with open(log) as handle:
            self.assertEqual(handle.read().split(), ["b2" * 16])  # one deploy, one gate call

    def test_concurrent_retries_deploy_once(self):
        with open(self.page, "w") as handle:
            handle.write(EXPLAINER)
        identifier = "e" * 32
        subprocess.run([REPORT, "enqueue", "demo", "race", self.page, "--id", identifier],
                       capture_output=True, text=True, env=self.env, check=True)
        counter = os.path.join(self.tmp, "deploy-count")
        with open(os.path.join(self.tmp, "bin", "npx"), "w") as handle:
            handle.write(f"#!/bin/sh\necho deployed >> '{counter}'\n")
        def retry():
            return subprocess.run([REPORT, "retry", identifier], capture_output=True, text=True, env=self.env)
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: retry(), range(2)))
        self.assertEqual(sum(r.returncode == 0 for r in results), 2)
        with open(counter) as handle:
            self.assertEqual(len(handle.readlines()), 1)

    def test_handoff_index_keeps_original_pacific_date(self):
        page = EXPLAINER.replace("<title>", '<meta name="report:kind" content="handoff"><title>', 1)
        with open(self.page, "w") as handle:
            handle.write(page)
        identifier = "f" * 32
        subprocess.run([REPORT, "enqueue", "demo", "handoff", self.page, "--id", identifier],
                       capture_output=True, text=True, env=self.env, check=True)
        path = os.path.join(self.env["REPORTS_SPOOL_DIR"], "pending", identifier, "request.json")
        with open(path) as handle:
            request = json.load(handle)
        request["created_pt"] = "2026-12-01T23:59:00-08:00"
        with open(path, "w") as handle:
            json.dump(request, handle)
        delivered = subprocess.run([REPORT, "retry", identifier], capture_output=True, text=True, env=self.env)
        self.assertEqual(delivered.returncode, 0, delivered.stderr)
        for path in ("index.html", "_/by-repo/index.html"):
            with open(os.path.join(self.content, path)) as handle:
                self.assertIn("Tuesday, December 1, 2026" if path == "index.html" else "Dec 1, 11:59 PM PT", handle.read())


    def test_edge_beacon_preserves_report_integrity(self):
        normalize = runpy.run_path(os.path.join(ROOT, "bin", "report-queue"))["normalize_live"]
        expected = b'<html><head><meta name="report:created" content="2026-12-01"></head><body>Original</body></html>'
        beacon = (b'<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js/vabcdef" '
                  b'integrity="sha384-YWJjZA==" data-cf-beacon=\'{"x":1}\' crossorigin="anonymous"></script>\n')
        live = expected.replace(b"</body>", beacon + b"</body>")
        self.assertEqual(normalize(live, expected), expected)
        altered = live.replace(b"Original", b"Modified")
        self.assertNotEqual(normalize(altered, expected), expected)


    def test_email_obfuscation_is_undone_before_compare(self):
        # reports#92: Cloudflare Email Obfuscation rewrites addresses and adds a decoder script.
        normalize = runpy.run_path(os.path.join(ROOT, "bin", "report-queue"))["normalize_live"]
        expected = b'<html><body><p>Mail a@b.co now</p><script>x()</script></body></html>'
        key = 0x34
        encoded = bytes([key]) + bytes(c ^ key for c in b"a@b.co")
        link = (b'<a href="/cdn-cgi/l/email-protection" class="__cf_email__" data-cfemail="'
                + encoded.hex().encode() + b'">[email&#160;protected]</a>')
        decoder = b'<script data-cfasync="false" src="/cdn-cgi/scripts/5c5dd728/cloudflare-static/email-decode.min.js"></script>'
        live = expected.replace(b"a@b.co", link).replace(b"<script>x()", decoder + b"<script>x()")
        self.assertEqual(normalize(live, expected), expected)
        self.assertNotEqual(normalize(live.replace(b"Mail", b"Send"), expected), expected)

    def test_identical_publish_keeps_original_date_and_page(self):
        first = self.publish(EXPLAINER, "same-source")
        self.assertEqual(first.returncode, 0, first.stderr)
        path = os.path.join(self.content, "demo", "same-source", "index.html")
        with open(path) as handle:
            before = handle.read()
        second = self.publish(EXPLAINER, "same-source")
        self.assertEqual(second.returncode, 0, second.stderr)
        with open(path) as handle:
            self.assertEqual(handle.read(), before)


    def test_index_row_must_match_but_other_rows_can_change(self):
        with open(self.page, "w") as handle:
            handle.write(EXPLAINER)
        identifier = "2" * 32
        subprocess.run([REPORT, "enqueue", "demo", "row", self.page, "--id", identifier],
                       capture_output=True, text=True, env=self.env, check=True)
        reader = self.env["REPORTS_READ_COMMAND"]
        with open(reader) as handle:
            original = handle.read()
        with open(reader, "w") as handle:
            handle.write(original.replace("sys.stdout.buffer.write(open(", "data=open(").replace(
                ", 'rb').read())", ", 'rb').read()\nif path in ('', '_/by-repo/'): data=data.replace(b'How the queue works', b'Stale title')\nsys.stdout.buffer.write(data)"))
        stale = subprocess.run([REPORT, "retry", identifier], capture_output=True, text=True, env=self.env)
        self.assertNotEqual(stale.returncode, 0)
        with open(reader, "w") as handle:
            handle.write(original.replace("sys.stdout.buffer.write(open(", "data=open(").replace(
                ", 'rb').read())", ", 'rb').read()\nif path in ('', '_/by-repo/'): data += b'<li>unrelated</li>'\nsys.stdout.buffer.write(data)"))
        verified = subprocess.run([REPORT, "retry", identifier], capture_output=True, text=True, env=self.env)
        self.assertEqual(verified.returncode, 0, verified.stderr)


    def test_publish_waits_for_the_cdn_to_serve_the_new_page(self):
        reader = self.env["REPORTS_READ_COMMAND"]
        calls = os.path.join(self.tmp, "reads")
        with open(reader) as handle:
            original = handle.read()
        with open(reader, "w") as handle:  # the first two reads of the page return the old bytes
            handle.write(original.replace("sys.stdout.buffer.write(open(",
                f"n = len(open('{calls}').read()) if os.path.exists('{calls}') else 0\n"
                f"open('{calls}', 'a').write('x')\n"
                "if n < 2 and path.startswith('demo/'): sys.stdout.write('old'); sys.exit(0)\n"
                "sys.stdout.buffer.write(open("))
        self.env["REPORTS_VERIFY_TRIES"] = "3"
        result = self.publish(EXPLAINER, "slow-cdn")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_artifact_url_does_not_block_delivery(self):
        page = EXPLAINER.replace("<title>", '<meta name="report:artifact" content="https://[bad"><title>', 1)
        result = self.publish(page, "bad-artifact")
        self.assertEqual(result.returncode, 0, result.stderr)
        with open(os.path.join(self.content, "index.html")) as handle:
            self.assertNotIn('href="https://[bad"', handle.read())

    def test_a_page_that_already_links_the_stylesheet_keeps_one_link(self):
        html = EXPLAINER.replace(
            '<link rel="stylesheet" href="kit.css" data-ve-kit>',
            '<link rel="stylesheet" href="kit.css" data-ve-kit>\n'
            '<link rel="stylesheet" href="/_/tokens.css">')
        result = self.publish(html, "already-linked")
        self.assertEqual(result.returncode, 0, result.stderr)
        with open(os.path.join(self.content, "demo", "already-linked", "index.html")) as handle:
            page = handle.read()
        self.assertEqual(page.count('href="/_/tokens.css'), 1)
