"""A page with no /_/tokens.css link is published with the design stylesheet."""
import os
import json
import shutil
import stat
import subprocess
import tempfile
import unittest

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
        subprocess.run(["git", "init", "-q", "--bare", self.bare], check=True, env=GIT_ENV)
        subprocess.run(["git", "init", "-q", self.content], check=True, env=GIT_ENV)
        subprocess.run(["git", "-C", self.content, "remote", "add", "origin", self.bare], check=True, env=GIT_ENV)
        self.env = {**GIT_ENV, "PATH": stub + os.pathsep + os.environ["PATH"],
                    "REPORTS_SPOOL_DIR": os.path.join(self.tmp, "spool"),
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
