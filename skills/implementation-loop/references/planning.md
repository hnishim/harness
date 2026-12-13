# Planning / Plan Review

## Planning

実際の実行クライアントを `workflow.toml[execution_client]` で確認します。起票端末、OS、ホストの場所、Git backendや単一の連携機能の有無からクライアントを推定しません。クライアントを判定できない場合は `stay` で停止します。

Codexでは、Mac／クラウドのどちらでもRepository-aware Planの初回作成と改訂を同じCodexタスク内の計画担当へ委譲します。利用できない場合は親による作成・改訂へフォールバックせず停止します。

ChatGPTでは専用Plannerを利用できると確認できた場合に優先します。専用Plannerが利用できない場合は、利用不能を確認できたときに限り、`workflow.toml[actions.planning]` が要求する `linear_read`・`linear_write`・`repository_read` 能力を親エージェントがすべて満たすときに、親がPlanを作成・改訂できます。専用Plannerまたは必須能力の利用可否が不明なら `workflow.toml[planning.selection].on_unknown_capability` に従って停止します。委譲を試して失敗したことだけでは、能力がないとは判断しません。

Plan Reviewでは、成果物を作成した実行と独立した読み取り専用Reviewerを使います。Codexでは同じタスク内の独立した `analyst` サブエージェントを使い、利用できない場合は停止します。ChatGPTでは利用可能と確認した独立実行を優先し、それが使えない場合に限り、成果物の作成者と現在の実行が異なると確認できるReviewerを使います。独立性、作成者、成果物の由来が不明な場合は停止し、自己レビューや自己承認へ切り替えません。経路と停止条件は `workflow.toml[independent_reviewer]` に従います。

計画担当はPlan案の範囲、実施項目、Test decision、テスト／検証戦略、未確認事項を整理します。親エージェントはRepositoryとの整合、受入条件、Plan hashとbindingを検証し、Linearへの保存、Status・Assignee、承認と遷移を管理します。計画担当はファイルやLinearを変更せず、Statusやbindingを決定しません。BLOCKEDまたは未解決の人間判断をPLAN_READY／Plan readyとして扱いません。人間判断が解決した後のCodex Plan改訂も、同じタスク内の計画担当へ委譲します。

Descriptionは課題の要点だけを保持します。詳細Planは `artifact_key: plan` を持つ、更新可能な1件のコメントに保存します。既存Planがあれば同じコメントIDを更新します。

Planの作成・評価基準は [Analyst: Planning](analyst/planning.md) に従い、親は案の根拠・必要な項目・受入条件との整合を確認します。

方式が複数あり、選択によって日常の使い勝手、継続的な運用負担、戻しやすさ、または実装し直しの量が大きく変わる場合に限り、初案を知らない独立担当へ同じ目的・要求・制約・確認済み事実・未確定事項を渡して代替案を1つ作ります。誤字修正など方式が実質一意な変更や、有力な別方式との選択差が小さい場合は比較しません。既存機構が使えることだけでは除外せず、既存方式・最小変更・現状維持も候補に含めます。比較軸は案の生成前に定め、初案と代替案を同じ軸で評価し、根拠・トレードオフ・採用案と不採用理由を既存Planへ記録します。計画担当には独立案と比較軸を渡します。この設計比較は通常の独立Plan ReviewやHuman確認を置き換えず、追加の承認やStatusを作りません。独立経路が利用不可または不明なら比較未実施と明示し、同じ担当者による言い換えを独立案と扱いません。選択が事実から一意に定まれば理由と制約を記して通常Planningを続け、合理的に一意化できない人間判断が残れば既存のHuman確認手順で停止します。

Test decisionは計画担当の判断根拠を [Analyst: Planning](analyst/planning.md) に照らして確認します。

仕様、優先順位、設計方針、副作用受容など、合理的に一意化できない人間判断が残る場合は、Agentが任意の選択肢を採用してPlan readyにしません。未決事項・選択肢・トレードオフをPlanまたは追記専用イベントへ保存し、同じStatusのままHumanをnext actorとして停止します。人間判断を現在のPlan版へ反映した後、Agentだけで継続可能ならAgentへ戻してPlanningを再開します。

Plan保存後に正規化SHA-256を計算し、approvalへ `current_plan_hash` とPlanコメントIDを保存します。内容が変われば `workflow.toml` の失効規則を適用します。

Bugでは [bug.md](bug.md)、Spikeでは [spike.md](spike.md) の追加条件を適用します。

