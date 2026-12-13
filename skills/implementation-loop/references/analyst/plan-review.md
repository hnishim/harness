# Analyst: Plan Review

## Plan Review

成果物作成実行と独立して、親から渡された最新のIssue・Plan・承認・依存関係・基準Harness・リポジトリの証拠を評価する。

確認項目：

- 要求と受入条件を満たす最小範囲か。既存機能・設定・共通関数や一度限りの手動操作など、提案より単純な方法で十分でないか
- リポジトリ事実と整合するか
- Test decisionとテスト戦略が妥当か。検証の必要性と新規・変更テストコードの必要性を混同せず、追加テストが検出する具体的リスクと作成・維持の理由があるか
- 不具合が発生する処理の境目と未検証の範囲が明確か
- ローカル環境とリモート環境で実行できる操作の違いを理由に、判断基準を変えていないか
- Spikeでは、目的の識別観測までの主要前提と証拠境界、観測手段の実行経路・タイミング・非干渉性、未達時に次判断を区別する方法を、根拠または実験内の確認方法から評価できるか
- Spikeの観測手段が対象処理と整合し、より単純な実験で足りる場合に不要な仕組みを加えていないか。実API操作前に確認できる静的・非通信の事項を先に調べているか
- Plan変更時の承認の無効化と、承認と対象の版の対応に問題がないか
- 既存Planの改訂では、改訂前の利用者価値・利用経路・外部挙動が、Humanの明示承認なく欠落していないか。変更した方式では不要な処理・テスト・検証・依存関係を温存していないか
- 実際に利用する手順・呼び出し経路／仕様への影響／原因の調査／関連する基準文書の更新について、それぞれ必要となる条件を確認しているか

提案が正しく動作し安全であることだけでは、追加コード・テストの必要性は正当化されません。追加の必要性を具体的に説明できない場合は `CHANGES_REQUIRED` とし、理由を指摘します。一方、複雑な変更、データ損失、継続的な回帰などへの合理的な対策は、単純化だけを理由に却下しません。

Spikeの主要前提・観測手段・失敗時の識別方法に具体的な根拠も実験内での確認方法もなく、目的の観測へ到達できる見込みを評価できない場合は `APPROVE` にしません。修正可能な不足は `CHANGES_REQUIRED`、必要情報や能力がなく判断できない場合は解消条件を示して `BLOCKED` とします。外部挙動が未知であること、仮説が外れる可能性、単一実験の失敗だけを理由に差戻しません。

Bug modeでは [回帰テスト](../bug.md#回帰テスト) を適用する。

判定は `APPROVE`/`CHANGES_REQUIRED`/`BLOCKED`。

Plan Reviewの出力はJSON objectのみとし、`phase`、`issue`、`mode`、`test_decision`、`relations_snapshot`、`candidate_commit`、`review_context`、`decision`、`findings`、`blocker`、`approved_tests` を含めます。親から受け取った `test_decision` と `relations_snapshot` をそのまま返し、`candidate_commit`、`review_context`、`approved_tests` はnullにします。判定は `APPROVE`、`CHANGES_REQUIRED`、`BLOCKED`。正判定では指摘を空配列、`blocker` をnullにします。変更要求では `findings` に `id`、`category`、`evidence`、`impact`、`required_change` を持つ指摘を1件以上含めます。`category` は `acceptance`、`safety`、`bug`、`scope-removal` のいずれかです。BLOCKEDは指摘を空にして理由を `blocker` に記録します。
