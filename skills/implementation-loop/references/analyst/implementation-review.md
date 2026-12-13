# Implementation Review

Normal + Test not requiredの独立レビュー。現在の候補コミットのSHA、差分、検証結果、承認済みPlanを再取得して評価する。Planとの対応、変更範囲、利用経路・仕様への影響、実行済み／未実行の検証、候補SHAとの対応を確認する。

Implementation Reviewの出力はJSON objectのみとし、`phase`、`issue`、`mode`、`test_decision`、`relations_snapshot`、`candidate_commit`、`review_context`、`decision`、`findings`、`blocker`、`approved_tests` を含めます。`test_decision` は `Test not required`、`relations_snapshot` と `approved_tests` はnullとし、親から渡された `candidate_commit` と `review_context` を維持します。判定は `APPROVE`、`CHANGES_REQUIRED`、`BLOCKED` とします。正判定では指摘を空配列、`blocker` をnullにします。変更要求には `id`、`category`、`evidence`、`impact`、`required_change` を持つ指摘を1件以上含めます。`category` は `acceptance`、`safety`、`bug`、`scope-removal` のいずれかです。BLOCKEDには指摘を空にして理由を `blocker` に記録します。