Spikeの実験成立性は [Analyst: Planning](analyst/planning.md#spikeの実験成立性) に従います。

### Plan改訂時の既存価値保持

計画担当から [既存価値保持の判断](analyst/planning.md#plan改訂時の既存価値保持) を受け、既存価値の削除・置換にHumanの明示承認がない場合はPlan readyにしません。必要性と失われる既存価値をPlanまたは追記専用イベントへ保存し、同じStatusのままHumanをnext actorとして停止します。明示承認後はその判断をPlanへ反映して通常のPlan Reviewへ進めます。

## 既存Planへの差戻し

承認済みPlanの前提・受入条件に実質的な変更が必要だと確認結果から判明したとき、未完了Issueの作業フェーズからPlanningへ戻す処理は受理済み `workflow.toml[phase_return]` に従います。現在のPlanの版・旧承認・テストmanifest・候補コミットのSHAを追記専用の履歴に記録し、旧Plan Reviewおよび後続工程の承認を無効化します。変更前のPlan承認を新Planへ流用せず、同じ `artifact_key: plan` を改訂した後、通常の独立Plan Reviewを実行します。原因が不明な場合は差戻しを開始しません。既存のReview判定で扱える場合は、その判定に従います。

Spikeでは汎用規則より先に `workflow.toml[phase_return.spike_plan_return]` を選びます。`Implementation` から `plan_hash` で戻す場合に限り、既存のIssue・Git・追記専用履歴を照合して候補が存在しないと確認でき、Result Reviewも実施されていない場合だけ許可します。候補SHAのnullや記録の不在だけでは許可しません。候補の有無・由来が不明、Result Reviewの実施・未実施を確定できない、または承認済みテスト・候補に結び付くCI・受入など有効な後続状態がある場合は停止し、normal/bugの規則へfallbackしません。

許可する場合は専用表の6項目だけをclearし、旧値、PlanコメントID・旧hash、判断根拠を `PHASE_RETURN` イベントに保存します。過去レビュー、Planコメントと現在hash、baseline、deliveryにある診断観測記録は保持します。イベント・approval・deliveryを読み戻して対応を確認した後にStatusを `Todo` へ変更します。同じPlanコメントの新版へ旧承認を流用せず、新hashに対する独立Plan Reviewと人間確認を経て再開します。条件外・状態不明・読み戻し不整合ではStatusを維持して停止します。

## Plan Review

Plan Reviewは成果物を作成した実行とは独立した読み取り専用のレビュー担当が行います。開始時に最新のIssue、Description、Plan、approval、delivery、全イベント、Label、依存関係、基準Harness、対象リポジトリを再取得します。

Reviewerへ [Analyst: Plan Review](analyst/plan-review.md) を渡し、その判定・根拠を確認します。

判定は `APPROVE`/`CHANGES_REQUIRED`/`BLOCKED`。

- APPROVE: approvalへ `approved_plan_hash=current_plan_hash` と判定を保存
- CHANGES_REQUIRED: 具体的な指摘事項を追記専用の履歴に保存し、approvalを更新
- BLOCKED: 判断できない具体的な理由を追記専用の履歴に保存

Plan Reviewの人間確認gateは `APPROVE` 判定に限ります。Reviewer判定を対象Plan版へbindingしてapprovalへ保存し、`APPROVE` では同じPlan Review StatusのままHumanをnext actorとしてassignし、Status・Assignee・approvalをreadbackしてdurable stopします。`CHANGES_REQUIRED` では指摘を追記専用履歴とapprovalへ保存した後、人間確認を要求せず `Todo`（Planning）へ遷移し、Agentをassignしてreadbackし再Planningを継続します。`BLOCKED` では理由と解消条件、next actorを記録し、根拠のないStatus transitionは行いません。Test Review、Implementation Review、Spike Result Reviewにはこの追加Human確認を要求しません。

`APPROVE` の場合、人間確認が現在のReviewer判定とPlan版に対応していることを確認した後、判定とtest decisionを `workflow.toml` へ適用して次Statusを決めます。`CHANGES_REQUIRED` には人間確認を要求しません。ここで遷移表を再定義しません。遷移後は本来のnext actorへAssigneeを更新してreadbackし、最終next actorがHumanならその実行を停止し、Agentなら他の停止条件がない限り次のactionへ継続します。Plan Reviewの確認gateを遷移後に別の停止条件として二重化しません。

Plan ReviewのAPPROVEで同一実行を停止する場合は、停止前にチャットへ「設計判断の要点」を出力します。回答の冒頭に、確認した原因と根拠、採用した設計判断と主な理由、現在の状態と次工程を短く示します。主情報は、Planning開始時の重要な未確定・不明事項、それぞれを確定した根拠と確定内容です。重要な代替案を採用しなかった理由と残る未解決・未検証事項は、該当する場合に併記します。最後にTest decisionと判断理由（テストコード追加の必要性に関する根拠）、次Status／actionを簡潔に示し、人間が現在確認する対象と、確認後に進む工程を区別します。作業項目の要約は補助情報とし、未確定事項がどう確定されたかを中心にします。原因や内部理由を確認できない場合は不明と明示し、観測された出力だけから推測しません。送信前に、各説明が最新のPlan・Reviewer判定・Status・Assigneeの読み戻しと一致し、項目名だけでなく実質的な根拠を含むことを確認します。情報が不足する場合は未確認と明示し、内部のStatus名・field名・hashやworkflow識別子の羅列、作業項目の列挙だけで済ませません。説明は人間に分かりやすい言葉で行います。

計画案とレビュー結果の出力契約はそれぞれのAnalyst向け文書に従います。親がPlan・approval・deliveryへ結び付けます。
