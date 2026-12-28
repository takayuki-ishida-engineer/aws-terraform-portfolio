# 承認付き運用・保守と費用管理

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

申請者と承認者を分離し、対象とパラメータを申請に結び付ける。承認の消費と対象のロックを同じ取引にまとめ、専用権限で実行する。初期状態の手順は無効。費用制御と保守レポートは実行結果とは別に扱う。

## 関連する実装と仕様

- [docs/approved-operations.md](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/docs/approved-operations.md)
- [infra/catalog/operations-policy.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/operations-policy.json)
- [infra/catalog/runbooks.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/runbooks.json)
- [ops/lambdas/approved_operations](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/ops/lambdas/approved_operations)
- [ops/lambdas/operations_reports](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/ops/lambdas/operations_reports)
- [ops/ssm-documents](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/ops/ssm-documents)
- [ops/state-machines](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/ops/state-machines)

## PROD · [cost-guardrails](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/cost-guardrails)

**入力変数**　`aws_account_id`, `cost_guardrails`, `cost_guardrails_account_reference`, `cost_notification_reference`, `project`

**既定値が null の入力**　`cost_guardrails`, `cost_guardrails_account_reference`, `cost_notification_reference`

**出力**　`cost_guardrails`, `cost_guardrails_reference_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/cost-guardrails/main.tf)|`cost_guardrails`|[cost_guardrails](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cost_guardrails)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/cost-guardrails/tests)

## PROD · [ops-automation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ops-automation)

**入力変数**　`approved_operations_design`, `configuration`, `helix_dispatch`, `host_patching_design`, `o2_notification_design_offline`, `operations_approval_reference`, `operations_database_reference`, `operations_design`, `operations_ec2_reference`, `operations_event_source_reference`, `operations_external_roles`, `operations_identity_ref`, `operations_key_ref`, `operations_reports_design`, `operations_schedule_reference`, `operator_inputs`, `role_boundaries`, `scope`, `selection_receipt_candidate`, `ssm_runbooks`, `technology_selection_reference`, `w1_consumer_scope`

**既定値が null の入力**　`approved_operations_design`, `configuration`, `helix_dispatch`, `host_patching_design`, `o2_notification_design_offline`, `operations_approval_reference`, `operations_database_reference`, `operations_design`, `operations_ec2_reference`, `operations_event_source_reference`, `operations_external_roles`, `operations_identity_ref`, `operations_key_ref`, `operations_reports_design`, `operations_schedule_reference`, `operator_inputs`, `role_boundaries`, `selection_receipt_candidate`, `ssm_runbooks`, `technology_selection_reference`, `w1_consumer_scope`

**出力**　`approved_operations_candidate`, `candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `effective_selection_candidate`, `host_patching_candidate`, `o2_notification_contract_candidate`, `operations_backup_inventory_candidate`, `operations_helix_transport_candidate`, `operations_notification_reference_candidate`, `operations_reference_candidate`, `operations_reports_candidate`, `preimpl_ssm_runbooks`, `w1_selection_boundary_candidate`

**直接定義するリソース型**　`aws_cloudwatch_event_rule`, `aws_cloudwatch_event_target`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[approved-operations.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ops-automation/approved-operations.tf)|`approved_operations`|[approved_operations](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/approved_operations)|
|[host-patching.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ops-automation/host-patching.tf)|`host_patching`|[host_patching](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/host_patching)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ops-automation/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ops-automation/main.tf.json)|`composition`|[ops-automation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/ops-automation)|
|[operations-reports.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ops-automation/operations-reports.tf)|`operations_reports`|[operations_reports](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/operations_reports)|
|[preimpl-ssm-runbooks.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ops-automation/preimpl-ssm-runbooks.tf)|`ssm_automation_runbooks`|[ssm_automation_runbooks](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ssm_automation_runbooks)|
|[technology-selection-input.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ops-automation/technology-selection-input.tf)|`selection_binding`|[technology_selection_binding](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection_binding) → [構成選択と環境境界](foundation.md)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ops-automation/tests)

## Stack · [ops-automation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/ops-automation)

**入力変数**　`configuration`, `prepared_configuration`, `scope`

**既定値が null の入力**　`configuration`, `prepared_configuration`

