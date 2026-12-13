# Implementation / Acceptance

## Implementation

開始時にPlan、approval、Gitの候補コミット、現在有効な受入済みHarnessを再取得します。Test requiredでは `approved_tests_manifest` のpathsと各内容SHA-256をGit上で再計算し、承認版と完全一致することを確認します。不一致なら実装せずTest Review承認を失効させます。

実装ではapproved testsを変更対象から除外し、Planで承認された範囲だけを変更します。実装中に未承認の仕様変更が必要になった場合は継続せず、確認結果と現在の承認・対象の版の対応に基づき受理済み `workflow.toml[phase_return]` でPlanningへの差戻しを判断します。原因と戻り先が確定しない場合はStatusを推測して変更しません。

修正回は、親から渡された必須対応指摘だけを修正対象とし、承認済みPlanの範囲を維持します。指摘を満たすためにPlan外の変更が必要な場合は、独断で範囲を広げず停止して親へ報告します。

ローカル環境でしか実行できない操作が必要な場合も、ローカルであることだけでは停止主体を決めません。人間がGUI操作やローカルAgent起動などのトリガーを行う必要がある間だけHumanをnext actorとして停止し、トリガー完了後にAgentだけで継続可能ならAgentへ戻します。

実装後は次を確認します。

- Planとの対応
- 変更パスと対象範囲
- Approved testsが不変であること
- 実行可能な自動検証
- CIで検証したコミットと今回の候補コミットのSHA
- ローカル環境でしかできない検証と人間による受入確認で未確認の事項
- 実際に利用する手順・呼び出し経路、仕様への影響、原因の調査、関連する基準文書の更新について、Planで必要とされた項目

未実行の検証をPASSにしません。環境制約で予定した検証ができない場合は、実装不良と区別し、同じ目的・証拠水準を満たす通常の利用経路や受入確認での代替を優先します。確認できない事項は未検証のまま引き継ぎます。検証範囲・受入基準を緩和する場合は人間の明示承認を得て、実質的な変更には通常の再承認手順を適用します。

### 異常時の診断

通常Implementationで次のいずれかが起きた場合、実装を広げず停止し、親エージェントは読み取り専用の `analyst` を診断担当として起動します。

- 同じ原因仮説を2回検証しても失敗する
- 人間の観測とAgentの観測、またはテスト結果と実機挙動が矛盾する
- 承認済みPlan外のfallback、workaround、architecture変更が必要になる
- 探索範囲を大きく拡張する必要がある
- 総当たりまたは全走査が必要になる
- 原因未特定のまま変更が必要、またはcode・environment・observationのどの層の問題か識別できない

通常の仮説検証で一度失敗しただけでは診断へ移しません。Diagnosticは観測事実、矛盾、可能性の高い原因区分、原因を区別する最小の実験1〜3件、処置を返します。処置は現行Planで続行、Planningへ差戻し、外部またはHuman対応、判断不能に分類します。親エージェントは原因と戻り先が確定した場合だけ `workflow.toml[phase_return]` を適用し、next actor規則に従います。判断不能ならStatusを変更せず停止します。Diagnosticは新しいLinear Statusを作らず、Linearの更新も行いません。

## 前の作業工程へ戻す共通手順

