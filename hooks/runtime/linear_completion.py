"""Verify the accepted delivery before a Linear Done write. See hooks/README.md."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys

TOOLS = re.compile(r"mcp__(codex_apps__linear__?|linear__)(save|update|create)_issue")
# Linear accepts both the status name and the team's completed status ID.
DONE = {"done", "completed", "1b2b8d4e-d2b4-4a0a-bd59-dfb62991ff23"}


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


def accepted(home, issue, record):
    # The finalizer can run in a different session from the accepting user.
    thread = record["thread"]
    require(re.fullmatch(r"[0-9a-f-]{36}", thread), "受入元のスレッドIDを確認してください")
    logs = list((home / "sessions").glob(f"*/*/*/rollout-*-{thread}.jsonl"))
    require(len(logs) == 1, "受入元の会話記録を確認してください")
    marker = marker_for(issue, record)
    report = reply = previous = ""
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
                msg = dict(type=roles[item["type"]], phase=item.get("phase"),
                           message="".join(part.get("text", "") for part in item["content"]))
            if msg.get("type") == "agent_message" and msg.get("phase") != "commentary":
                report = msg["message"]
            if msg.get("type") == "user_message":
                message = msg["message"].strip()
                if reply and not closed and re.fullmatch(close + r"[。！!]*", message, re.I):
                    closed = True
                else:
                    previous, reply, closed = report, message, False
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
    issue = str(args.get("id", "")).upper()
    require(re.fullmatch(r"[A-Z][A-Z0-9_]*-[1-9][0-9]*", issue), "既存のIssue識別子（例 HIR-123）をidに指定してください")
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    path = home / "linear-completion" / (issue + ".json")
    require(path.is_file(), f"{path} に受入対象と反映範囲を記録してください")
    record = json.loads(path.read_text())
    accepted(home, issue, record)
    if record["publication"] == "対象なし":
        require(record["reason"].strip(), "公開不要の根拠が必要です")
        return
    plans = record["publication"]
    require(isinstance(plans, list) and plans, "公開対象を指定してください")
    for plan in plans:
        delivery(plan)


def deadline(*_):
    raise Missing("検査が時間内に終わりません。公開先への接続と反映範囲を確認してください")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--marker":
        source = Path(sys.argv[2])
        print(marker_for(source.stem, json.loads(source.read_text())))
        sys.exit()
    signal.signal(signal.SIGALRM, deadline)
    signal.alarm(24)
    try:
        check(json.load(sys.stdin))
    except Exception as error:
        reason = str(error) if isinstance(error, Missing) else f"証跡を検査できません（{type(error).__name__}）。入力・履歴・通信を確認してください"
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": "Doneを保留します。" + reason,
        }}, ensure_ascii=False))
