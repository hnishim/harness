---
name: implementation-loop
description: Linear Issueを起点に、ローカル環境とリモート環境で共通の状態遷移を使い、利用できる操作に応じて実装を進めるワークフロー。
metadata:
  notion_sync: "false"
---

# Implementation Loop

## 起動条件

以下のいずれかを満たす場合に使用する。
Linear Issueであることが不明な場合、Implementation Loopを起動せず、通常の作業として対象を特定する。

- ユーザーがImplementation Loopの使用を明示した
- ユーザーがLinear Issue ("HIR-"はじまりのID) を作業対象として指定した
- Implementation Loopで進行中の作業の継続を指示した

## 各情報の正規の参照先

ローカル環境・リモート環境のどちらから実装を始める場合も、このSkillを使用します。各情報の正規の参照先は次のとおりです。

- Linear: Issue、Status、Label、Plan、approval、delivery、result、追記専用の履歴
- 対象Gitリポジトリ：ソースコード、テスト、候補コミット
- このHarness: `workflow.toml` と各参照文書
- CI: 再現可能な自動検証
- ローカル環境：OS／アプリ／認証情報など、ローカル環境でしか実行できない検証
- 人間：明示的な最終受入確認

実行主体名はワークフロー状態へ保存しません。

Planningと独立レビューの経路は、実際の実行クライアントを `workflow.toml[execution_client]` で確認し、`workflow.toml[planning.selection]` と `workflow.toml[independent_reviewer.selection]` から選びます。起票端末、OS、ホストの場所、Git backend、単一の連携機能の有無からCodex／ChatGPTを推定しません。クライアントまたは必要能力が判定できない場合は、既定値へ寄せず `stay` で停止します。

## 実行時に適用するルール

各実行の開始時にLinear Issue、全コメント、Status、Label、依存関係、対象リポジトリを再取得した後、**現在有効な受入済みHarness**にある `skills/implementation-loop/workflow.toml` を読みます。

ローカル実行では、SessionStartが受入済みHarnessの実行用設定を `ready` または `updated` と確認できることを開始条件とします。`harness_gate=blocked` の場合は古いHarnessへフォールバックせず、その実装ワークフローを開始しません。リモート実行では、GitHub上の受入済みHarnessを直接取得する従来のルールを維持します。

1. `routes` を参照し、Statusに対応するactionを決める
2. `actions` を参照し、必要な操作と確認が可能か判断する
3. Mode制約を確認する
4. Planningと独立Reviewerを必要とする各Review工程では現在の実行クライアントを確認し、`workflow.toml` のクライアント別選択表で担当経路を決める。Codexでは `analyst` を使い、Plan作成とレビューを別の実行コンテキストで起動する。Git backendは独立に能力から選ぶ
5. 各参照文書に従い、対象Issueの状況と成果物の内容を判断する
6. 判断が確定したら、`transitions`、`bindings`、`invalidation` に従い、次のStatusと無効にする承認を決める
7. 書込み直前に受入済みHarnessを再取得し、開始時と同じルールが適用されることを確認する
8. 決定した承認状態と次StatusをLinearへ保存し、書込み結果をreadbackして期待どおり永続化されたことを確認する
9. Status・Assignee・永続状態をreadbackした後、最終next actorが `workflow.toml[next_actor].durable_stop_actor`（Human）ならその実行を停止し、Agentなら他の停止条件がない限り新しいStatusに対応する次actionへ継続する。Done/Canceledでは停止する
10. Plan ReviewのAPPROVEでは、Reviewer判定とPlan版を確認し、Humanをnext actorとしてassignしたStatus・Assignee・approvalをreadbackした後、実行終了前にチャットへ「設計判断の要点」を出力して停止する。回答の冒頭に、確認した原因と根拠、採用した設計判断と主な理由、現在の状態と次工程を短く示す。Planning開始時の重要な未確定・不明事項と、それぞれを確定した根拠・確定内容を主情報とし、重要な代替案を採用しなかった理由や残る未解決事項があれば併記する。最後にTest decisionとその理由（追加テストが必要か不要かの判断根拠）、次Status／actionを簡潔に示す。原因や内部理由を確認できない場合は不明とし、観測された出力だけから推測しない。送信前に、説明が最新のPlan・Reviewer判定・Status・Assigneeの読み戻しと一致し、実質的な根拠を含むことを確認する。説明は人間に分かりやすい言葉で行い、内部のStatus名・field名・hash等をそのまま羅列するだけで済ませない

