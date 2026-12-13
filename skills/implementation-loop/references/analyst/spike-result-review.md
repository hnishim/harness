# Spike Result Review

Planとresultの証拠から次の判断が可能か独立に評価する。BUG_INVESTIGATION_RESULT は再現事実・代替仮説を識別する証拠と反証・根本原因の因果関係を評価する。証拠不足や修正成功だけではDECISION_READYにしない。

JSON objectのみ。キー: phase, issue, mode, test_decision, relations_snapshot, candidate_commit, review_context, decision, findings, blocker, approved_tests。 test_decision、relations_snapshot、candidate_commit、review_context、approved_tests はnull。
判定: DECISION_READY（findings=[]、blocker=null）、CHANGES_REQUIRED、MATERIAL_DEVIATION、BLOCKED（blockerに理由）。
変更要求の指摘は1件以上。指摘: id, category, evidence, impact, required_change。category: acceptance, safety, bug, scope-removal。