通常の完了・Acceptance・Close判断に先立ち、差戻しの必要性と既存Review/Acceptanceの専用遷移で扱えるかを評価します。実施順序・依存関係・検証時期の調整や同等の検証手段への変更が、承認済みの要求・設計・実装方針・受入基準に実質的な影響を与えない場合は、理由と変更内容を既存の履歴に記録し、Planとハッシュを維持して現在の工程から継続します。人間が既存Planの維持と継続を明示した場合も、具体的な実装上の矛盾や安全上の問題がない限り従います。再計画が必要な場合は、成立しなくなった計画上の前提・設計判断・受入条件と具体的な影響を示し、[既存Planへの差戻し](planning.md#既存planへの差戻し) に従います。Spike modeでは、一般の `allowed_modes` 判定と `binding_returns` 検索より先に `workflow.toml[phase_return.spike_plan_return]` だけを評価します。Implementationから `plan_hash` を理由に戻す場合でも、専用表が欠落・不正、条件不一致、確認不能なら `BLOCKED` とし、Statusを維持して一般規則へfallbackしません。Spike専用条件を満たさない場合は通常のSpike手順を続けるか停止し、normal/bugの共通規則へ流しません。

SpikeのPlan差戻しを許可するのは、既知のIssue branch/ref/worktree、基準コミット、現在HEAD、作業差分と、最新Issue・Plan・approval・delivery・追記専用イベント／checkpoint履歴を照合し、当該Issueの候補コミットや由来不明の変更が存在しないと説明できる場合だけです。`candidate_sha: null` や候補記録の不在だけでは候補不存在の証拠になりません。Result Reviewは現在approvalだけでなく全コメント・レビューイベントから実施済み記録がないことを確認します。実施済みの判定がある場合、履歴を取得できない場合、または判断不能なら停止します。承認済みテスト、候補に結び付くCI、完了した受入、Close開始済みなどの有効な後続状態がある場合もこの例外を適用しません。既知の作業範囲・基準・候補の由来を確定できないときに、全ブランチや全作業領域を探索して補完しません。

Spike専用条件を満たす場合は、専用表の `clear_fields` だけを無効化対象にします。旧値、PlanコメントID・旧hash、差戻しの根拠、保持対象を `PHASE_RETURN` 追記専用イベントへ先に記録し、イベントとapproval／deliveryを同じ差戻しID・版に結び付けて保存します。PlanコメントID、現在hash、過去レビュー、Test decision、baseline、診断の観測記録は保持します。未知のapproval構造や追加の有効状態を識別できない場合は停止します。イベント・状態を再取得して整合を確認するまでStatusを変更しません。改訂後のPlanは同じPlanコメントでhashを更新し、旧承認を流用せず、新版への独立Plan Reviewを通してHuman確認を得ます。

Spike以外の汎用差戻しは、未完了normal/bugの `workflow.toml[phase_return]` が認める元Statusと前方ではない戻り先に限定します。レビューStatusからの差戻しは既存のレビュー判定を適用し、Doneやclose開始済みの公開を伴う状態は本契約で巻き戻しません。

テスト欠陥・Plan変更・本体欠陥を混同せず、CIログ、期待値、実装・外部模擬境界、承認Plan hash、テストmanifest／ファイルhash、candidate SHAと許可済みcheckpoint履歴で原因・影響範囲を確認します。重要な矛盾や安全上の不確実性が残る場合、差戻しの原因・影響を判断する根拠が不足する場合、承認と対象の版が一致しない場合、Git候補の作成元・変更履歴を確認できない場合、必要な操作ができない、または必要な確認を得られない場合は停止します。進行調整による具体的な影響を特定できないことだけを理由に再計画や人間判断待ちにしません。正常な承認と影響しない成果物・candidate ref／履歴を保持し、対象のPlan Review、Test Review、Implementation Review、CI、local/human acceptanceだけをTOMLの失効規則により無効化します。状態を戻した事実から旧承認を復活させません。

一意な差戻しID、元Statusと対象Status、理由・証跡、現Plan/test manifest/candidate SHA、失効・保持する対象、再レビューと再検証の要求を不変イベントへ記録します。既存approvalとdeliveryを同一IDと版bindingで更新し、両者とイベントを再取得して整合を確認してからのみStatusを更新します。途中書込みからは既存イベントを再利用して不足分だけ継続し、二重イベント、矛盾するID・版、必要な失効の未反映を検出したら停止します。差戻し先では通常のPlan Review／Test Review／Implementationのゲートをあらためて適用し、実装の影響しない部分は現在の承認と照合して再利用します。Candidate SHAが変われば旧CIと受入結果を新版のPASSにしません。

## 候補コミットの保存

検証後、対象Issue専用の作業ブランチに候補コミットを作成します。ローカルでは他の作業を妨げないworktree／作業領域を使い、remote-only環境では同じGitHub candidate refを使います。公開先を未受入候補にせず、候補コミットの保存は受入確認の対象を確定する操作であり、Doneへの変更やデフォルトブランチへの公開ではありません。

Deliveryに少なくとも次を保存し、保存後に再取得して内容を確認します。

- Baseline SHA
- Candidate SHA/candidate ref
- 自動検証結果
- CI結果、または結果を確認できていないこと
- Local acceptance: pending/pass
- Human acceptance: pending/pass
- 未検証事項
- Close開始状態

Candidate SHAが変わった場合は `workflow.toml` の失効規則を適用します。

## Implementation Review

Normal + Test not requiredだけ独立Implementation Reviewを要求します。レビュー担当は現在の候補コミットのSHA、差分、検証結果、Planを再取得し、`APPROVE`/`CHANGES_REQUIRED`/`BLOCKED` を判定します。

APPROVEは現在の候補コミットのSHAと対応付けてapprovalに保存します。Candidate変更で旧承認は失効します。

Implementation Reviewでは追加のHuman確認gateを要求しません。`APPROVE` の判定を現在のcandidate SHAへbindingして保存した後、既存transitionを適用して `Awaiting Acceptance` へ遷移し、Humanをnext actorとしてAssignee・Status・deliveryをreadbackした時点で停止します。

Implementation Reviewの出力はJSON objectのみとし、`phase`、`issue`、`mode`、`test_decision`、`relations_snapshot`、`candidate_commit`、`review_context`、`decision`、`findings`、`blocker`、`approved_tests` を含めます。`test_decision` は `Test not required`、`relations_snapshot` と `approved_tests` はnullとし、親から渡された `candidate_commit` と `review_context` を維持します。判定は `APPROVE`、`CHANGES_REQUIRED`、`BLOCKED` とします。正判定では指摘を空配列、`blocker` をnullにします。変更要求には `id`、`category`、`evidence`、`impact`、`required_change` を持つ指摘を1件以上含めます。`category` は `acceptance`、`safety`、`bug`、`scope-removal` のいずれかです。BLOCKEDには指摘を空にして理由を `blocker` に記録します。

例外診断は観測事実、矛盾、原因区分（実装／テスト／環境／観測／不明）、識別に必要な最小の実験1〜3件と各実験が区別する仮説、処置を返します。処置は `continue current Plan`、`return to Planning`、`external or Human`、`undetermined` のいずれかです。原因・戻り先が定まらない場合は `undetermined` とし、状態を提案しません。

Test requiredではImplementation Reviewを行わず、実装完了判定を `workflow.toml` へ適用します。

## Awaiting Acceptance

このStatusではHumanをnext actorとしてassignし、現在の候補コミットに対するローカル環境での検証と人間による受入確認を待ちます。AssigneeとHuman待ちの状態が一致しない場合は停止して整合を修復します。

- Local-only検証を現在環境で実行できなければ、候補SHA、必要なコマンド／起動方法、環境、期待結果、未確認理由をdeliveryへ残す
- CIが成功しただけでは、ローカル環境での検証や人間による受入確認を完了したとは扱わない
- 人間による受入確認のPASSは、確認対象の候補コミットのSHAと対応付ける
- FAILの理由を追記専用の履歴に保存し、再開時にImplementationへ戻す

Human Acceptance PASSだけではDoneにしません。明示的close指示を受けた後 [close.md](close.md) を適用します。
