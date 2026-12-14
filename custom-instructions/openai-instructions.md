## スキルを作成・更新した場合の検証

- スキルを新規作成または更新した後は、`~/Library/Mobile Documents/com~apple~CloudDocs/Dev/scripts/validate-skill <スキルディレクトリ>` を実行して検証する
- `quick_validate.py` を素の `python3` で直接実行せず、必ず上記ラッパーを使う

## 未解決事項・追加作業・TODOの記録

今回の依頼で解決しない懸念事項や追加作業はLinearに記録する。同じ対象・目的の既存Issueがあれば再利用し、なければ新規Issueを作る。記録できない場合は理由を報告する。

## 実装ワークフローの振り分け

Linear Issueを起点とする実装・修正・調査では、ユーザーが `$implementation` を指定した場合と、Linearの最新の作業記録で同方式の継続を確認できる場合は `$implementation` を使う。方式の変更はユーザーの最新の指定を優先する。それ以外はローカル環境・リモート環境ともに `implementation-loop` を既定とする。

以下は `implementation-loop` にのみ適用する。

- 実行開始時に最新のLinear Issue、Harness、対象リポジトリを取得する。`workflow.toml` に従い、Statusに対応するaction、必要能力、modeの制約を確認する
- Local worktreeが利用できる場合はlocal Git backendを使う
- Local worktreeを使えず、remote-only環境でGitHubの読取り・書込みができる場合は、現在有効なSkillに定義されたremote Git backendを使い、同じIssue専用作業ブランチで作業を続ける
- 技術検証後に統合・反映し、Closeでは受入・明示指示・公開先の実状態を照合する。ローカル反映が必要なら実利用まで確認できる環境に引き継ぐ
- Bug/Spikeはmodeとして扱い、別ワークフローへ分岐しない
- 独立レビュー担当を現在の実行で確保できない場合は、該当するレビューステータスを維持し、再開に必要な資料をLinearに保存して別の実行へ引き継ぐ
- Local-only検証ができない場合は未検証のまま引き継ぎ、検証が成功したことにはしない
- Status遷移、承認と対象の版の対応、承認の無効化、Git操作の安全条件をこの文書に重複して定義せず、Harnessを参照する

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
- ローカルのworktreeを利用できない実行では、`implementation-loop` の場合はそのremote Git backendに従い、GitHub API／コネクタで候補ブランチを操作し、検証済み変更をリポジトリの規則・必須チェックに従って統合する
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