当該Issue自身が `workflow.toml` を変更していても、候補上の未受理TOMLをそのIssue自身の制御へ使いません。現在有効な受入済みHarnessの設定で実行を制御し、変更中の候補はレビュー対象の成果物として扱います。新しい契約は公開後の次回実行から有効です。

### 作業担当への委任

作業担当を起動するときは、Issue、Mode、作業フェーズ、承認済みPlan、変更許可範囲を渡します。実装では承認済みテストと候補の基準SHAを、修正回では対応必須のレビュー指摘を加えます。次の担当者・工程に対応する参照文書1件だけを委任文に明示します。必要な共通契約・mode固有の該当箇所だけを追加し、別の作業領域から参照できない場合は該当本文を含めます。親用の工程文書や無関係な指示は一括で渡しません。

- Test Implementation: [implementer/test-implementation.md](references/implementer/test-implementation.md)
- Implementation: [implementer/implementation.md](references/implementer/implementation.md)
- Spike: [implementer/spike.md](references/implementer/spike.md)

Analystへ委任する場合も同様に、Planningは [analyst/planning.md](references/analyst/planning.md)、Plan Reviewは [analyst/plan-review.md](references/analyst/plan-review.md)、Test Reviewは [analyst/test-review.md](references/analyst/test-review.md)、Implementation Reviewは [analyst/implementation-review.md](references/analyst/implementation-review.md)、Spike Result Reviewは [analyst/spike-result-review.md](references/analyst/spike-result-review.md)、Diagnosticは [analyst/diagnostic.md](references/analyst/diagnostic.md) を明示します。

作業担当の共通報告契約は `agents/implementer.toml` に従います。

Markdownへ同じ状態遷移表・失効表を複製しません。Markdownでは判断する内容を定義し、TOMLでは判断後の機械的な処理を定義します。

## Assigneeとnext actor

Assigneeは履歴上の担当者ではなく、**次に状態を進めるためのアクションを実行できる主体**を表します。Statusは工程、Assigneeはnext actorとして別に扱い、local/remoteで同じ意味を使います。具体的なactor identityと機械条件は `workflow.toml[next_actor]` を正規仕様とします。

各フェーズで停止または再開地点を確定するときは、次の順で処理します。

1. 停止理由と再開条件を確定する
2. 現在の事実からnext actorを判定する
3. Approval/delivery等の永続状態を保存する
4. Assigneeをnext actorへ更新する
5. Status・Assignee・永続状態をreadbackし、停止理由と矛盾しないことを確認する
6. Assigneeと期待actorが一致しなければ `workflow.toml[next_actor].on_assignee_mismatch` に従って停止する

人間の仕様判断、確認、操作トリガーが必要ならHumanへassignしてreadback後に停止します。人間の操作が完了しAgentだけで継続可能になったらAgentへ戻します。ローカル作業であること自体をHuman待ちの理由にはせず、ローカルAgentが継続可能ならAgentをnext actorとします。Awaiting AcceptanceはHumanをnext actorとし、Done/CanceledではAssigneeを解除します。最終next actorがAgentなら、他の停止条件がない限り同じ実行で次のactionへ継続します。

親エージェントが予定外に人間の介入が必要だと判断して停止しようとする場合、停止理由とnext actorを確定する前に、既存の委任方式で独立した読み取り専用の `stop-reviewer`（Luna High）を1回起動します。目的、既存の承認・制約、現状、停止理由と調査結果を渡し、停止の追認を求めず、自力での調査・実行や安全な代替経路で継続できるかを確認します。継続方法が返り、親が既存契約内で実行可能と確認できれば継続します。人間の介入が不可欠なら具体的な操作・判断と根拠を記録して停止します。レビューを実行できない、または結果が不明な場合は継続を承認せず、現Statusと理由・再開条件を記録します。ChatGPTでも同じ独立性・読み取り専用・モデル・推論量を確認できる経路だけを使い、代替モデルで済ませません。計画承認・受入・明示Close等の予定された停止、人間からの明示停止指示、安全・権限・承認契約で禁止された操作は対象外であり、レビューは既存の制約を上書きしません。

