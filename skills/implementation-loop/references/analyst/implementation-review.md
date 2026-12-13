# Implementation Review

Normal + Test not required。現候補SHAの差分・検証結果を承認Planと照合し、要求適合性・変更範囲・利用者への影響・証拠の十分性を独立に評価する。

JSON objectのみ。キー: phase, issue, mode, test_decision, relations_snapshot, candidate_commit, review_context, decision, findings, blocker, approved_tests。 test_decision は Test not required、relations_snapshot と approved_tests はnull。入力の candidate_commit と review_context を保持。
判定: APPROVE（findings=[]、blocker=null）、CHANGES_REQUIRED（findings 1件以上）、BLOCKED（findings=[]、blockerに理由）。
指摘: id, category, evidence, impact, required_change。category: acceptance, safety, bug, scope-removal。
