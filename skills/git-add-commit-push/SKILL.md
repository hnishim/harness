---
name: git-add-commit-push
description: 意図した変更だけを安全にstage・commit・pushし、必要時はlocal checkpointまたは既存checkpoint chainの公開を行う。scope、機密情報、Git状態、remote状態、outgoing commit provenanceを検証し、問題があれば送信前に停止する。
metadata:
  notion_sync: "false"
---

# Git Add, Commit, Push

## 契約

このSkillの起動は、会話または承認済みPlanから一意に特定できる対象範囲への `git add`、`git commit`、通常の `git push` の承認を含む。`implementation-loop` から `checkpoint` として明示的に委譲された場合は、local `git add`/`git commit` の承認を含むが、pushは含まない。`publish-checkpoint` として明示的に委譲された場合は、既存checkpoint chainのpushの承認を含むが、新しいcommitは含まない。安全チェックを通過した後は段階ごとの追加承認を求めない。

`implementation-loop` からClose処理として委譲された場合は、親Agentが検証した対象Issue、対象範囲、明示的Close指示を承認根拠として引き継ぐ。Push先の明示がなければ `origin/main` を使い、明示された場合だけその送信先を使う。

承認は対象範囲や権限を拡張しない。対象不明、秘密情報、Git途中状態、remote先行/分岐、outgoing commit provenance不明、force pushが必要、認証・外部送信権限不足などでは停止する。`checkpoint` はremoteへ送信せず、`publish-checkpoint` は親Agentから渡された対象Issueの許可checkpoint chain以外のcommitを作成・送信しない。

Git状態を変更する処理は原則カスタムAgent `git-actions` へ委譲し、利用不能なら同等のGit操作可能Agentへ委譲する。

## Operation

委譲元は、対象pathと次のoperationを明示します。

| operation | 実行範囲 | 主な用途 |
| --- | --- | --- |
| `publish` | 対象変更のstage・commit・push | 通常の公開。operation省略時の既定値 |
| `checkpoint` | 対象変更のstage・commit・commit後確認。pushなし | Human Acceptance candidateまたはhandoff baselineの固定 |
| `publish-checkpoint` | 既存checkpoint chainの確認・remote確認・push。新規commitなし | Human Acceptance PASS後のcandidate公開、またはremote共有が必要なhandoff baseline公開 |

`checkpoint` ではremote確認・pushを行わない。Remote共有が必要なhandoffで先行pushする場合は、理由、送信先remote/ref、target checkpoint SHA、`allowed_checkpoint_shas` を明示した `publish-checkpoint` として委譲する。Close時はtarget candidate SHAと送信先remote/refを明示し、refがあればその先端、なければ承認済みbaselineを起点に未到達のcheckpointだけを許可列として渡す。

`publish-checkpoint` は次をすべて満たす場合だけ実行する。

- Target checkpoint SHAが現在HEADと一致する
- 対象pathに未コミット変更がない
- Target remote/refが一意に確定し、読み書き先が同じリポジトリである。完全なref名を照会し、失敗や応答不明を不存在と扱わない
- Refが存在すれば取得した先端を比較起点とする。不存在なら明示されたIssue専用ブランチに限り、deliveryに記録した同一リポジトリ由来の承認済み `baseline_sha` を起点とする。いずれもHEADの祖先であることを確認する
- `allowed_checkpoint_shas` が親Agentから明示され、Linearへ記録・readback済みの当該Issue checkpointだけから構成される
- `allowed_checkpoint_shas` は比較起点から未到達のcheckpointだけを古い順に含み、`git rev-list --reverse <起点SHA>..HEAD` と順序を含めて完全一致する
- 既存refがHEADより先行・分岐しておらず、outgoing commitに対象Issue外・由来不明・未承認のものがない
- Force push/rebase/reset等の履歴書換えを必要としない

`allowed_checkpoint_shas` は起点からtarget refへ新たに届くcheckpointの順序付き完全列です。別送信先への到達状況ではなく、同じtarget refまたは不存在時の承認済みbaselineから判定します。Push状態はremote/refと結び付けて記録します。許可列が一致しない場合はpushしません。

