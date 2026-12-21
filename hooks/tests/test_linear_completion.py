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
        self.log = self.home / "sessions/2026/01/02" / f"rollout-test-{THREAD}.jsonl"
        self.log.parent.mkdir(parents=True)

    def approve(self, publication, answer="承認します", workflow="implementation", other_report=""):
        self.record.write_text(json.dumps(dict(workflow=workflow, thread=THREAD, publication=publication, reason="調査のみ"), ensure_ascii=False))
        marker = subprocess.check_output(self.command + ["--marker", self.record], env=self.env, text=True).strip()
        events = []
        report = "\n".join(line for line in (marker, other_report) if line)
        for role, text in [("AgentMessage", report), ("UserMessage", answer)]:
            item = dict(type=role, content=[dict(type="text", text=text)])
            payload = dict(type="item_completed", thread_id=THREAD, item=item)
            events.append(json.dumps(dict(type="event_msg", payload=payload)))
        self.log.write_text("\n".join(events) + "\n")

    def request(self, state="Done", reason=None, tool=TOOL):
        data = dict(tool_name=tool, tool_input=dict(id="TEST-1", state=state))
        output = subprocess.check_output(self.command, input=json.dumps(data), env=self.env, text=True)
        if reason is None:
            self.assertEqual(output, "")
        else:
            decision = json.loads(output)["hookSpecificOutput"]
            self.assertEqual(decision["permissionDecision"], "deny")
            self.assertIn(reason, decision["permissionDecisionReason"])

    def test_scope_and_acceptance(self):
        self.request("Awaiting Acceptance")
        self.request(tool="mcp__codex_apps__linear_save_comment")
        self.request("1b2b8d4e-d2b4-4a0a-bd59-dfb62991ff23", "記録")
        self.approve("対象なし", "承認しません")
        self.request(reason="公開不要")
        self.approve("対象なし")
        self.request(reason="公開不要")
        self.approve("対象なし", "公開不要。受け入れます")
        self.request()
        self.record.write_text(self.record.read_text().replace("調査", "文書"))
        self.request(reason="現在の対象")
        self.approve("対象なし", "受入れでよい。公開は不要です", workflow="implementation-loop")
        self.request(reason="Close")
        with self.log.open("a") as log:
            log.write(json.dumps(dict(type="event_msg", payload=dict(type="user_message", message="クローズしてください"))) + "\n")
        self.request()

    def test_text_approval_requires_a_single_delivery(self):
        approval = "受入承認、公開不要、クローズしてください。"
        self.approve("対象なし", approval, other_report="TEST-2 受入対象 公開対象なし [fixture]")
        self.request(reason="現在の対象")

    def test_question_reply_is_bound_to_the_prompt_and_delivery(self):
        self.approve("対象なし")
        marker = subprocess.check_output(self.command + ["--marker", self.record],
                                         env=self.env, text=True).strip()
        answer = "受入承認、公開不要、クローズしてください。"

        def run(call_id="call_correct", title=marker, choice=answer, delivery="async",
                prompt_options=(answer, "保留"), reason=None):
            question = dict(title=title, options=list(prompt_options))
            reply = dict(questionItemId=json.dumps(["request_user_input_async", call_id, 0]),
                         question=title, answer=choice)
            sent = "<send_user_message_question_reply>\n" + json.dumps([reply]) + "\n</send_user_message_question_reply>"
            items = [
                dict(type="AgentMessage", id="call_correct", delivery=delivery,
                     questions=[question], content=[dict(text=title)]),
                dict(type="UserMessage", content=[dict(text=sent)]),
            ]
            events = [dict(type="event_msg", payload=dict(type="item_completed",
                           thread_id=THREAD, item=item)) for item in items]
            self.log.write_text("\n".join(map(json.dumps, events)) + "\n")
            self.request(reason=reason)

        run()
        run(call_id="call_other", reason="現在の対象")
        run(title="旧版 " + marker, reason="現在の対象")
        run(delivery="normal", reason="現在の対象")
        run(prompt_options=("保留",), reason="現在の対象")
        run(choice="保留", reason="公開不要")

    def test_prepare_resume_restore_and_revoke(self):
        def run(*args, success=True):
            result = subprocess.run(self.command + list(args), capture_output=True,
                                    text=True, env=self.env)
            self.assertEqual(result.returncode == 0, success, result.stderr)
            return result.stdout

        def prepare(reason, thread=THREAD):
            return run("--prepare", "TEST-1", "--workflow", "implementation",
                       "--thread", thread, "--reason", reason).splitlines()[0]

        def append(role, message):
            with self.log.open("a") as log:
                print(json.dumps(dict(type="event_msg", payload=dict(type=role, message=message))), file=log)

        marker = prepare("調査のみ")
        append("agent_message", marker)
        append("user_message", "承認します。公開不要")
        append("user_message", "進捗は？")
        append("agent_message", "検査中です")
        append("user_message", "なぜ再承認が必要なの？")
        append("user_message", "続けてください")
        self.assertEqual(prepare("調査のみ", THREAD.replace("1", "2")), marker)
        self.request()
        self.record.write_text("{")
        self.request(reason="--restore")
        run("--restore", "TEST-1")
        self.record.unlink()
        self.request(reason="--restore")
        run("--restore", "TEST-1")
        run("--check", "TEST-1")
        self.request()
        append("user_message", "承認を撤回します")
        self.request(reason="現在の対象")
        append("user_message", "進捗は？")
        self.request(reason="現在の対象")
        append("agent_message", marker)
        append("user_message", "公開不要。承認")
        self.request()
        run("--revoke", "TEST-1")
        self.request(reason="撤回")
        run("--restore", "TEST-1", success=False)
        second = prepare("調査のみ")
        self.assertNotEqual(marker, second)
        self.request(reason="現在の対象")
        prepare("別の範囲")
        self.assertNotEqual(second, prepare("調査のみ"))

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
        self.record.with_suffix(".latest").unlink()
        for reply in ("受け入れません", "受入れでよい？", "受け入れ、クローズしないで"):
            self.approve([plan], reply)
            self.request(reason="明示")
        self.approve([plan], "受け入れます")
        self.request(reason="統合")
        self.request(tool="mcp__codex_apps__linear_save_issue", reason="統合")
        git("checkout", "-q", "main")
        git("merge", "--squash", "isolated")
        git("commit", "-qm", "squashed")
        self.request(reason="統合")
        git("push", "-q", "origin", "main")
        self.request(reason="実利用先")
        (live / "app").write_text("accepted")
        self.request()
        self.approve([plan], "受入れでよい")
        self.request()
        self.approve([plan], "受け入れ、クローズ", workflow="implementation-loop")
        self.request()
        (live / "app").write_text("changed")
        self.request(reason="実利用先")
        self.approve([dict(plan, deploy="不要")])
        self.request(reason="反映不要")
        self.approve([dict(plan, deploy="不要")], "公開不要。承認")
        self.request(reason="反映不要")
        self.approve([dict(plan, deploy="不要")], "受入れでよい。反映不要")
        self.request()
        source.write_text("old")
        git("commit", "-qam", "revert")
        git("push", "-q", "origin", "main")
        self.request(reason="統合")


if __name__ == "__main__":
    unittest.main()
