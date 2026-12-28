# 組織・人員アクセスと権限境界

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

組織の制約、アカウントの IAM 設定、監査権限と開発者アクセスを分離する。運用者のサインインは operator_sign_in が null に固定され、Cognito ドメインの作成を閉じている。API 利用者の認証は別経路で扱う。

## 関連する実装と仕様

- [infra/services/prod/ca-central-1/access/operator-sign-in.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/access/operator-sign-in.tf)
- [cicd/contracts/source_prevention.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/cicd/contracts/source_prevention.py)
- [cicd/contracts/iam_policy.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/cicd/contracts/iam_policy.py)
- [docs/iam-access-operations.md](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/docs/iam-access-operations.md)

## PROD · [access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/access)

**入力変数**　`audit_access`, `configuration`, `identity_center_attestation`, `operator_inputs`, `operator_sign_in`, `organization_guardrails`, `permissions_boundaries`, `scope`, `service_identity_boundary_reference`, `service_identity_design`, `service_identity_existing_references`, `service_permission_design`, `service_permission_key_ref`, `service_permission_storage_reference`, `service_permission_stream_ref`, `workflow_job_design`

**既定値が null の入力**　`audit_access`, `configuration`, `identity_center_attestation`, `operator_inputs`, `operator_sign_in`, `organization_guardrails`, `permissions_boundaries`, `service_identity_boundary_reference`, `service_identity_design`, `service_identity_existing_references`, `service_permission_design`, `service_permission_key_ref`, `service_permission_storage_reference`, `service_permission_stream_ref`, `workflow_job_design`

**出力**　`candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `draft_identity_center_inventory`, `operator_sign_in_candidate`, `people_access_candidate`, `permission_ceilings_candidate`, `service_identity_reference_candidate`, `service_permission_reference_candidate`, `workflow_job_candidate`

**直接定義するリソース型**　`aws_iam_role`, `aws_iam_role_policy`, `aws_iam_role_policy_attachment`, `aws_ssoadmin_permissions_boundary_attachment`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[identity-center.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/access/identity-center.tf)|`iam_audit_access`|[iam_audit_access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/iam_audit_access)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/access/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/access/main.tf.json)|`org_guardrail_policies`|[org_guardrail_policies](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/org_guardrail_policies)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/access/main.tf.json)|`iam_access`|[iam_access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/iam_access)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/access/main.tf.json)|`iam_account_policies`|[iam_account_policies](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/iam_account_policies)|
|[operator-sign-in.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/access/operator-sign-in.tf)|`dashboard_sign_in`|[dashboard_sign_in](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dashboard_sign_in)|
|[permission-ceilings.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/access/permission-ceilings.tf)|`permissions_boundaries`|[permissions_boundaries](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/permissions_boundaries)|
|[permission-ceilings.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/access/permission-ceilings.tf)|`org_security_guardrails`|[org_security_guardrails](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/org_security_guardrails)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/access/tests)

## PROD · [developer-access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/developer-access)

**入力変数**　`aws_account_id`, `instance_schedule`, `instance_type`, `network_reference`, `prod_host_image`, `project`, `role_boundaries`, `subnet_key`, `tags`

**既定値が null の入力**　`instance_schedule`, `role_boundaries`

**出力**　`developer_access`, `developer_access_schedule`, `developer_access_schedule_reference_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[context.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/developer-access/context.tf)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[instance-schedule.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/developer-access/instance-schedule.tf)|`instance_schedule`|[instance_schedule_controller](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/instance_schedule_controller)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/developer-access/main.tf)|`developer_access`|[developer_access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/developer_access)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/developer-access/tests)

## DEV · [access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/access)

**入力変数**　`configuration`, `operator_inputs`, `scope`

**既定値が null の入力**　`configuration`, `operator_inputs`

**出力**　`candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `draft_identity_center_inventory`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/access/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/access/main.tf.json)|`org_guardrail_policies`|[org_guardrail_policies](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/org_guardrail_policies)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/access/main.tf.json)|`iam_access`|[iam_access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/iam_access)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/access/main.tf.json)|`iam_account_policies`|[iam_account_policies](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/iam_account_policies)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/access/tests)

## DEV · [developer-access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/developer-access)

**入力変数**　`aws_account_id`, `instance_type`, `network_reference`, `project`, `subnet_key`, `tags`

**既定値が null の入力**　—

**出力**　`developer_access`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[context.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/developer-access/context.tf)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/developer-access/main.tf)|`developer_access`|[developer_access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/developer_access)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/developer-access/tests)

## 他の構成から受け取る情報

[依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/dependencies.json) の宣言を受取側ごとに掲載。条件欄の「—」は required_when の指定なし。

|ID|提供元 → 受取先|契約|条件|不足時|
|---|---|---|---|---|
|E010|network:ready → developer-access:base|network-v1|—|BLOCK|
|E079|tfstate:bootstrap → developer-access:base|backend-ref|s3_developer_access|BLOCK|
|E081|tfstate:bootstrap → access:base|backend-ref|s3_access|BLOCK|

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[dashboard_sign_in](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dashboard_sign_in)|`aws_cognito_managed_login_branding`, `aws_cognito_user_group`, `aws_cognito_user_pool`, `aws_cognito_user_pool_client`, `aws_cognito_user_pool_domain`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dashboard_sign_in/tests)|
|[developer_access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/developer_access)|`aws_iam_instance_profile`, `aws_iam_role`, `aws_iam_role_policy_attachment`, `aws_instance`, `aws_security_group`, `aws_vpc_security_group_egress_rule`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/developer_access/tests)|
|[iam_access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/iam_access)|`aws_ssoadmin_customer_managed_policy_attachment`, `aws_ssoadmin_permission_set`, `aws_ssoadmin_permission_set_inline_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/iam_access/tests)|
|[iam_account_policies](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/iam_account_policies)|`aws_iam_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/iam_account_policies/tests)|
|[iam_audit_access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/iam_audit_access)|`aws_ssoadmin_managed_policy_attachment`, `aws_ssoadmin_permission_set`, `aws_ssoadmin_permission_set_inline_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/iam_audit_access/tests)|
|[instance_schedule_controller](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/instance_schedule_controller)|`aws_cloudwatch_metric_alarm`, `aws_iam_role`, `aws_iam_role_policy`, `aws_lambda_event_source_mapping`, `aws_scheduler_schedule`, `aws_scheduler_schedule_group`, `aws_sqs_queue`, `aws_sqs_queue_policy`, `aws_sqs_queue_redrive_allow_policy`|[lambda_workload](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/lambda_workload) → [HTTP API と Lambda](serverless.md)|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/instance_schedule_controller/tests)|
|[org_guardrail_policies](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/org_guardrail_policies)|`aws_organizations_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/org_guardrail_policies/tests)|
|[org_security_guardrails](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/org_security_guardrails)|`aws_organizations_policy`, `aws_organizations_policy_attachment`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/org_security_guardrails/tests)|
|[permissions_boundaries](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/permissions_boundaries)|`aws_iam_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/permissions_boundaries/tests)|
