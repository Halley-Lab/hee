"""Run the publication script against a disposable local Git remote."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / ".github/scripts/save-challenger-records.sh"


class ChallengerRecordsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.summary = self.root / "summary"
        self.git("init", "-q", "-b", "main")
        self.git("init", "-q", "--bare", "remote.git")
        self.git("remote", "add", "origin", str(self.root / "remote.git"))
        self.git("commit", "-q", "--allow-empty", "-m", "base")
        self.git("push", "-q", "origin", "main")

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=test", "-c", "user.email=test@example.org",
             "-c", "commit.gpgsign=false", *args], cwd=self.root, text=True
        ).strip()

    def publish(self, value, message="record"):
        self.git("checkout", "-q", "--detach", "main")
        (self.root / "round").write_text(value)
        self.git("add", "round")
        self.git("commit", "-qm", message)
        self.summary.write_text("")
        subprocess.run(["bash", str(SCRIPT)], cwd=self.root, check=True, capture_output=True,
                       env=dict(os.environ, GITHUB_REPOSITORY="test/hee", GITHUB_STEP_SUMMARY=str(self.summary)))
        return self.git("rev-parse", "HEAD")

    def branches(self):
        lines = self.git("ls-remote", "--heads", "origin", "refs/heads/challenger/*")
        return {ref: sha for sha, ref in (line.split() for line in lines.splitlines())}

    def test_pending_round_and_identical_retries(self):
        first = self.publish("one")
        primary = "refs/heads/challenger/records"
        self.publish("one", "retry first")
        self.assertEqual(self.branches(), {primary: first})
        second = self.publish("two")
        fallback = primary + "-" + self.git("rev-parse", "HEAD^{tree}")
        self.assertEqual(self.branches(), {primary: first, fallback: second})
        self.assertIn("main...challenger/records)", self.summary.read_text())
        self.assertIn("main..." + fallback.removeprefix("refs/heads/"), self.summary.read_text())
        self.publish("two", "retry second")
        self.assertEqual(self.branches(), {primary: first, fallback: second})

    def test_merged_branch_fast_forwards(self):
        first = self.publish("one")
        self.git("branch", "-f", "main", first)
        self.git("push", "-q", "origin", "main")
        second = self.publish("two")
        self.assertEqual(self.branches(), {"refs/heads/challenger/records": second})