停止時は、実行済み段階、確認事項、推奨対応、再開条件、commit済みかを日本語の項目名で報告する。

## Scope

- ユーザーが明示したpathを最優先する
- Path指定がなければ、現在の会話・承認済みPlan・直前の実装報告から今回の1実装単位の変更pathを一意に特定できる場合だけ推定する
- 複数の実装単位、Repository、候補pathが混在する場合は候補を示して確認を求める
- 「全変更」「すべて」が明示された場合だけRepository全体を対象にする
- 実行前からstage済みの対象外変更、未追跡・削除を勝手に含めたり解除したりしない
- 対象pathに今回Issue以外由来の既存変更が混在していると確認される場合は停止する。Hunk単位で自動分離しない
- `git add .` や暗黙の全量 `git add -A` は使わない

## 実行

### 1. 状態確認

Repository rootへ移動し、少なくとも次を確認する。

```bash
git rev-parse --show-toplevel
git status --short --branch
git branch --show-current
git diff --name-status
git diff --cached --name-status
git branch -vv
git remote -v
```

Git Repositoryでない、Detached HEAD、merge/rebase/cherry-pick途中、scope不明、Repository外pathでは停止する。

`publish`/`publish-checkpoint` では、送信先の指定がなければ `origin/main` を使う。`git ls-remote --exit-code --refs <remote> <完全なref名>` の成功応答でref名が完全一致し、SHAを取得できた場合だけ既存とする。終了値2だけを不存在と扱う。その他の失敗、照会先と送信先の不一致、応答不明は停止する。`checkpoint` ではremoteを確認しない。

既定送信先が `origin/main` の例：

```bash
git remote get-url origin
git fetch origin main
git log HEAD..origin/main --oneline
git rev-list --reverse origin/main..HEAD
```

明示送信先では完全なref名を照会し、既存refだけをfetchして確認する。不存在なら承認済みbaselineを使う。

`publish` で送信先が `origin/main` の場合、現在branchが `main` でない、または処理開始前からoutgoing commitがある、またはremote側にcommitがある場合は停止する。これにより今回作成するcommit以外を意図せずpushしない。

`publish-checkpoint` は既存refのSHA、またはref不存在時のdelivery記録 `baseline_sha` を起点に祖先関係と許可列を確認する。不存在なら明示されたIssue専用ブランチに限り、承認済みbaselineがHEADの祖先であるとき継続する。`git rev-list --reverse <起点SHA>..HEAD` が許可列と一致しなければ停止する。

`checkpoint` はpushしないため、detached HEADでない名前付きbranchならこのbranch制約を適用しない。

### 2. 機密・scope確認

次のような機密ファイルは自動コミットしない。

```text
.env
.env.*
credentials.json
secrets.*
*.pem
*.key
*.p12
config/local.*
```

対象外変更、競合marker、意図しない大規模変更が混ざる場合も停止する。`main` であること自体は停止理由にしない。

### 3. Stage

`publish`/`checkpoint` では、明示・推定したscopeだけをstageする。

```bash
git add -- <paths>
```

全量が明示された場合だけ次を使う。

```bash
git add -A -- :/
```

その後、次を確認する。

```bash
git status --short
git diff --cached --name-status
git diff --cached --stat
git diff --cached --check
```

Stage済み差分がscope外、機密、競合、意図しない変更を含む場合はcommitしない。`publish-checkpoint` ではstageせず、対象pathの未コミット変更がないことを確認する。

### 4. Commit

`checkpoint` でstage済み差分が空なら「checkpoint対象の変更なし」として終了する。`publish` でstage済み差分が空なら「送信すべき変更なし」として終了できる。差分がある場合、ユーザー指定messageがあればそのまま使い、なければ今回の目的・変更内容から簡潔なmessageを作る。`publish-checkpoint` はcommitを作成せず、指定されたtarget checkpoint SHAと現在のHEADを照合する。

