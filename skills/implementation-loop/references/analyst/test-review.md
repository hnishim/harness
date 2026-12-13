# Test Review

受入条件と回帰リスクを必要十分に検証するテストか独立に評価する。実環境と模擬・静的検証の証拠を区別し、Git安全条件と承認manifestの固定・再現性を確認する。[テスト寿命管理](../implementer/test-implementation.md#テスト寿命管理) と、Bug modeでは [回帰テスト](../bug.md#回帰テスト) を適用する。

JSON objectのみ。キー: phase, issue, mode, test_decision, relations_snapshot, candidate_commit, review_context, decision, findings, blocker, approved_tests。 candidate_commit、review_context はnull。
判定: TESTS_APPROVED, TESTS_CHANGES_REQUIRED, PLAN_INCOMPLETE, BLOCKED。承認時のみ入力された承認候補を approved_tests にそのまま返し、他はnull。
指摘: id, category, evidence, impact, required_change。category: acceptance, safety, bug, scope-removal。
