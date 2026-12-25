# LinearとWhereiamの完了前検査

[実装・受入の手順](../skills/implementation/SKILL.md)に従い、管理先、本人の最新判断、承認対象版と範囲、公開・反映、終了許可を別々に確認します。会話ログは読みません。旧記録のスレッドIDは無視します。

## 操作前の照合

```sh
hook="${CODEX_HOME:-$HOME/.codex}/hooks/linear_completion.py"
python3 "$hook" --bind-linear HIR-123 "$uuid"
python3 "$hook" --preflight-github 'wia#123' < "$metadata"
```

Linearの直接取得で返った識別子とUUIDの組を使います。既存の対応と競合すれば停止します。GitHubは書込み直前のプラグイン取得結果から、以下の形式で必要な項目だけを渡します。新規は `new` を指定し、issueを省きます。PRを示す pull_request があれば省略せず渡します。

```json
{
  "actor": "hnishim-agent",
  "repo": {
    "repository_full_name": "hnishim/whereiam", "id": "1470945105",
    "visibility": "private", "archived": false, "permissions": {"push": true}
  },
  "issue": {"issue_number": 123, "url": "https://github.com/hnishim/whereiam/issues/123"}
}
```

これは入力値の検査です。自動で接続や再取得はしません。検索での重複確認、個別操作の権限、コメントの作者と対象も別途照合します。公開先・権限が違う場合は書き込みません。

## 受入対象の登録と検査

```sh
key='wia#123'  # Linearの場合は HIR-123
python3 "$hook" --prepare "$key" --workflow implementation \
  --git "$repo" main "$base" "$candidate" "$active"
python3 "$hook" --check "$key"
```

- 公開先ごとに `--git` を指定します。反映不要なら反映先を `不要`、公開自体が不要なら `--git` の代わりに `--reason "調査結果のみ"` とします。
- Codexホーム内で `linear-completion/HIR-123.json` と `github-completion/hnishim/whereiam/123.json` を分けます。各控えは同じ場所の `.latest` です。正しい控えからの復元は `--restore "$key"`、撤回は `--revoke "$key"` です。再承認前に撤回を上書きしません。
- `--check` は統合先と反映先で変更対象の内容、モード、削除を照合します。後続変更や生成物の配布で一致しない場合は実際の差分と配布方法を検証し、旧版を上書き反映しません。

## 自動検査の範囲

設定が有効なCodexのPreToolUseで、WhereiamのGitHub更新（closed、理由がcompletedまたは省略）と、対応付け・公開対象登録済みのLinear UUIDによる完了更新は、撤回・反映漏れ・照合不能を保留します。GitHubの未登録も保留します。中止・重複は達成として扱いません。

従来のLinearキー指定では撤回と全差分の取り消しを拒否し、未登録や通信失敗では自動拒否しません。UUID未対応や未登録のLinear操作も自動判定を前提にできません。CLI、一括操作、別クライアント、PRやコミットによる自動終了は対象外です。経路を問わず最新の判断、リポジトリが定める必須の検証結果（ローカル全件テストや必須CI）、稼働、終了許可を直接確認し、不足があれば終了しません。終了後は理由・状態・担当を再取得します。
