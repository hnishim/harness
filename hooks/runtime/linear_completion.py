"""Check delivery independently of the user’s acceptance. See hooks/README.md."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile

LINEAR = re.compile(r"mcp__(codex_apps__linear__?|linear__)(save|update|create)_?issue")
GITHUB = re.compile(r"mcp__(codex_apps__github__?|github__)update_?issue")
REPO = "hnishim/whereiam"
UUID = r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}"
# Linear accepts both the status name and the team's completed status ID.
DONE = {"done", "completed", "1b2b8d4e-d2b4-4a0a-bd59-dfb62991ff23"}
ISSUE_ID = r"[A-Z][A-Z0-9_]*-[1-9][0-9]*"


class Blocked(Exception):
    """Hold an attempted completion."""


class Missing(Exception):
    pass


def require(ok, reason):
    if not ok:
        raise Missing(reason)


def delivery(plan, *, automatic=False):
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
    if automatic:
        # Later edits to the same files need judgment. Only block a full rollback.
        if not git("diff", "--no-ext-diff", "--name-only", base, sha, "--", *paths):
            raise Blocked("公開先の対象ファイルがすべて基準版のままです。登録した対象と公開先を照合してください")
        return
    require(not git("diff", "--no-ext-diff", "--name-only", candidate, sha, "--", *paths),
            "候補と公開先の対象ファイルが一致しません。統合結果と後続変更を照合してください")
    destinations = plan["deploy"]
    if destinations == "不要":
        return
    require(isinstance(destinations, list) and destinations, "必須反映先または反映不要の指定が必要です")
    for directory in destinations:
        root = Path(directory)
        require(root.is_absolute() and root.is_dir(), "実利用先を確認してください")
        # hooks-setup links the Codex hooks directory to Harness hooks/runtime.
        hooks = root / "hooks"
        linked_runtime = False
        if root == home() and hooks.is_symlink() and any(p.startswith(b"hooks/") for p in paths):
            runtime = hooks.resolve(strict=True)
            linked_runtime = (runtime.parts[-2:] == ("hooks", "runtime")
                              and b"worktree " + os.fsencode(runtime.parents[1])
                              in git("worktree", "list", "--porcelain", "-z").split(b"\0"))
            if linked_runtime:
                require((runtime / "linear_completion.py").is_file(),
                        f"実利用先の {hooks / 'linear_completion.py'} を確認してください")
        entries = git("ls-tree", "-rz", candidate, "--", *paths)
        expected = {}
        for entry in entries.split(b"\0")[:-1]:
            meta, path = entry.split(b"\t", 1)
            mode, kind, blob = meta.split()
            require(kind == b"blob", "サブモジュールは自動検証できません")
            expected[path] = (mode, blob)
        for path in paths:
            file = root / os.fsdecode(path)
            if linked_runtime:
                if path == b"hooks/README.md" and expected.get(path, (None,))[0] == b"100644":
                    continue  # Published documentation outside the installed runtime.
                if path.startswith(b"hooks/runtime/"):
                    file = hooks / os.fsdecode(path[len(b"hooks/runtime/"):])
            reason = f"実利用先の {file} が候補と一致しません。反映結果と後続変更を照合してください"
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
    tool = event["tool_name"]
    if not (LINEAR.fullmatch(tool) or GITHUB.fullmatch(tool)):
        return
    args = event["tool_input"]
    if isinstance(args, str):
        args = json.loads(args)
    if GITHUB.fullmatch(tool):
        if str(args.get("repository_full_name")).lower() != REPO or args.get("state") != "closed":
            return
        if args.get("state_reason") in ("not_planned", "duplicate"):
            return
        strict_check(f"WIA#{args['issue_number']}")
        return
    state = args.get("state")
    values = list(state.values()) if isinstance(state, dict) else [state]
    values.extend(args.get(k) for k in ("stateId", "status", "statusId"))
    if not any(str(value).strip().lower() in DONE for value in values):
        return
    issue = args.get("issue") or args
    key = str(issue.get("id", ""))
    if re.fullmatch(UUID, key.lower()):
        link = binding(key)
        require(link.exists(), "LinearのUUIDとHIR番号の対応が未確認です")
        key = json.loads(link.read_text())["identifier"]
        require(re.fullmatch(r"HIR-[1-9][0-9]*", key), "Linearの対応を確認してください")
        if record_path(key).exists() or record_path(key).with_suffix(".latest").exists():
            strict_check(key)
            return
    require(re.fullmatch(ISSUE_ID, key.upper()), "Linearの識別子を確認してください")
    verify(key.upper(), automatic=True)


def strict_check(key):
    try:
        verify(key)
    except (Missing, OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        raise Blocked("登録・反映を照合できません。" + str(error)) from error


def home():
    return Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))


def binding(uid):
    require(re.fullmatch(UUID, uid.lower()), "LinearのUUIDを確認してください")
    return home() / "linear-completion" / "ids" / (uid.lower() + ".json")


def bind(identifier, uid):
    require(re.fullmatch(r"HIR-[1-9][0-9]*", identifier), "HIR番号を確認してください")
    path = binding(uid)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x") as stream:
            json.dump({"identifier": identifier}, stream)
    except FileExistsError:
        pass
    require(json.loads(path.read_text()) == {"identifier": identifier}, "登録済みの対応と異なります")


def preflight(key, data):
    repo = data["repo"]
    require(repo["repository_full_name"] == REPO and str(repo["id"]) == "1470945105"
            and repo["visibility"] == "private" and repo["archived"] is False,
            "非公開の対象リポジトリを確認してください")
    require(data["actor"] == "hnishim-agent" and repo["permissions"]["push"] is True,
            "操作主体と権限を確認してください")
    if key != "new":
        require(re.fullmatch(r"wia#[1-9][0-9]*", key), "wia#番号を指定してください")
        issue = data["issue"]
        number = int(key[4:])
        require(issue["issue_number"] == number and "pull_request" not in issue
                and issue["url"] == f"https://github.com/{REPO}/issues/{number}",
                "対象Issueを確認してください")


def record_path(issue):
    if re.fullmatch(r"WIA#[1-9][0-9]*", issue):
        return home() / "github-completion" / REPO / (issue[4:] + ".json")
    require(re.fullmatch(ISSUE_ID, issue), "既存のIssue識別子（例 HIR-123）をidに指定してください")
    return home() / "linear-completion" / (issue + ".json")


def verify(issue, *, automatic=False):
    path = record_path(issue)
    snapshot = path.with_suffix(".latest")
    if not path.exists() and not snapshot.exists():
        if automatic:
            return
        raise Missing("公開対象の登録がありません")
    record = json.loads((path if path.exists() else snapshot).read_text())
    if record.get("revoked") is True:
        raise Blocked("承認の撤回が記録されています。本人の最新の判断を確認してください")
    if snapshot.exists() and path.exists():
        backup = json.loads(snapshot.read_text())
        if backup.get("revoked") is True:
            raise Blocked("控えに承認の撤回が記録されています。本人の最新の判断を確認してください")
        require(record == backup, "登録と控えが異なります。対象を照合してください")
    if record["publication"] == "対象なし":
        require(record["reason"].strip(), "公開不要の根拠が必要です")
        return
    plans = record["publication"]
    require(isinstance(plans, list) and plans, "公開対象を指定してください")
    for plan in plans:
        delivery(plan, automatic=automatic)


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
    save(snapshot, record)
    saved = save(path, record)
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
    action.add_argument("--bind-linear", nargs=2, metavar=("HIR-N", "UUID"))
    action.add_argument("--preflight-github", metavar="new|wia#N")
    action.add_argument("--check")
    action.add_argument("--restore")
    action.add_argument("--revoke")
    action.add_argument("--prepare")
    parser.add_argument("--workflow", choices=["implementation"], required="--prepare" in sys.argv)
    parser.add_argument("--thread", help=argparse.SUPPRESS)  # Legacy calls only.
    scope = parser.add_mutually_exclusive_group(required="--prepare" in sys.argv)
    scope.add_argument("--git", nargs="+", action="append")
    scope.add_argument("--reason")
    args = parser.parse_args()
    if args.bind_linear:
        bind(*args.bind_linear)
    elif args.preflight_github:
        preflight(args.preflight_github, json.load(sys.stdin))
    elif args.prepare:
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
            print(issue, "の控えを復元し、登録内容を検査しました（本人の判断は別途確認）")
    else:
        verify(args.check.upper())
        print("登録範囲の照合が完了しました。本人の承認・完了指示や稼働状態は判定していません。")


def deadline(*_):
    raise Missing("検査が時間内に終わりません。公開先への接続と反映範囲を確認してください")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        try:
            cli()
        except (Blocked, Missing, OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
            sys.exit(str(error))
        sys.exit()
    signal.signal(signal.SIGALRM, deadline)
    signal.alarm(24)
    try:
        check(json.load(sys.stdin))
    except Blocked as error:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": "完了を保留します。" + str(error),
        }}, ensure_ascii=False))
    except (Missing, OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        # Inconclusive diagnostics are not a veto or proof of completion.
        print("公開状態を自動判定できません。別途確認してください。", type(error).__name__, file=sys.stderr)