`workflow.toml[next_actor.review_confirmation].actions` はPlan Reviewを対象とし、`decisions = ["APPROVE"]` によりHuman確認gateは `APPROVE` のみに適用します。独立Reviewerの判定を対象Plan版へbindingして保存し、`APPROVE` では同じPlan Review StatusでHumanへassignしてreadbackし、確認されたPlan版・判定に対応する場合だけ既存transitionを適用します。`CHANGES_REQUIRED` では指摘履歴とapprovalを保存後、人間確認を要求せず `Todo` へ遷移してAgentへassignしreadbackしてPlanningを継続します。`BLOCKED` は理由・解消条件・next actorを保存し、根拠のない遷移をせず停止します。Test Review、Implementation Review、Spike Result Reviewには追加のHuman確認を要求しません。

`workflow.toml[next_actor.subscription]` が適用され、永続状態の `subscription_bootstrapped` が未完了なら、Assigneeを一度Humanへ変更してreadbackした後、本来のnext actorへ戻して再度readbackします。この一時的なHuman assignmentは停止判定対象にせず、最終next actorへ戻してreadbackした後に共通の停止・継続判断を行います。両方の更新を確認した後だけ `subscription_bootstrapped: true` をdeliveryへ保存します。完了済みIssueではこの往復を繰り返しません。Linear connectorからsubscriber一覧を直接確認できない場合、その未確認範囲は明示し、Assignee更新の成功だけをSubscription表示の検証済みとは扱いません。

## Mode

- `Bug` Label: bug mode。原因確定前は親Issueを実装へ進めません。常に `Test required`
- `Spike` Label: spike mode。主成果物はresult
- 両方ある場合： BLOCKED
- どちらもない場合： normal

## 利用可能な操作とGitの実行方法

フェーズ開始時に、現在の環境で実行できる操作・確認を実際に調べます。

- 通常の候補コミットの保存では、まず `workflow.toml[git_initialization]` を適用し、baselineの新規作成・既存baseline再利用・停止のいずれかを決めます。初期化が必要なら [remote-git.md](references/remote-git.md) の条件をすべて満たし、最初の承認済み書込の直前にだけ行います。その後、ローカルのworktreeとGitを使える場合は `git_backends.local` を使い、それらを使えずGitHubの読取り・書込みが可能な場合は `git_backends.remote` を使います
- **Closeでは** `workflow.toml[actions.close]` の共通能力を判定し、local Gitまたはremote-only環境で利用可能な `git_backends.remote` のGitHub／Pull Request操作で公開する。公開できるかどうかを作業開始時の環境だけでは決めません
- 通常IssueではHuman Acceptance PASSと明示Close指示前、Spikeでは現在result版への有効なDECISION_READYと明示Close指示前は公開先を更新しません。唯一の例外は、`workflow.toml[git_initialization]` が許可し、[remote-git.md](references/remote-git.md) の確認を通ったbaseline初期化です。公開対象の変更が実在する場合は承認済みIssueの差分と統合結果を照合し、統合後のコミットSHAが異なるだけでは承認を無効にしません
- 必要なローカル反映ができない場合は公開済みであることと、未完了の同期・設定適用・利用確認をdeliveryへ記録し、Doneにはしません
- 独立したレビュー担当を確保できない場合：現在のレビューステータスを維持し、再開に必要な資料をLinearへ保存して停止します
- ローカル環境でしかできない検証ができない場合：未検証事項としてdeliveryへ記録して引き継ぎます
- 厳格プロファイルのレビュー担当を確保できない場合：プロファイルを緩和せずに停止します

必要な操作・確認ができないことをPASSとして扱いません。`remote Git` の操作ルールは [references/remote-git.md](references/remote-git.md) を使います。

## Linearへの記録形式

新形式では、通常Issueで更新する情報を次の3件のコメントに集約します。

- `artifact_key: plan`: 詳細Plan本文
- `state_key: approval`: Plan Review、approved tests manifest、Implementation Review、Spike Result Reviewなどの承認と、承認対象の版との対応付け
- `state_key: delivery`: baseline/candidate、検証、CI、local/human acceptance、close進行

Spikeだけ `artifact_key: result` を追加します。

各論理キーは1件だけです。改訂時は同じコメントIDを更新し、同じ現在状態のスナップショットを追加しません。重要な変更要求、具体的なBLOCKEDの理由、受入FAIL、Bugの原因を示す根拠、Spikeの最終判断は、既存記録を上書きせず履歴として追記します。

### Hash

PlanとresultはUTF-8、改行LF、各行末の空白除去、末尾改行1個へ正規化してSHA-256を計算します。

Approved tests manifestは、リポジトリ相対パスを辞書順に並べ、各ファイルSHA-256、再実行コマンド、手動確認、未検証範囲、各新規・変更テストの維持・削除条件に関する情報を含む決定的な表現からmanifest hashを計算します。寿命情報にはテスト識別子、分類、終了条件、恒久保持理由を含め、分類・終了条件・恒久保持理由の変更もmanifest hashを変化させます。Test Review承認はmanifestの特定版へ結び付けます。

