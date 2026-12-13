# Spike Result Review

成果物を作成した実行とは独立し、最新Plan、result、証拠、対象リポジトリを評価する。

判定は `DECISION_READY`、`CHANGES_REQUIRED`、`MATERIAL_DEVIATION`、`BLOCKED`。`BUG_INVESTIGATION_RESULT` がある場合、症状と再現が観測事実か、原因仮説と代替仮説を識別する観測、反証根拠、確認した根本原因の因果関係を評価します。証拠が不足する場合や修正成功しか根拠がない場合は `DECISION_READY` にしません。

Result Reviewの出力はJSON objectのみとし、`phase`、`issue`、`mode`、`test_decision`、`relations_snapshot`、`candidate_commit`、`review_context`、`decision`、`findings`、`blocker`、`approved_tests` を含めます。`test_decision`、`relations_snapshot`、`candidate_commit`、`review_context`、`approved_tests` はnullにします。正判定では指摘を空配列、`blocker` をnullにし、変更要求には `id`、`category`、`evidence`、`impact`、`required_change` を持つ指摘を1件以上含めます。`category` は `acceptance`、`safety`、`bug`、`scope-removal` のいずれかです。BLOCKEDには判断不能の理由を記録します。