`--no-verify`、`--no-gpg-sign`、`--amend` は使わない。Commit hookが追加変更した場合は自動amendせず停止する。

Commit直前に、同じ作業ディレクトリ・環境変数・Git設定と起動オプションで `git var GIT_AUTHOR_IDENT` と `git var GIT_COMMITTER_IDENT` を実行し、両メールがその環境で確認済みの設定値と一致することを確認する。`-c` など設定を上書きする指定も含めて照合し、`--author` や `--reset-author` を使う場合はその効果を含む識別情報を照合できなければcommitしない。取得したメールはログや報告へ転記しない。不一致または取得失敗時はcommitしない。通常のcommitごとにアカウントを再調査しない。実行後は `git show -s --format='%an <%ae>%n%cn <%ce>' HEAD` で実commitの両メールを確認する。

Commit作成後、push前に作成済みcommitのscopeを確認する。`checkpoint` はこの確認後に終了し、pushへ進まない。

```bash
git status --short
git show --name-status --stat --oneline HEAD
```

作成されたcommitが対象scopeだけで構成されていることを確認する。Commit hook等によりscope外変更がcommitへ入った場合はpushせずBLOCKEDとする。

### 5. Remote確認とPush

`publish`/`publish-checkpoint` では、送信先が明示されていなければ `origin/main` を使用する。明示された場合だけ指定されたremote/branchを使う。`checkpoint` ではこの段階を実行しない。

Push直前に完全なtarget refを再照会する。先端SHAの変化、当初不存在だったrefの出現、既存refの消失を検出した場合は停止して再判定する。`publish-checkpoint` は起点からの到達性とoutgoing列も再確認する。通常pushは非fast-forwardを拒否しますが、ref不存在を原子的には保証しません。

既定送信先が `origin/main` の例：

```bash
git fetch origin main
git log HEAD..origin/main --oneline
git rev-list --reverse origin/main..HEAD
```

- Target remote/refを確認できない、または照会エラーを不存在と区別できない → 停止
- 既存refがHEADより先行・分岐している、または不存在ref用の承認済みbaselineがHEADの祖先でない → 停止し、pull/rebase/mergeを自動実行しない
- `publish-checkpoint` でoutgoing列と `allowed_checkpoint_shas` が完全一致しない → 停止し、何もpushしない
- 問題がなければ通常pushする。既定の `origin/main` は `git push origin main`、明示送信先は `git push <remote> HEAD:<branch>` を使う
- Force pushは実行しない

Push後、または失敗・応答不明時は、`git status --short --branch` と提供元のref先端を読み戻す。`publish-checkpoint` はref先端SHAとtarget checkpoint SHAの完全一致、およびoutgoing列が空であることを確認する。Push失敗後にresetや履歴変更は行わない。`checkpoint` はpush後の確認を省き、commit後の結果を返す。

## 禁止事項

- `git reset --hard`、`git clean`、無確認checkout等でユーザー変更を破棄しない
- `git config` を変更しない
- Hookをskipしない
- Force pushしない
- 対象外変更をstage/commit/deleteしない
- 対象Issue外・由来不明・未承認のoutgoing commitをpushしない
- Remote先行・分岐時に自動pull/rebase/mergeしない
- 送信先を区別しないglobalな `push済み`/`未push` だけでcheckpointを許可列から除外・追加しない

## 完了報告

成功時は次の項目名で簡潔に報告する。

```text
Operation: <publish | checkpoint | publish-checkpoint>
ステージ対象: <paths | なし>
コミット: <hash> <message>
許可checkpoint列: <allowed_checkpoint_shas | 該当なし>
Push先: <remote/branch>
最終状態: <結果>
未コミット変更: <なし | 残っている変更>
```

途中停止時は次の項目名を使う。

```text
結果: BLOCKED
停止箇所: <段階>
確認事項: <確認できた事実>
推奨対応: <推奨する次の行動>
再開条件: <再開に必要な条件>
コミット済み: <はい | いいえ>
```
