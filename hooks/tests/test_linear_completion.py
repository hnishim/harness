"""Run the configured hook against disposable Git and Codex state only."""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import unittest

HOOKS = Path(__file__).resolve().parents[1]
TOOL = "mcp__codex_apps__linear__save_issue"
THREAD = "00000000-0000-0000-0000-000000000001"


class Completion(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.env = dict(HOME=str(self.home), CODEX_HOME=str(self.home), PATH=os.environ["PATH"],
                        GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                        GIT_AUTHOR_EMAIL="test@example.invalid", GIT_COMMITTER_EMAIL="test@example.invalid")
        config = json.loads((HOOKS / "hooks.json.tmpl").read_text().replace("__HOOKS_RUNTIME__", str(HOOKS / "runtime")))
        spec, = [x for x in config["hooks"]["PreToolUse"] if "linear_completion" in x["hooks"][0]["command"]]
        self.assertTrue(re.fullmatch(spec["matcher"], TOOL))
        self.command = shlex.split(spec["hooks"][0]["command"])
        self.command[0] = sys.executable
        self.record = self.home / "linear-completion" / "TEST-1.json"
        self.record.parent.mkdir()

    def run_cli(self, *args, error=None):
        result = subprocess.run(self.command + list(args), env=self.env, text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, error is None, result.stderr)
        if error:
            self.assertIn(error, result.stderr)
        return result.stdout

    def request(self, state="Done", reason=None, tool=TOOL, nested=False):
        args = dict(issue={"id": "TEST-1"}, state=state) if nested else dict(id="TEST-1", state=state)
        data = dict(tool_name=tool, tool_input=args)
        result = subprocess.run(self.command, input=json.dumps(data), env=self.env,
                                capture_output=True, text=True, check=True)
        output = result.stdout
        if reason is None:
            self.assertEqual(output, "")
        else:
            decision = json.loads(output)["hookSpecificOutput"]
            self.assertEqual(decision["permissionDecision"], "deny")
            self.assertIn(reason, decision["permissionDecisionReason"])

    def test_no_log_or_local_registration_required(self):
        self.request()
        self.run_cli("--check", "TEST-1", error="登録がありません")
        self.record.write_text("{")
        self.request()
        for workflow in ("implementation", "implementation-loop"):
            self.record.write_text(json.dumps(dict(workflow=workflow, thread=THREAD,
                                                   publication="対象なし", reason="調査のみ")))
            self.request()
            self.assertIn("判定していません", self.run_cli("--check", "TEST-1"))

    def test_retired_workflow_cannot_prepare(self):
        self.run_cli("--prepare", "TEST-1", "--workflow", "implementation-loop",
                     "--reason", "調査のみ", error="invalid choice")
        self.assertFalse(self.record.exists())

    def test_prepare_restore_and_explicit_revocation(self):
        self.run_cli("--prepare", "TEST-1", "--workflow", "implementation", "--reason", "調査のみ")
        self.assertNotIn("thread", json.loads(self.record.read_text()))
        self.record.unlink()
        self.run_cli("--restore", "TEST-1")
        self.run_cli("--revoke", "TEST-1")
        self.request("In Progress")
        self.request(tool="unrelated")
        self.request(reason="撤回")
        self.request({"type":"completed"}, "撤回", "mcp__codex_apps__linear_updateissue", nested=True)
        self.record.unlink()
        self.request(reason="撤回")

    def test_isolation_publication_and_activation(self):
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.home, env=self.env, text=True).strip()

        git("init", "-q", "-b", "main")
        git("init", "-q", "--bare", "origin.git")
        git("remote", "add", "origin", str(self.home / "origin.git"))
        source = self.home / "app"
        source.write_text("old")
        git("add", "app")
        git("commit", "-qm", "base")
        git("push", "-q", "origin", "main")
        base = git("rev-parse", "HEAD")
        live = self.home / "live"
        live.mkdir()
        (live / "app").write_text("old")
        git("checkout", "-qb", "isolated")
        source.write_text("accepted")
        git("commit", "-qam", "candidate")
        plan = dict(repo=str(self.home), origin=str(self.home / "origin.git"), branch="main",
                    base=base, candidate=git("rev-parse", "HEAD"), deploy=[str(live)])
        report = subprocess.check_output(
            self.command + ["--prepare", "TEST-1", "--thread", THREAD, "--workflow", "implementation",
                            "--git", self.home, "main", "main", "HEAD", live], env=self.env, text=True)
        self.assertEqual(json.loads(self.record.read_text())["publication"], [plan])
        self.assertIn(plan["candidate"], report)
        self.assertIn(str(live), report)
        self.request(reason="基準版")
        self.request(tool="mcp__codex_apps__linear_save_issue", reason="基準版")
        git("checkout", "-q", "main")
        git("merge", "--squash", "isolated")
        git("commit", "-qm", "squashed")
        self.request(reason="基準版")
        git("push", "-q", "origin", "main")
        self.run_cli("--check", "TEST-1", error="実利用先")
        (live / "app").write_text("accepted")
        self.run_cli("--check", "TEST-1")
        self.request()
        source.write_text("accepted with later edits")
        git("commit", "-qam", "later")
        git("push", "-q", "origin", "main")
        self.request()
        self.run_cli("--check", "TEST-1", error="後続変更")
        source.write_text("old")
        git("commit", "-qam", "revert")
        git("push", "-q", "origin", "main")
        self.request(reason="基準版")
        git("remote", "remove", "origin")
        self.request()
        self.run_cli("--check", "TEST-1", error="失敗")


if __name__ == "__main__":
    unittest.main()
