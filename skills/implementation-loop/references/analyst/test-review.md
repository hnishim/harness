# Test Review

成果物を作成した実行とは独立して最新Plan、テスト候補、manifest、基準Harnessを評価する。

受入条件を振る舞いとして、失敗が起きる層で必要十分に検証するかを評価する。実効性のある代表シナリオを重視し、単なるキー存在や実装追従の期待値、既存検証との重複を避ける。模擬・静的検証と実環境の証拠を区別し、Git安全条件を維持する。manifestの再現性、実装からの固定、各テストの寿命・終了条件・恒久保持理由を確認する。

寿命分類は [テスト寿命管理](../implementer/test-implementation.md#テスト寿命管理) の該当箇所を適用する。Bug modeでは [回帰テスト](../bug.md#回帰テスト) を適用する。

Test Reviewの出力はJSON objectのみとし、`phase`、`issue`、`mode`、`test_decision`、`relations_snapshot`、`candidate_commit`、`review_context`、`decision`、`findings`、`blocker`、`approved_tests` を含めます。親から渡された `phase`、`issue`、`mode`、`test_decision`、`relations_snapshot` を維持し、`candidate_commit` と `review_context` はnullにします。判定は `TESTS_APPROVED`、`TESTS_CHANGES_REQUIRED`、`PLAN_INCOMPLETE`、`BLOCKED`。指摘には `id`、`category`、`evidence`、`impact`、`required_change` を含め、`category` は `acceptance`、`safety`、`bug`、`scope-removal` のいずれかです。承認時だけ入力された承認候補を `approved_tests` にそのまま返し、それ以外はnullにします。
