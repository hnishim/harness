#!/bin/bash
set -euo pipefail
SCRIPT_DIR=$(cd -- "$(dirname -- "$0")" && pwd)
SOURCE="$SCRIPT_DIR/../openai-instructions.md"
[ -f "$SOURCE" ] || { printf '[ERROR] source file is missing: %s\n' "$SOURCE" >&2; exit 1; }

for required in \
    'implementation-loop' \
    '`implementation-loop` を既定とする' \
    'ユーザーが `$implementation` を指定' \
    'Linearの最新の作業記録で同方式の継続' \
    '以下は `implementation-loop` にのみ適用' \
    'workflow.toml' \
    'worktree' \
    'Closeでは受入・明示指示・公開先の実状態を照合' \
    'ローカル反映が必要なら実利用まで確認' \
    'Bug/Spike' \
    '独立レビュー担当' \
    'Local-only検証' \
    'Git CLIを使用する' \
    'git-add-commit-push' \
    'GitHubプラグイン'; do
    /usr/bin/grep -Fq -- "$required" "$SOURCE" || {
        printf '[ERROR] routing invariant is missing: %s\n' "$required" >&2
        exit 1
    }
done

remote_backend_line=$(/usr/bin/grep -E 'worktree.*(使え|利用できな).*GitHub|GitHub.*worktree.*(使え|利用できな)' "$SOURCE" || true)
[ -n "$remote_backend_line" ] || {
    printf '[ERROR] unavailable local worktree must route to a GitHub backend\n' >&2
    exit 1
}
for remote_required in 'implementation-loop' 'remote Git backend' '候補ブランチ'; do
    printf '%s\n' "$remote_backend_line" | /usr/bin/grep -Fq -- "$remote_required" || {
        printf '[ERROR] remote backend must use the shared workflow and candidate branch: %s\n' "$remote_required" >&2
        exit 1
    }
done

retry_contract_line=$(/usr/bin/grep -E 'Git操作.*拒否.*再試行|再試行.*Git操作.*拒否' "$SOURCE" || true)
[ -n "$retry_contract_line" ] || {
    printf '[ERROR] rejected Git operations must have a retry path\n' >&2
    exit 1
}
printf '%s\n' "$retry_contract_line" | /usr/bin/grep -Eq '同じ操作.*(一度だけ|1回だけ)|再試行.*(一度だけ|1回だけ)' || {
    printf '[ERROR] Git retry must be bounded to one attempt of the same operation\n' >&2
    exit 1
}
printf '%s\n' "$retry_contract_line" | /usr/bin/grep -Eq '再試行が成功した場合.*(続行|継続)' || {
    printf '[ERROR] successful Git retry must continue the workflow\n' >&2
    exit 1
}
printf '%s\n' "$retry_contract_line" | /usr/bin/grep -Eq '再試行後.*失敗.*(停止|skip)' || {
    printf '[ERROR] failed Git retry must stop or skip\n' >&2
    exit 1
}
printf '%s\n' "$retry_contract_line" | /usr/bin/grep -Eq '通常.*macOS.*実行環境|macOS.*通常.*環境' || {
    printf '[ERROR] retry must use the normal macOS execution environment\n' >&2
    exit 1
}

for readonly_required in \
    '読み取り専用Git操作' \
    '既定のsandbox経路'; do
    /usr/bin/grep -Fq -- "$readonly_required" "$SOURCE" || {
        printf '[ERROR] read-only Git routing contract is missing: %s\n' "$readonly_required" >&2
        exit 1
    }
done

metadata_contract_line=$(/usr/bin/grep -E 'メタデータ.*Git操作.*(fetch|pull|merge|commit|push)' "$SOURCE" || true)
[ -n "$metadata_contract_line" ] || {
    printf '[ERROR] metadata-writing Git operations must have an execution-environment contract\n' >&2
    exit 1
}
for metadata_required in \
    'sandboxで試す前に' \
    '`sandbox_permissions: "require_escalated"`' \
    '利用できない場合は' \
    '広い `.rules` のallowを追加せず停止'; do
    printf '%s\n' "$metadata_contract_line" | /usr/bin/grep -Fq -- "$metadata_required" || {
        printf '[ERROR] preflight Git execution-environment contract is missing: %s\n' "$metadata_required" >&2
        exit 1
    }
done
printf '%s\n' "$metadata_contract_line" | /usr/bin/grep -Eq '通常.*macOS.*実行環境|macOS.*通常.*環境' || {
    printf '[ERROR] metadata-writing Git operations must require the normal macOS environment\n' >&2
    exit 1
}

agent_account_rule=$(/usr/bin/grep -E 'AIエージェント専用アカウント.*のみ' "$SOURCE" || true)
[ -n "$agent_account_rule" ] || {
    printf '[ERROR] exclusive agent account rule is missing\n' >&2
    exit 1
}
printf '%s\n' "$agent_account_rule" | /usr/bin/grep -Eq '[[:alnum:]._%+-]+@[[:alnum:].-]+\.[[:alpha:]]{2,}' || {
    printf '[ERROR] exclusive agent account rule must name a valid email address\n' >&2
    exit 1
}

for email_required in \
    'AIエージェント専用アカウント' \
    'それ以外のメールアドレスをエージェント専用として扱わない' \
    '本人用アカウント' \
    'AIによる受信・整理・処理' \
    '本人名義' \
    '読み取り・検索・送信・下書き作成' \
    '明示的に選択' \
    '暗黙に別アカウントへフォールバックしない' \
    '個別指定を優先'; do
    /usr/bin/grep -Fq -- "$email_required" "$SOURCE" || {
        printf '[ERROR] email account routing invariant is missing: %s\n' "$email_required" >&2
        exit 1
    }
done

printf '%s\n' '[PASS] openai-instructions implementation routing contract'