**出力**　`candidate_resources`, `operations_resources_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/ops-automation/main.tf.json)|`dynamodb_table`|[dynamodb_table](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dynamodb_table)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/ops-automation/main.tf.json)|`ops_automation`|[ops_automation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ops_automation)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/ops-automation/main.tf.json)|`ssm_operations`|[ssm_operations](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ssm_operations)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/ops-automation/main.tf.json)|`eventing`|[eventing](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eventing)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/ops-automation/tests)

## DEV · [ops-automation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/ops-automation)

**入力変数**　`configuration`, `operator_inputs`, `scope`

**既定値が null の入力**　`configuration`, `operator_inputs`

**出力**　`candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/ops-automation/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/ops-automation/main.tf.json)|`composition`|[ops-automation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/ops-automation)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/ops-automation/tests)

## 他の構成から受け取る情報

[依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/dependencies.json) の宣言を受取側ごとに掲載。条件欄の「—」は required_when の指定なし。

|ID|提供元 → 受取先|契約|条件|不足時|
|---|---|---|---|---|
|E035|kms:base → ops-automation:base|key-ref|cmk_ops_automation_base|BLOCK|
|E036|access:base → ops-automation:base|identity-ref|access_ops_automation_base|BLOCK|
|E066|ops-automation:base → ops-automation:dispatch|operations-ref|—|BLOCK|
|E067|observability:signals → ops-automation:dispatch|signal-ref|ops_observability|BLOCK|
|E087|tfstate:bootstrap → ops-automation:base|backend-ref|s3_ops_automation|BLOCK|

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[approved_operations](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/approved_operations)|`aws_appconfig_application`, `aws_appconfig_configuration_profile`, `aws_appconfig_deployment`, `aws_appconfig_deployment_strategy`, `aws_appconfig_environment`, `aws_appconfig_hosted_configuration_version`, `aws_cloudwatch_event_rule`, `aws_cloudwatch_event_target`, `aws_cloudwatch_metric_alarm`, `aws_iam_policy`, `aws_iam_role`, `aws_iam_role_policy`, `aws_lambda_permission`, `aws_scheduler_schedule`, `aws_sfn_state_machine`, `aws_sns_topic`, `aws_sns_topic_policy`, `aws_sns_topic_subscription`, `aws_sqs_queue`, `aws_sqs_queue_policy`, `aws_ssm_document`|[protected_functions](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/protected_functions)|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/approved_operations/tests)|
|[cost_guardrails](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cost_guardrails)|`aws_budgets_budget`, `aws_ce_anomaly_monitor`, `aws_ce_anomaly_subscription`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cost_guardrails/tests)|
|[dynamodb_table](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dynamodb_table)|`aws_dynamodb_table`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dynamodb_table/tests)|
|[eventing](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eventing)|`aws_cloudwatch_event_archive`, `aws_cloudwatch_event_bus`, `aws_pipes_pipe`, `aws_sns_topic`, `aws_sns_topic_policy`, `aws_sqs_queue`, `aws_sqs_queue_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eventing/tests)|
|[host_patching](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/host_patching)|`aws_cloudwatch_event_rule`, `aws_cloudwatch_event_target`, `aws_ssm_maintenance_window`, `aws_ssm_maintenance_window_target`, `aws_ssm_maintenance_window_task`, `aws_ssm_patch_baseline`, `aws_ssm_patch_group`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/host_patching/tests)|
|[operations_reports](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/operations_reports)|`aws_cloudwatch_event_rule`, `aws_cloudwatch_event_target`, `aws_cloudwatch_metric_alarm`, `aws_lambda_function_event_invoke_config`, `aws_lambda_permission`|[protected_functions](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/protected_functions)|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/operations_reports/tests)|
|[ops_automation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ops_automation)|`aws_appconfig_application`, `aws_appconfig_configuration_profile`, `aws_appconfig_environment`, `aws_sfn_state_machine`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ops_automation/tests)|
|[protected_functions](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/protected_functions)|`aws_iam_policy`, `aws_iam_role_policy`|[lambda_workload](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/lambda_workload) → [HTTP API と Lambda](serverless.md)|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/protected_functions/tests)|
|[ssm_automation_runbooks](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ssm_automation_runbooks)|`aws_iam_role`, `aws_iam_role_policy`, `aws_ssm_document`, `aws_ssm_maintenance_window_task`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ssm_automation_runbooks/tests)|
|[ssm_operations](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ssm_operations)|`aws_scheduler_schedule`, `aws_ssm_maintenance_window`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ssm_operations/tests)|
