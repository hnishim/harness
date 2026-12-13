# テスト実装／テストレビュー

通常課題の `Test required` で使用します。

## Test Implementation

[Implementer: Test Implementation](implementer/test-implementation.md) を渡し、実装本体を混ぜずテストだけを作成させます。

テストを候補ブランチのrefにコミットした後、同じ入力から常に同じ内容となるよう次のmanifestを作成し、approvalに現在の値として保存します。

- `paths`: リポジトリ相対パスの辞書順集合
- `content_sha256`: 各パスの内容SHA-256
- `manifest_hash`
- `rerun_command`
- `manual_checks`
- `unverified`
- `test_lifetimes`: 各新規・変更テストについて `test_id`、`classification`、`end_condition`、`retention_reason` を持つ、維持・削除条件の記録

寿命情報の意味は [テスト寿命管理](implementer/test-implementation.md#テスト寿命管理) に従います。

この段階のmanifestはレビュー対象であり、まだ承認されていません。

## 承認済みテストの欠陥からの差戻し

Implementationなどの進行中に、具体的な確認結果から承認済みテスト自体の欠陥が確定した場合は、Statusを維持する専用副状態を新設せず `workflow.toml[phase_return]` の汎用差戻しでTest Implementationへ戻します。原因を本体実装とテストのどちらに帰属するか判断できない場合は先に停止します。変更しない承認済みPlan、baseline、候補ref・履歴、影響しない本体実装を保持し、旧テストmanifestに対するTest Review承認を無効化し、旧CI・受入の結果を新しい候補には利用しません。テスト候補を修正するコミットでは強制更新を使わず、変更前後の各テストhashを再計算して新manifestを作成します。旧承認や旧CIを新manifestへ流用せず、通常の独立Test Reviewを受けます。独立したレビュー担当がいなければ、テストを未承認のまま停止します。

## Test Review

成果物を作成した実行とは独立した読み取り専用のレビュー担当が、最新Plan、テスト候補、manifest、基準Harnessを再取得してレビューします。

Reviewerへ [Analyst: Test Review](analyst/test-review.md) を渡し、受入条件とmanifestの妥当性を確認させます。

判定は `TESTS_APPROVED`/`TESTS_CHANGES_REQUIRED`/`PLAN_INCOMPLETE`/`BLOCKED`。

TESTS_APPROVEDでは、レビュー対象manifestを `approved_tests_manifest` としてapprovalへ固定し、そのmanifest hashと判定を保存します。変更要求・Plan不足・BLOCKEDの具体的な理由は、追記専用の履歴に保存します。

Test Reviewでは追加のHuman確認gateを要求しません。`TESTS_APPROVED` では、manifestとReviewer判定をapprovalへ固定した後、判定を `workflow.toml` へ適用して `Implementation` へ遷移し、本来のnext actorであるAgentへAssigneeを更新してreadbackします。他の停止条件がなければ同じ実行でImplementationへ継続します。

Reviewerの出力契約は [Analyst: Test Review](analyst/test-review.md) に従います。

## Implementation開始条件

Implementation開始時は、Git上のapproved testパス集合と各内容SHA-256を再計算し、approved manifestと完全一致することを確認します。一致しなければTest Review承認を失効させます。

実装中はapproved test成果物を変更対象から除外します。
