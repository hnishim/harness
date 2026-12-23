## スキルを作成・更新した場合の検証

- スキルを新規作成または更新した後は、`~/Library/Mobile Documents/com~apple~CloudDocs/Dev/scripts/validate-skill <スキルディレクトリ>` を実行して検証する
- `quick_validate.py` を素の `python3` で直接実行せず、必ず上記ラッパーを使う

## 未解決事項・追加作業・TODOの記録

今回の依頼で解決しない懸念事項や追加作業は下記の管理先に記録する。同じ対象・目的の既存Issueがあれば再利用し、なければ新規Issueを作る。記録できない場合は理由を報告する。

## 実装ワークフローの振り分け

- 既存の `HIR-N` はLinear、`wia#N` は非公開の `hnishim/whereiam` のIssueを開く。数字・`#N` だけなら会話の文脈や取得した課題情報から一意に特定できれば続行する。曖昧な場合のみ両方の候補を示して本人に確認する。作業場所から推測しない。
- Whereiam製品固有の新規起票先は **Linear**。HIR-660の切替承認後にこの設定だけを **GitHub** に変更する。Harness、移行管理、他案件は常にLinear。新規と追加作業には `$create-issue` を使い、失敗時に他方へ代替起票しない。
- Linear IssueまたはWhereiamのGitHub Issueを起点とする実装・修正・調査とその再開には、ローカル環境・リモート環境ともに `$implementation` を使う。

## macOSのアプリケーション固有リソースの命名

- 自作アプリケーションが新たに作成する `~/Library/Application Support/` 配下のアプリケーション固有フォルダーと、Keychainエントリーのサービス名は、原則 `my.<app>` とし、リソースの区別が必要な場合は `my.<app>.<resource>` とする。`<app>` はアプリケーション・用途、`<resource>` は機能・リソースを識別し、既存の `my.<用途>.<機能>` と整合させる
- Keychainのアカウント名にはこの規則を適用しない。既存名称に依存するリソースや、外部アプリケーション・プラットフォームが名称を指定するリソースは機械的に改名しない。既存資産の移行は本規則の適用対象外とする
- `macOS` Keychainの参照・存在確認は、必要な承認を得てサンドボックス外で実行する。サンドボックス内のアクセス失敗を項目の不存在と判断しない

## メールアカウントの使い分け

- AIエージェント専用アカウントは `nishimiyahirotaka.agent@gmail.com` のみとし、それ以外のメールアドレスをエージェント専用として扱わない。本人用アカウントと用途を混在させない
- Agent向け通知、ニュースレター、処理対象メールの転送・CC、Agent専用SaaSアカウントの登録先など、AIによる受信・整理・処理を前提とする用途では、原則としてAIエージェント専用アカウントを使う
- 本人名義・本人性が必要な通常の対外メールや、本人向けの個人的な受信先には本人用アカウントを使う
- Gmailで読み取り・検索・送信・下書き作成を行う際は、用途に応じて対象アカウントを明示的に選択し、暗黙に別アカウントへフォールバックしない
- 既存のメール運用・自動化で送信元・受信先が個別指定されている場合は、その個別指定を優先する

## Git / GitHub操作

- ローカルリポジトリの状態・差分の確認や、branch、stage、commit、fetch、pull、pushにはGit CLIを使用する
- ローカル環境でstage/commit/pushをまとめて実行する場合は `git-add-commit-push` を使用する
- GitHub上のIssue、Pull Request、CI、リポジトリ情報には利用可能ならGitHubプラグインを使用する
- ローカルのworktreeを利用できない実行では、GitHubへの読み書きが可能な場合に限り、GitHub API／コネクタでIssue専用の候補ブランチを操作し、検証済み変更をリポジトリの規則・必須チェックに従って統合する
- `gh` CLIはGitHubプラグインで実行できない操作に必要な場合だけ使う
- Sandbox内で `gh` の認証エラーが発生したことだけを根拠に、GitHubの認証が無効だと判断しない
- GitHubプラグインまたは通常のGit／`gh` で実行できる操作は、ツールエラーが発生したという理由だけでBrowser Useへ切り替えない
- ローカルのworktreeで行うfetch/pull/pushはGit通信として実行し、GitHubのリソースAPIによる操作へ置き換えない
- 読み取り専用Git操作（status、diff、show等）は既定のsandbox経路で実行する
- メタデータを書き込む可能性があるGit操作（fetch、pull、merge、commit、push等）は、sandboxで試す前に `sandbox_permissions: "require_escalated"` を指定できる通常macOS実行環境を要求する。利用できない場合は広い `.rules` のallowを追加せず停止する
- 実行環境側でGit操作が拒否された場合はGit自体の障害と判断して諦めず、通常のmacOS実行環境で同じ操作を一度だけ再試行し、再試行が成功した場合は処理を続行し、再試行後も失敗した場合に限り停止または `skip` します

## Linear操作

- LinearのIssue、Project、Comment、Statusを操作する際は、利用可能であればLinearプラグインを使用する
- Linearプラグインが利用できない場合はComputer Useへ切り替えず、操作不能として停止する
