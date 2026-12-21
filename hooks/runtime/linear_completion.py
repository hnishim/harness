"""Verify the accepted delivery before a Linear Done write. See hooks/README.md."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import uuid

TOOLS = re.compile(r"mcp__(codex_apps__linear__?|linear__)(save|update|create)_issue")
# Linear accepts both the status name and the team's completed status ID.
DONE = {"done", "completed", "1b2b8d4e-d2b4-4a0a-bd59-dfb62991ff23"}
ISSUE_ID = r"[A-Z][A-Z0-9_]*-[1-9][0-9]*"
REPORT_MARKER = re.compile(rf"^{ISSUE_ID} 受入対象 ")
QUESTION_REPLY = re.compile(r"<send_user_message_question_reply>\s*(.*?)\s*</send_user_message_question_reply>", re.S)


class Missing(Exception):
    pass


def require(ok, reason):
    if not ok:
        raise Missing(reason)


def marker_for(issue, record):
    digest = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
    publication = record["publication"]
    if publication == "対象なし":
        scope = "公開対象なし"
    else:
        scope = "、".join(p["candidate"][:12] + " → " + p["branch"] +
                         ("（反映不要）" if p["deploy"] == "不要" else "（反映必須）")
                         for p in publication)
    return f"{issue} 受入対象 {scope} [{digest[:24]}]"


def informational(message):
    # Retain only unambiguous follow-ups. Never treat a question as approval.
    if re.fullmatch(r"(?:続けて|続行|再開|進めて|進捗を教えて)(?:ください)?[。！!]*", message):
        return True
    if re.fullmatch(r"(?:なぜ|どうして)?(?:再承認|もう一度承認|再度の承認)(?:が|は)必要(?:なの|ですか)?[？?]+", message):
        return True
    return bool(re.fullmatch(
        r"(?:進捗|状況|結果|残件|原因|理由|今どこまで|どうなって(?:いる|います)?|"
        r"(?:なぜ|どうして|何が|どこで)[^。！？?]*)(?:は|ですか|はどうですか|どうですか)?[？?]+",
        message) and not re.search(
            r"撤回|取消|取り消|保留|中止|中断|止め|待|変更|修正|却下|やめ|ないで|差し戻|承認|受入|受け入|クローズ|完了|Done|Close",
            message, re.I))


def question_answer(message, prompt):
    match = QUESTION_REPLY.fullmatch(message)
    if not match or not prompt:
        return ""
    try:
        replies = json.loads(match[1])
        if not isinstance(replies, list) or len(replies) != 1 or not isinstance(replies[0], dict):
            return ""
        reply = replies[0]
        item_id = json.loads(reply["questionItemId"])
        expected_id, question = prompt
        if item_id != expected_id or reply["question"] != question["title"]:
            return ""
        answer = reply["answer"]
        return answer if isinstance(answer, str) and answer in question["options"] else ""
    except (ValueError, KeyError, TypeError):
        return ""


def accepted(home, issue, record):
    # The finalizer can run in a different session from the accepting user.
    thread = record["thread"]
    require(re.fullmatch(r"[0-9a-f-]{36}", thread), "受入元のスレッドIDを確認してください")
    logs = list((home / "sessions").glob(f"*/*/*/rollout-*-{thread}.jsonl"))
    require(len(logs) == 1, "受入元の会話記録を確認してください")
    marker = marker_for(issue, record)
    report = reply = previous = ""
    bound = False
    prompt = None
    close = r"(?:クローズ|Close|完了)(?:してください|までお願いします)?"
    closed = False
    with logs[0].open() as log:
        for line in log:
            event = json.loads(line)
            if event.get("type") != "event_msg":
                continue
            msg = event["payload"]
            if msg.get("type") == "item_completed":
                item = msg["item"]
                roles = {"UserMessage": "user_message", "AgentMessage": "agent_message"}
                if item["type"] not in roles:
                    continue
                require(msg["thread_id"] == thread, "受入元のスレッドが一致しません")
                if item["type"] == "AgentMessage" and item.get("delivery") == "async":
                    questions = item.get("questions", [])
                    prompt = None
                    if len(questions) == 1 and marker in questions[0]["title"].splitlines():
                        prompt = (["request_user_input_async", item["id"], 0], questions[0])
                msg = dict(type=roles[item["type"]], phase=item.get("phase"),
                           message="".join(part.get("text", "") for part in item["content"]))
            if msg.get("type") == "agent_message" and msg.get("phase") != "commentary":
                report = msg["message"]
                # A new report for this issue supersedes the previous decision.
                if any(line.startswith(issue + " 受入対象 ") and line != marker
                       for line in report.splitlines()):
                    bound = closed = False
                    previous = reply = ""
                if event["payload"].get("item", {}).get("delivery") == "async":
                    report = ""
                else:
                    prompt = None
            if msg.get("type") == "user_message":
                message = msg["message"].strip()
                if QUESTION_REPLY.fullmatch(message):
                    message = question_answer(message, prompt)
                    if message:
                        report = prompt[1]["title"]
                    else:
                        report = ""
                prompt = None
                markers = {line for line in report.splitlines() if REPORT_MARKER.match(line)}
                if bound and re.fullmatch(close + r"[。！!]*", message, re.I):
                    closed = True
                elif bound and informational(message):
                    pass
                elif markers == {marker}:
                    previous, reply, closed = report, message, False
                    bound = True
                else:
                    previous = reply = ""
                    bound = closed = False
                report = ""
    require(reply and marker in previous.splitlines(), "現在の対象を示した受入報告と直後の回答を確認してください")
    approval = r"(?:受入承認|承認します|承認|受け?入れ?(?:ます|で(?:よい|良い|いい)(?:です)?|OK)?)"
    publication = record["publication"]
    # An agent-authored reason and a generic approval cannot waive delivery.
    waiver = ""
    if publication == "対象なし":
        waiver = "公開"
    elif any(plan["deploy"] == "不要" for plan in publication):
        waiver = "反映"
    separator = r"[。、！!\s]+"
    if waiver:
        exemption = waiver + r"(?:は)?不要(?:です)?"
        approval = rf"(?:{exemption}{separator}{approval}|{approval}{separator}{exemption})"
    match = re.fullmatch(approval + r"(?:[。、\s]*(?P<close>" + close + r"))?[。！!]*", reply, re.I)
    if waiver:
        require(match, f"利用者の回答で受入と「{waiver}不要」の両方を確認してください")
    require(match, "受入の明示を確認してください。条件付き・撤回・解釈不能な回答は自動判定できません")
    require(record["workflow"] in ("implementation", "implementation-loop"), "適用した手順を確認してください")
    if record["workflow"] == "implementation-loop":
        require(closed or match["close"], "受入後の明示的なClose指示を確認してください")


def delivery(plan):
    repo = Path(plan["repo"])
    require(repo.is_absolute() and repo.is_dir(), "公開元リポジトリを確認してください")

    def git(*args):
        result = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args],
                                env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LITERAL_PATHSPECS="1"),
                                capture_output=True, timeout=6)
        require(result.returncode == 0, f"git {args[0]} に失敗しました。接続・取得済みの履歴・対象を確認してください")
        return result.stdout

    base, candidate = plan["base"], plan["candidate"]
    for sha in (base, candidate):
        require(re.fullmatch("[0-9a-f]{40}", sha), "基準版と受入版の完全なSHAを指定してください")
    git("merge-base", "--is-ancestor", base, candidate)
    paths = git("diff", "--no-renames", "--name-only", "-z", base, candidate).split(b"\0")[:-1]
    require(paths, "受入差分が空です。基準版を確認してください")
    ref = "refs/heads/" + plan["branch"]
    git("check-ref-format", ref)
    require(git("remote", "get-url", "origin").decode().strip() == plan["origin"],
            "公開先originのURLが受入時と異なります")
    sha, name = git("ls-remote", "--exit-code", "origin", ref).decode().split()
    require(name == ref, "公開先ブランチを確認してください")
    git("merge-base", "--is-ancestor", base, sha)
    require(not git("diff", "--no-ext-diff", "--name-only", candidate, sha, "--", *paths),
            "受入差分が公開先と一致しません。統合と公開先の再取得が必要です")
    destinations = plan["deploy"]
    if destinations == "不要":
        return
    require(isinstance(destinations, list) and destinations, "必須反映先または反映不要の指定が必要です")
    for directory in destinations:
        root = Path(directory)
        require(root.is_absolute() and root.is_dir(), "実利用先を確認してください")
        entries = git("ls-tree", "-rz", candidate, "--", *paths)
        expected = {}
        for entry in entries.split(b"\0")[:-1]:
            meta, path = entry.split(b"\t", 1)
            mode, kind, blob = meta.split()
            require(kind == b"blob", "サブモジュールは自動検証できません")
            expected[path] = (mode, blob)
        for path in paths:
            file = root / os.fsdecode(path)
            reason = f"実利用先の {file} に受入版を反映してください"
            if path not in expected:
                require(not os.path.lexists(file), reason)
                continue
            mode, blob = expected[path]
            if mode == b"120000":
                require(file.is_symlink() and os.fsencode(os.readlink(file)) == git("cat-file", "blob", blob), reason)
            else:
                require(file.is_file() and not file.is_symlink()
                        and bool(file.stat().st_mode & 0o100) == (mode == b"100755")
                        and git("hash-object", "--no-filters", "--", str(file)).strip() == blob, reason)


def check(event):
    if not TOOLS.fullmatch(event["tool_name"]):
        return
    args = event["tool_input"]
    if isinstance(args, str):
        args = json.loads(args)
    if not any(str(args.get(k)).strip().lower() in DONE for k in ("state", "stateId", "status", "statusId")):
        return
    verify(str(args.get("id", "")).upper())


def record_path(issue):
    require(re.fullmatch(ISSUE_ID, issue), "既存のIssue識別子（例 HIR-123）をidに指定してください")
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    return home / "linear-completion" / (issue + ".json")


def verify(issue):
    path = record_path(issue)
    home = path.parent.parent
    require(path.is_file(), f"{path} に受入対象と反映範囲を記録してください。--prepare で元の版・範囲・受入元スレッドから復元できます。控えがあれば --restore を使ってください")
    snapshot = path.with_suffix(".latest")
    try:
        record = json.loads(path.read_text())
    except json.JSONDecodeError:
        raise Missing("受入記録を読み取れません。控えの対象を確認して --restore で復元してください")
    if snapshot.exists():
        require(record == json.loads(snapshot.read_text()),
                "現在の対象と保存した控えが異なります。対象を照合し --restore または --prepare を使ってください")
    require(not record.get("revoked"), "承認が撤回されています。再開時は --prepare で新たな受入対象を提示してください")
    accepted(home, issue, record)
    if record["publication"] == "対象なし":
        require(record["reason"].strip(), "公開不要の根拠が必要です")
        return
    plans = record["publication"]
    require(isinstance(plans, list) and plans, "公開対象を指定してください")
    for plan in plans:
        delivery(plan)


def prepare(args):
    issue = args.prepare.upper()
    path = record_path(issue)
    plans = []
    for spec in args.git or []:
        require(len(spec) >= 5, "--git にはリポジトリ、ブランチ、基準版、候補、反映先が必要です")
        directory, branch, base, candidate, *deploy = spec
        repo = Path(directory).resolve(strict=True)

        def git(*cmd):
            return subprocess.check_output(["git", "-C", str(repo), *cmd], text=True).strip()

        origin = git("remote", "get-url", "origin")
        require(not re.search(r"://[^/]*@|[?#]", origin), "認証情報を含まないoriginを指定してください")
        git("check-ref-format", "refs/heads/" + branch)
        base, candidate = [git("rev-parse", "--verify", "--end-of-options", rev + "^{commit}")
                           for rev in (base, candidate)]
        git("merge-base", "--is-ancestor", base, candidate)
        require(git("diff", "--name-only", base, candidate), "受入差分が空です")
        if deploy == ["不要"]:
            deploy = "不要"
        else:
            require("不要" not in deploy, "反映先と不要は併記できません")
            deploy = [str(Path(d).absolute()) for d in deploy]
        plans.append(dict(repo=str(repo), origin=origin, branch=branch, base=base,
                          candidate=candidate, deploy=deploy))
    record = dict(workflow=args.workflow, publication=plans or "対象なし")
    if not plans:
        require(args.reason.strip(), "公開不要の根拠が必要です")
        record["reason"] = args.reason.strip()
    snapshot = path.with_suffix(".latest")
    source = snapshot if snapshot.exists() else path
    thread = args.thread
    if source.exists():
        old = json.loads(source.read_text())
        if record == {k: v for k, v in old.items() if k not in ("thread", "revision")}:
            record = old
            thread = old["thread"]
        else:
            # Returning to an earlier target must not revive its old approval.
            record["revision"] = uuid.uuid4().hex
    require(thread and re.fullmatch(r"[0-9a-f-]{36}", thread), "受入元の --thread が必要です")
    record["thread"] = thread
    save(snapshot, record)
    saved = save(path, record)
    print(marker_for(issue, saved))
    if not plans:
        print("公開不要の根拠　" + saved["reason"])
    else:
        for plan in saved["publication"]:
            print(plan["origin"], plan["branch"], plan["base"], "→", plan["candidate"])
            print("反映先　" + ("不要" if plan["deploy"] == "不要" else "、".join(plan["deploy"])))


def save(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as tmp:
        json.dump(record, tmp, ensure_ascii=False, indent=2)
    os.replace(tmp.name, path)
    saved = json.loads(path.read_text())
    require(saved == record, "保存した受入対象が一致しません")
    return saved


def cli():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check")
    action.add_argument("--restore")
    action.add_argument("--revoke")
    action.add_argument("--prepare")
    parser.add_argument("--workflow", choices=["implementation", "implementation-loop"], required="--prepare" in sys.argv)
    parser.add_argument("--thread", default=os.environ.get("CODEX_THREAD_ID"))
    scope = parser.add_mutually_exclusive_group(required="--prepare" in sys.argv)
    scope.add_argument("--git", nargs="+", action="append")
    scope.add_argument("--reason")
    args = parser.parse_args()
    if args.prepare:
        prepare(args)
    elif args.revoke or args.restore:
        issue = (args.revoke or args.restore).upper()
        path = record_path(issue)
        snapshot = path.with_suffix(".latest")
        if args.revoke:
            save(snapshot, {"revoked": True})
            save(path, {"revoked": True})
            print(issue, "の承認を無効にしました")
        else:
            save(path, json.loads(snapshot.read_text()))
            verify(issue)
            print(issue, "の控えを復元し、完了条件を確認しました")
    else:
        verify(args.check.upper())
        print("受入・公開・反映の検査に合格しました。Linearへの書込みは行っていません。")


def deadline(*_):
    raise Missing("検査が時間内に終わりません。公開先への接続と反映範囲を確認してください")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--marker":
        source = Path(sys.argv[2])
        print(marker_for(source.stem, json.loads(source.read_text())))
        sys.exit()
    if len(sys.argv) > 1:
        try:
            cli()
        except (Missing, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
            sys.exit(str(error))
        sys.exit()
    signal.signal(signal.SIGALRM, deadline)
    signal.alarm(24)
    try:
        check(json.load(sys.stdin))
    except Exception as error:
        reason = str(error) if isinstance(error, Missing) else f"証跡を検査できません（{type(error).__name__}）。入力・履歴・通信を確認してください"
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": "Doneを保留します。" + reason + " 不足を補い、--check で再検査後に同じsave_issueを再実行してください。",
        }}, ensure_ascii=False))