## フェーズ

### 必要な前フェーズへの差戻し

未完了Issueの進行中に前の作業フェーズへ戻る必要が確定した場合は、既存のReview判定と通常進行を優先し、それだけでは扱えない差戻しに限り、受理済み `workflow.toml[phase_return]` を適用します。差戻し先は原因と影響した成果物から決め、任意のStatusへ変更してよいという意味ではありません。原因の調査・承認の無効化・候補の保持・途中で停止した書込みの再開は [references/implementation.md](references/implementation.md)、[references/planning.md](references/planning.md)、[references/test.md](references/test.md) を使います。Close開始済み、原因未確定、承認と対象の版が一致しない場合、候補の作成元・変更履歴が不明な場合は停止します。新しい契約は当該HarnessのHuman Acceptanceと公開後の次回実行から適用します。


Statusに対応するactionを `workflow.toml` から選び、親は次の工程制御文書を適用します。委任先へは上記の担当者・工程別文書を渡します。

- Planning/Plan Review: [references/planning.md](references/planning.md)
- Test Implementation/Test Review: [references/test.md](references/test.md)
- Implementation/Acceptance: [references/implementation.md](references/implementation.md)
- Bug: [references/bug.md](references/bug.md)
- Spike: [references/spike.md](references/spike.md)
- Close: [references/close.md](references/close.md)

## 独立レビュー

Plan Review、Test Review、normal + Test not requiredのImplementation Review、Spike Result Reviewは、成果物を作成した実行から独立した読み取り専用Reviewerが行います。同一実行内の自己レビューは禁止します。対象成果物と作成実行を特定できない場合は当該レビューStatusを維持して停止します。環境別の選定順序と停止条件は `workflow.toml[independent_reviewer]` に従います。

CodexではMac／クラウドのどちらでも同じタスク内の独立した `analyst` サブエージェントを使います。診断も同じ `analyst` を別実行で診断担当として起動し、実装担当と兼務させません。`Diagnostic` は工程名であり、別のエージェント定義ではありません。利用できない場合は自己レビューや別のユーザー可視チャットへ切り替えず停止します。ChatGPTでは `workflow.toml` のChatGPT向け独立経路だけを使い、作成者・成果物由来または経路の独立性が不明なら停止します。Git backendの種類によってReviewer選択を変えません。

レビュー判定は対応するAnalyst向け工程文書の語彙だけを使います。承認する場合は指摘事項がないこと、変更を要求する場合は具体的な指摘事項があること、BLOCKEDの場合は判断できない具体的な理由があることを必要とします。

## 失効

対象の内容を判断した後、承認と対象の版の対応が変更されていれば `workflow.toml[invalidation]` を適用します。

- Planの版が変わった場合：Plan Reviewと後続工程の承認を無効化
- 承認済みテストのmanifestが変わった場合：Test Reviewの承認を無効化
- 候補コミットのSHAが変わった場合：その候補へのImplementation Reviewの承認と受入確認を無効化
- Spikeのresultの版が変わった場合：Result Reviewの承認を無効化

Statusが以前と同じになっただけでは、無効化した承認を復活させません。

## Gitへの候補コミットの保存

実装・テスト成果物は、現在選択されたGit backendで候補へ固定します。

- Local: local Git executor
- Remote: GitHub candidate ref executor

共通条件は、Issue専用作業ブランチ、候補SHA、基準SHA、変更対象範囲と変更元の確認、強制更新をしないこと、履歴を書き換えないこと、更新後にGitの状態を再取得して確認することです。受入確認前の候補を公開先ブランチに作らず、ローカルでは他の作業を壊さない別作業領域を使います。ローカル／リモートでは同じ作業ブランチを継続します。人間受入前に既定ブランチへ公開しません。`workflow.toml[git_initialization]` が許可するbaseline初期化だけを例外とします。

## 停止条件

次では安全側で停止します。

- 必要な操作・確認ができない
- 独立レビュー待ち
- 変更要求
- Binding不一致
- 候補コミットの保存や外部への書込みが成功したか確認できない
- ローカル環境でしかできない検証が未実施
- 人間による受入確認待ち
- 明示close待ち
- Done

停止時は再開に必要なStatus、候補コミットのSHA、承認と対象の版の対応、未検証事項をLinearに記録します。
