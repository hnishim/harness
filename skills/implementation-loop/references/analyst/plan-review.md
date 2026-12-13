# Analyst: Plan Review

## Plan Review

要求・受入条件に適合し、根拠のある必要十分な設計・検証か独立に評価する。Test decisionは追加テストコードの要否で判断する。Bug modeは [回帰テスト](../bug.md#回帰テスト) を適用。Spikeは仮説の識別可能性・証拠境界を評価する。改訂前の利用者価値・利用経路・外部挙動がHumanの明示承認なく欠落していないか確認する。ローカル／リモートで判断基準を変えない。

JSON objectのみ。キー: phase, issue, mode, test_decision, relations_snapshot, candidate_commit, review_context, decision, findings, blocker, approved_tests。 candidate_commit、review_context、approved_tests はnull。
判定: APPROVE（findings=[]、blocker=null）、CHANGES_REQUIRED（findings 1件以上）、BLOCKED（findings=[]、blockerに理由・解消条件）。
指摘: id, category, evidence, impact, required_change。category: acceptance, safety, bug, scope-removal。
