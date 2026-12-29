# CI・オフライン検証と証跡

[機能索引](README.md) · [採用版 main 418f5407](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351)

## 設計と制約

PR の変更範囲から検査対象を選び、各ジョブの結果を集約する。Squash 後は親とレビュー対象、検査済み Tree を照合する。ローカルの offline-mock は infra の固定 Tree に依存する。Emulator の契約検査と手動リハーサルを区別する。

## 関連する実装と仕様

- [.github/workflows](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351/.github/workflows)
- [scripts/ci/impact.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/scripts/ci/impact.py)
- [scripts/ci/integration_contract.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/scripts/ci/integration_contract.json)
- [scripts/ci/merge_check.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/scripts/ci/merge_check.py)
- [scripts/local-workflow/run.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/scripts/local-workflow/run.py)
- [scripts/emulator-rehearsal](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351/scripts/emulator-rehearsal)
- [scripts/emulator-evidence](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351/scripts/emulator-evidence)
- [scripts/emulator-verification](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351/scripts/emulator-verification)
- [tests/prod-source-tests.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/tests/prod-source-tests.json)

## Workflow と起動契機

|定義|イベント|
|---|---|
|[aws-emulator-contracts.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/.github/workflows/aws-emulator-contracts.yml)|`pull_request`, `push`|
|[aws-emulator-rehearsal.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/.github/workflows/aws-emulator-rehearsal.yml)|`workflow_dispatch`|
|[aws-emulator-verification.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/.github/workflows/aws-emulator-verification.yml)|`workflow_dispatch`|
|[integration-full-ci.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/.github/workflows/integration-full-ci.yml)|`pull_request`|
|[integration-premerge.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/.github/workflows/integration-premerge.yml)|`pull_request_target`|
|[pr-safety-ci.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/.github/workflows/pr-safety-ci.yml)|`pull_request`|
|[terraform-offline-ci.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/.github/workflows/terraform-offline-ci.yml)|`workflow_call`, `workflow_dispatch`|

## 変更から統合確認まで

1. 変更一覧を検査範囲へ対応付ける。対象を決められない場合は成功扱いにしない。
2. 検査計画に従って Terraform、Runtime、登録試験、契約検査を実行し、結果を必須チェックに集約する。
3. 統合時には検査済み Tree、レビューした HEAD、基準コミットを照合する。別のコミットに結果を転用しない。

[impact_map.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/scripts/ci/impact_map.json) · [integration_catalog.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/scripts/ci/integration_catalog.py) · [integration_evidence.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/scripts/ci/integration_evidence.py) · [pr_safety_workflow.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/scripts/ci/pr_safety_workflow.py)

## この版の状態

|項目|状態|
|---|---|
|採用|[PR #148](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/148) を 2026-12-29 に Squash Merge した。採用後の main の Tree は `b16f92bbd48fa94ee26e6fc49e15a15d4c0c48ca`。`merge_check.py` で、親、レビューした HEAD、CI が検査した Tree との一致を確認した。|
|固定 Tree|ローカルの offline-mock が照合する `infra` の Tree は `9c9fc4b3adab5ae8de4debe486309bb4e8aac050`。採用版の `infra` と一致する。|
|固定リージョンの登録|`cicd/dependency-versions.json` は、PROD Root のファイルパスにリージョン名を含む。理由を付けて [reuse.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/infra/catalog/reuse.json) に登録した。検査の条件は変えていない。|
|登録試験|Python は 75 ファイル 757 件、Terraform は 204 ファイル 1,019 件を登録した。件数は登録簿の値で、実行結果ではない。|
|CI 閉包の記録|[integration_contract.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/scripts/ci/integration_contract.json) を、`run.py` の変更を含む内容に更新した。セキュリティ評価の有効期限は 2027-01-05 01:34:33 UTC。評価は変更分に限り、既存の残存リスクは残る。依存関係全体の再スキャンではない。|

## 検証の実績

|種類|結果|示す範囲|
|---|---|---|
|オフライン検証|[統合結果 65 ID がすべて成功](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/bbe774124f27723f5b1db01d1e583d7d2d5f5b31/Phase04/verification/fix4/closure)。10 ID は変更の影響範囲に限って再検証し、55 ID は以前のコミットでの成功結果を、変更の影響がないことを確認して引き継いだ。|模擬 Provider、固定入力、静的な検査による結果。採用版で 65 ID を一括して再実行したものではない。|
|GitHub CI（Merge 前）|[PR Safety CI](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/52430047193)（FULL）と [Offline Contracts](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/52430047195) が成功。|PR の Merge 結果に対する検査。その Tree は採用版と一致する。AWS の認証情報は使わない。|
|GitHub CI（Merge 後）|[Offline Contracts](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/52433847389) が成功。|採用後の main に対する Emulator 契約のオフライン検査だけ。Merge 後に FULL は再実行していない。|
|静的レビュー|変更箇所を対象とした AI 支援の独立レビューで、必須の是正は残っていない（[PR #148](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/148) の記載による）。|ソースの読取りによる確認。リポジトリ全体の監査ではない。|
|実環境での検証|未実施。|実 AWS での plan と apply、権限、Node 間などの疎通、外部サービスへの送信、通知の配信、復旧、性能は未確認。|

実 AWS への接続、有効化、デプロイは行っていない。Merge と上記の結果は、本番運用の適格性やリリースの承認を示さない。DEV の Node 間通信の制約は [EKS のページ](eks.md#node-間と-control-plane-からの通信)に記載した。
