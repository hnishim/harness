# Linearの完了前検査

本人の判断は、担当者が会話やLinearの記録からIssue・対象版・範囲に照らして確認します。受入、公開・反映、クローズを区別し、最新の制限や撤回を優先します。スレッドの移動、決まった回答文、識別行は不要です。担当交代時も同じ判断を引き継ぎます。

完了条件は [implementation](../skills/implementation/SKILL.md) または [implementation-loop](../skills/implementation-loop/references/close.md) とIssueに従います。必要な検証、公開・反映、稼働確認を済ませてからDoneにします。フックの通過はこれらの証明になりません。

## 自動で保留する場合

Linearの完了操作で、該当Issueに次の記録がある場合だけ保留します。

- `--revoke` で撤回を記録済みの場合。本人が改めて承認したことを確認してから、対象を再登録します。
- 登録した候補の変更対象が、公開先ですべて基準版と同じ場合。登録先、統合結果、取り消しの有無を確認し、古い登録なら現在の対象に更新します。

未登録、通信失敗、後続変更などで判断できない場合は自動拒否しません。会話ログは読みません。旧記録のスレッドIDは無視します。登録は任意です。フックの有効・無効にかかわらず、必要な事実を確認できない場合は不足分を調べ、未確認のまま完了にしません。

## 公開・反映の照合を補助するコマンド

```sh
hook="${CODEX_HOME:-$HOME/.codex}/hooks/linear_completion.py"
python3 "$hook" --prepare HIR-123 --workflow implementation \
  --git "$repo" main "$base" "$candidate" "$active"
python3 "$hook" --check HIR-123
```

- `--git` は公開先ごとに指定します。反映不要なら反映先を `不要`、公開対象がなければ `--git` の代わりに `--reason "調査結果のみ"` とします。省略の可否は本人の指示とIssueで確認します。
- `--check` は登録した変更対象の内容・モード・削除を公開先と反映先で照合します。後続変更や生成物の配布で一致しない場合は、差分と実際の反映方法を確認します。旧版を上書き反映しません。
- 登録はCodexホームの `linear-completion/HIR-123.json` と控えの `.latest` に保存します。控えの内容が正しければ `--restore HIR-123` で復元できます。撤回は `--revoke HIR-123` で記録できます。コマンドはLinearに書き込みません。

自動検査は設定が有効なCodexのPreToolUseで、対応するLinearのIssue操作にIssueキーとDone、Completed、またはHIRのDoneの状態IDが明示された場合に限ります。UUIDのみの指定、一括操作、他のクライアントは対象外です。
