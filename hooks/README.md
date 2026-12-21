# Linearの完了前検査

受入と公開の順序、必要な検証、反映範囲は適用中のスキルとIssueに従います。検査はDoneの書込み直前だけです。受入報告時に次の手順を使います。既に受入済みで記録がない案件は、既存の承認と公開先を人間が照合し、Linearで直接完了できます。

1. Codexのホーム（`CODEX_HOME`、既定は `~/.codex`）の `linear-completion/HIR-123.json` に下記形式で保存します。ファイル名は大文字のIssue識別子、threadは受入を行う親スレッドのIDです。秘密情報や認証情報を含むURLは保存しません。
2. `python3 "$HOME/.codex/hooks/linear_completion.py" --marker "$HOME/.codex/linear-completion/HIR-123.json"` の出力を受入報告の独立した一行としてそのまま表示し、反映先・不要の根拠も説明します。ホームを変更している場合は読み替えます。
3. 直後の利用者の回答「承認します」「受入承認」「受け入れます」「受入れでよい」「受け入れ、クローズ」「受入OK」「承認」を照合します。implementation-loopでは「承認します。クローズしてください」または受入後に別途「クローズしてください」が必要です。条件付き回答、後続の別指示、対象変更、記録欠損は自動判定を止めます。既存の指示を勝手に言い換えたり会話履歴を編集したりしません。
4. Doneには `save_issue(id="HIR-123", state="Done")` を使います。拒否時は理由に従い、公開先の取得・反映・証跡を確認します。結果が変わった場合は再評価します。拒否を別経路で回避しません。

```json
{
  "workflow": "implementation",
  "thread": "00000000-0000-0000-0000-000000000001",
  "publication": [{
    "repo": "/absolute/path/to/repo",
    "origin": "git@github.com:owner/repo.git",
    "branch": "main",
    "base": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "candidate": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "deploy": ["/absolute/path/to/active/tree"]
  }]
}
```

- 公開先ごとに基準版・候補の完全なSHAと、リポジトリと同じ構成の実利用ディレクトリを指定します。反映不要なら `"deploy": "不要"` とします。公開対象のない調査・文書等では配列を `"publication": "対象なし"` に置き換え、同じ階層に `"reason": "調査結果の報告のみ"` を加えます。公開・反映を省略する場合は受入報告に根拠と該当範囲を示し、利用者の回答にも「公開不要。受け入れます」「受入れでよい。反映不要」など該当する明示が必要です。通常の受入だけでは省略できません。
- originの先端を毎回照会します。変更パスの内容・モード・削除を比較するため、別SHAへの統合や無関係な並行変更は許容します。同じファイルへの追加変更、未取得の履歴、生成物だけの配布、サブモジュール等は自動確認できない場合があります。ファイルの一致が証明するのは配置までです。
- [implementation](../skills/implementation/SKILL.md) または [implementation-loopの完了手順](../skills/implementation-loop/references/close.md) とIssue・計画を正本とします。担当者はそこで必要とされた設定適用・再起動・実稼働確認等の結果を対象版とともにLinearに残し、必須工程が未確認ならDoneを送らず再開条件を記録します。フックは個別の稼働状態を判定しません。
- 検査は会話記録と受入対象の対応、指定されたGitとファイルの実状態に限ります。対象の選定、要件の網羅、CI、公開不要の判断、スレッドの真正性は保証しません。記録の改ざんや照合後の変更を防ぐ仕組みではありません。

## 制御範囲

[Codex Hooksの仕様](https://developers.openai.com/codex/hooks/) に従い、設定を導入・信頼した環境で、直接およびコードモード内のMCP呼出しに対するPreToolUseを使います。現行プラグインはコードモードで `mcp__codex_apps__linear_save_issue`、フック入力で `mcp__codex_apps__linear__save_issue` となり、 `id` と `state` を使います。テンプレートの別名も対象です。Done、Completed、HIRチームのDoneのIDを検査します。別チームの状態ID、改名、未知のツール名、テンプレートによる暗黙の状態指定には対応しません。

Web・モバイル・他クライアント、シェルからのAPIや外部自動化、フック未導入・無効・起動失敗の環境では拒否できません。フックのないリモート環境や会話記録を参照できない環境では、証跡を残し確認可能な環境へ引き継ぎます。全経路の強制には書込み権限を検査付きサービスへ集約する必要があります。SessionStartでは将来の公開状態を確認できず、PostToolUseやStopでは書込み済みなので追加していません。
