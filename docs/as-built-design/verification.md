# CI・オフライン検証と証跡

[機能索引](README.md) · [main 35751afb](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4)

## 設計と制約

PR の変更範囲から検査対象を選び、各ジョブの結果を集約する。Squash 後は親とレビュー対象、検査済み Tree を照合する。ローカルの offline-mock は infra の固定 Tree に依存する。Emulator の契約検査と手動リハーサルを区別する。

## 関連する実装と仕様

- [.github/workflows](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/.github/workflows)
- [scripts/ci/impact.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/scripts/ci/impact.py)
- [scripts/ci/integration_contract.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/scripts/ci/integration_contract.json)
- [scripts/ci/merge_check.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/scripts/ci/merge_check.py)
- [scripts/local-workflow/run.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/scripts/local-workflow/run.py)
- [scripts/emulator-rehearsal](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/scripts/emulator-rehearsal)
- [scripts/emulator-evidence](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/scripts/emulator-evidence)
- [scripts/emulator-verification](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/scripts/emulator-verification)
- [tests/prod-source-tests.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/tests/prod-source-tests.json)

## Workflow と起動契機

|定義|イベント|
|---|---|
|[aws-emulator-contracts.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/.github/workflows/aws-emulator-contracts.yml)|`pull_request`, `push`|
|[aws-emulator-rehearsal.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/.github/workflows/aws-emulator-rehearsal.yml)|`workflow_dispatch`|
|[aws-emulator-verification.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/.github/workflows/aws-emulator-verification.yml)|`workflow_dispatch`|
|[integration-full-ci.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/.github/workflows/integration-full-ci.yml)|`pull_request`|
|[integration-premerge.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/.github/workflows/integration-premerge.yml)|`pull_request_target`|
|[pr-safety-ci.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/.github/workflows/pr-safety-ci.yml)|`pull_request`|
|[terraform-offline-ci.yml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/.github/workflows/terraform-offline-ci.yml)|`workflow_call`, `workflow_dispatch`|

## 変更から統合確認まで

1. 変更一覧を検査範囲へ対応付ける。対象を決められない場合は成功扱いにしない。
2. 検査計画に従って Terraform、Runtime、登録試験、契約検査を実行し、結果を必須チェックに集約する。
3. 統合時には検査済み Tree、レビューした HEAD、基準コミットを照合する。別のコミットに結果を転用しない。

[impact_map.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/scripts/ci/impact_map.json) · [integration_catalog.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/scripts/ci/integration_catalog.py) · [integration_evidence.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/scripts/ci/integration_evidence.py) · [pr_safety_workflow.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/scripts/ci/pr_safety_workflow.py)
