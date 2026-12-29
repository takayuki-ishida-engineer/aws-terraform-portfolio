# CI・オフライン検証と証跡

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

PR の変更範囲から検査対象を選び、各ジョブの結果を集約する。Squash 後は親とレビュー対象、検査済み Tree を照合する。ローカルの offline-mock は infra の固定 Tree に依存する。Emulator の契約検査と手動リハーサルを区別する。

## 関連する実装と仕様

- [.github/workflows](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/.github/workflows)
- [scripts/ci/impact.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/scripts/ci/impact.py)
- [scripts/ci/integration_contract.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/scripts/ci/integration_contract.json)
- [scripts/ci/merge_check.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/scripts/ci/merge_check.py)
- [scripts/local-workflow/run.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/scripts/local-workflow/run.py)
- [scripts/emulator-rehearsal](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/scripts/emulator-rehearsal)
- [scripts/emulator-evidence](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/scripts/emulator-evidence)
- [scripts/emulator-verification](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/scripts/emulator-verification)
- [tests/prod-source-tests.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/tests/prod-source-tests.json)

## Workflow と起動契機

|定義|イベント|
|---|---|
|[aws-emulator-contracts.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/.github/workflows/aws-emulator-contracts.yml)|`pull_request`, `push`|
|[aws-emulator-rehearsal.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/.github/workflows/aws-emulator-rehearsal.yml)|`workflow_dispatch`|
|[aws-emulator-verification.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/.github/workflows/aws-emulator-verification.yml)|`workflow_dispatch`|
|[integration-full-ci.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/.github/workflows/integration-full-ci.yml)|`pull_request`|
|[integration-premerge.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/.github/workflows/integration-premerge.yml)|`pull_request_target`|
|[pr-safety-ci.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/.github/workflows/pr-safety-ci.yml)|`pull_request`|
|[terraform-offline-ci.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/.github/workflows/terraform-offline-ci.yml)|`workflow_call`, `workflow_dispatch`|

## 変更から統合確認まで

1. 変更一覧を検査範囲へ対応付ける。対象を決められない場合は成功扱いにしない。
2. 検査計画に従って Terraform、Runtime、登録試験、契約検査を実行し、結果を必須チェックに集約する。
3. 統合時には検査済み Tree、レビューした HEAD、基準コミットを照合する。別のコミットに結果を転用しない。

[impact_map.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/scripts/ci/impact_map.json) · [integration_catalog.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/scripts/ci/integration_catalog.py) · [integration_evidence.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/scripts/ci/integration_evidence.py) · [pr_safety_workflow.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/scripts/ci/pr_safety_workflow.py)

## この版の状態

|項目|状態|
|---|---|
|固定 Tree|ローカルの offline-mock が照合する `infra` の Tree を、R3 の内容へ更新した。追加是正では `969fe04727a3455ceb9caf2c59ad03bb6267a913` へ更新する。|
|固定リージョンの登録|`cicd/dependency-versions.json` は、PROD Root のファイルパスにリージョン名を含む。追加是正で、理由を付けて `infra/catalog/reuse.json` に登録する。検査の条件は変えない。このページの固定リンクは追加是正の前を指す。|
|登録試験|Python は 75 ファイル 757 件、Terraform は 204 ファイル 1,019 件を登録した。件数は登録簿の値で、実行結果ではない。|
|CI 閉包の記録|[integration_contract.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/scripts/ci/integration_contract.json) は未更新。`run.py` の変更を含む記録に更新するまで、閉包の照合は成功しない。|
|検証と Merge|R3 の限定再検証は[12 件中 10 件が成功](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/dc158afffa3219bc7d7dc6f843a3427176f5cbb6/Phase04/verification/fix2)。失敗は、閉包の記録が未更新のものと、固定リージョンの登録漏れによる。追加是正の再検証、独立レビュー、必須 CI、main への Merge は未完了。以前のコミットの結果は R3 の結果として扱わない。|
