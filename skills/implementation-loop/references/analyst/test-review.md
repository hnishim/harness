# Test Review

成果物を作成した実行とは独立して最新Plan、テスト候補、manifest、基準Harnessを評価する。

最低限確認します。

- 受入条件を実装詳細ではなく振る舞いとして検証するか
- 不具合が発生し得る処理の境目を、その失敗が起きる層のテストで直接検証しているか
- 能力不足、承認失効、close、Git安全条件等の組合せは、単なるキー存在ではなく代表入力を使うシナリオで検証されるか
- 模擬環境や静的検査だけの結果を、実際の環境で正常に動作した証拠として扱っていないか
- Approved testsを実装から固定・再実行できるmanifestか
- 新規・変更テストを、移行用／恒久的な回帰テスト用に適切に分類しているか
- 移行用テストの終了条件が明確か。恒久CIへ残す場合は合理的な保持理由があるか
- 恒久回帰用テストの期待値が製品要件・契約に由来し、現行コードの動作をそのまま期待値にしただけのテストになっていないか
- ローカル／リモートでの実装、GitHubからの読取り、CI結果の確認を組み合わせても、既存のGit操作の安全条件を弱めないか

寿命分類は [テスト寿命管理](../implementer/test-implementation.md#テスト寿命管理) の該当箇所を適用する。Bug modeでは [回帰テスト](../bug.md#回帰テスト) を適用する。

Test Reviewの出力はJSON objectのみとし、`phase`、`issue`、`mode`、`test_decision`、`relations_snapshot`、`candidate_commit`、`review_context`、`decision`、`findings`、`blocker`、`approved_tests` を含めます。親から渡された `phase`、`issue`、`mode`、`test_decision`、`relations_snapshot` を維持し、`candidate_commit` と `review_context` はnullにします。判定は `TESTS_APPROVED`、`TESTS_CHANGES_REQUIRED`、`PLAN_INCOMPLETE`、`BLOCKED`。指摘には `id`、`category`、`evidence`、`impact`、`required_change` を含め、`category` は `acceptance`、`safety`、`bug`、`scope-removal` のいずれかです。承認時だけ入力された承認候補を `approved_tests` にそのまま返し、それ以外はnullにします。
