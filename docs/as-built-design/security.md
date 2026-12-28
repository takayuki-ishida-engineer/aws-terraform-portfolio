# 監査・脅威検知と対応

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

アカウントの監査とログ収集を基盤に、イベント選別、対応用キュー、判断記録、封じ込め、復旧を分ける。応答系は Root の入力で閉じており、実際の検知時間や封じ込め実績は未測定。

シークレットの読取り（`GetSecretValue`、`BatchGetSecretValue`）は、許可した Role 以外の主体を検知する。発行元 Role の情報がない IAM ユーザーと root の読取りも対象に含む。root の読取りは root 利用の検知と重複して通知される。規則は [rules.json.tftpl](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_event_rules/patterns/rules.json.tftpl) にある。EventBridge での実際の配信は未確認。

## 関連する実装と仕様

- [docs/threat-response.md](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/docs/threat-response.md)
- [ops/lambdas/threat_response](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/ops/lambdas/threat_response)
- [data/security-lake](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/data/security-lake)
- [infra/catalog/threat-names.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/threat-names.json)
- [security/policies](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/security/policies)

## Stack · [security](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/security)

**入力変数**　`audit_recording`, `configuration`, `pki_prepared_configuration`, `prepared_configuration`, `scope`

**既定値が null の入力**　`configuration`, `pki_prepared_configuration`, `prepared_configuration`

**出力**　`audit_threat_resources_candidate`, `candidate_resources`, `pki_resources_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/security/main.tf.json)|`audit_logging`|[audit_logging](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/audit_logging)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/security/main.tf.json)|`threat_detection`|[threat_detection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/threat_detection)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/security/main.tf.json)|`security_lake`|[security_lake](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_lake)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/security/main.tf.json)|`private_ca`|[private_ca](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/private_ca) → [証明書の発行・更新・失効](pki.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/security/main.tf.json)|`certificate_automation`|[certificate_automation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/certificate_automation) → [証明書の発行・更新・失効](pki.md)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/security/tests)

## PROD · [security-baseline](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline)

**入力変数**　`account_security_defaults`, `audit_key_reference`, `audit_recording`, `audit_storage_reference`, `audit_threat_design`, `certificate_design`, `configuration`, `detection_design`, `operator_inputs`, `origin_revocation`, `pki_design`, `prod_rotation_refs`, `scope`, `security_identity_reference`, `security_storage_reference`, `selection_receipt_candidate`, `technology_selection_reference`, `threat_response_design`, `w1_consumer_scope`

**既定値が null の入力**　`account_security_defaults`, `audit_key_reference`, `audit_recording`, `audit_storage_reference`, `audit_threat_design`, `certificate_design`, `configuration`, `detection_design`, `operator_inputs`, `origin_revocation`, `pki_design`, `security_identity_reference`, `security_storage_reference`, `selection_receipt_candidate`, `technology_selection_reference`, `threat_response_design`, `w1_consumer_scope`

**出力**　`account_security_defaults_candidate`, `audit_service_reference_candidate`, `audit_threat_reference_candidate`, `candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `certificate_rotation_candidate`, `detection_candidate`, `effective_selection_candidate`, `origin_revocation_candidate`, `pki_reference_candidate`, `prod_rotation_candidate`, `security_lake_reference_candidate`, `threat_response_candidate`, `w1_selection_boundary_candidate`, `w2_pki_purpose_profile`

**直接定義するリソース型**　`aws_cloudwatch_metric_alarm`, `aws_scheduler_schedule`, `aws_sfn_state_machine`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[account-defaults.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/account-defaults.tf)|`account_security_defaults`|[account_security_defaults](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/account_security_defaults)|
|[certificate-rotation.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/certificate-rotation.tf)|`purpose_certificate_authorities`|[purpose_certificate_authorities](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/purpose_certificate_authorities) → [証明書の発行・更新・失効](pki.md)|
|[certificate-rotation.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/certificate-rotation.tf)|`certificate_rotation`|[certificate_rotation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/certificate_rotation) → [証明書の発行・更新・失効](pki.md)|
|[detection.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/detection.tf)|`audit_log_delivery`|[audit_log_delivery](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/audit_log_delivery)|
|[detection.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/detection.tf)|`cloudtrail_data_events`|[cloudtrail_data_events](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cloudtrail_data_events)|
|[detection.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/detection.tf)|`guardduty_protection_plans`|[guardduty_protection_plans](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/guardduty_protection_plans)|
|[detection.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/detection.tf)|`security_lake_collection`|[security_lake_collection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_lake_collection)|
|[detection.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/detection.tf)|`security_lake_subscriber`|[security_lake_subscriber](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_lake_subscriber)|
|[detection.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/detection.tf)|`security_log_signals`|[security_log_signals](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_log_signals)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/main.tf.json)|`composition`|[security](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/security)|
|[technology-selection-input.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/technology-selection-input.tf)|`selection_binding`|[technology_selection_binding](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection_binding) → [構成選択と環境境界](foundation.md)|
|[threat-response.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/threat-response.tf)|`threat_response`|[threat_response](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/threat_response)|
|[threat-response.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/threat-response.tf)|`security_event_rules`|[security_event_rules](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_event_rules)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/tests)

## DEV · [security-baseline](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/security-baseline)

**入力変数**　`configuration`, `operator_inputs`, `scope`

**既定値が null の入力**　`configuration`, `operator_inputs`

**出力**　`candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/security-baseline/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/security-baseline/main.tf.json)|`composition`|[security](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/security)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/security-baseline/tests)

## 他の構成から受け取る情報

[依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/dependencies.json) の宣言を受取側ごとに掲載。条件欄の「—」は required_when の指定なし。

|ID|提供元 → 受取先|契約|条件|不足時|
|---|---|---|---|---|
|E025|kms:base → security-baseline:base|key-ref|cmk_security_baseline_base|BLOCK|
|E026|access:base → security-baseline:base|identity-ref|access_security_baseline_base|BLOCK|
|E047|security-baseline:base → security-baseline:certificate-ready|pki-ref|—|BLOCK|
|E082|tfstate:bootstrap → security-baseline:base|backend-ref|s3_security_baseline|BLOCK|

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[account_security_defaults](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/account_security_defaults)|`aws_ebs_default_kms_key`, `aws_ebs_encryption_by_default`, `aws_ebs_snapshot_block_public_access`, `aws_ec2_image_block_public_access`, `aws_ec2_instance_metadata_defaults`, `aws_ec2_serial_console_access`, `aws_iam_account_password_policy`, `aws_s3_account_public_access_block`, `aws_ssm_service_setting`, `aws_vpc_block_public_access_options`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/account_security_defaults/tests)|
|[audit_log_delivery](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/audit_log_delivery)|`aws_iam_role`, `aws_iam_role_policy`|[cloudwatch_logs](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cloudwatch_logs) → [監視・ログと外部通知](monitoring.md)|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/audit_log_delivery/tests)|
|[audit_logging](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/audit_logging)|`aws_cloudtrail`, `aws_config_configuration_recorder`, `aws_config_configuration_recorder_status`, `aws_config_delivery_channel`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/audit_logging/tests)|
|[cloudtrail_data_events](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cloudtrail_data_events)|`aws_cloudtrail`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cloudtrail_data_events/tests)|
|[guardduty_protection_plans](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/guardduty_protection_plans)|`aws_guardduty_detector`, `aws_guardduty_detector_feature`, `aws_guardduty_organization_configuration`, `aws_guardduty_organization_configuration_feature`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/guardduty_protection_plans/tests)|
|[security_event_rules](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_event_rules)|`aws_cloudwatch_event_rule`, `aws_cloudwatch_event_target`, `aws_cloudwatch_metric_alarm`, `aws_iam_role`, `aws_iam_role_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_event_rules/tests)|
|[security_lake](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_lake)|`aws_securitylake_aws_log_source`, `aws_securitylake_data_lake`|[security_lake_subscriber](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_lake_subscriber)|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_lake/tests)|
|[security_lake_collection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_lake_collection)|`aws_iam_role`, `aws_iam_role_policy_attachment`, `aws_securitylake_aws_log_source`, `aws_securitylake_data_lake`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_lake_collection/tests)|
|[security_lake_subscriber](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_lake_subscriber)|`aws_securitylake_subscriber`, `aws_securitylake_subscriber_notification`|—|—|
|[security_log_signals](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_log_signals)|`aws_cloudwatch_log_metric_filter`, `aws_cloudwatch_metric_alarm`, `aws_cloudwatch_query_definition`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/security_log_signals/tests)|
|[threat_detection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/threat_detection)|`aws_accessanalyzer_analyzer`, `aws_ecr_registry_scanning_configuration`, `aws_guardduty_detector`, `aws_guardduty_detector_feature`, `aws_inspector2_enabler`, `aws_macie2_account`, `aws_macie2_classification_job`, `aws_securityhub_account`, `aws_securityhub_account_v2`, `aws_securityhub_standards_subscription`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/threat_detection/tests)|
|[threat_response](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/threat_response)|`aws_cloudwatch_event_rule`, `aws_cloudwatch_event_target`, `aws_cloudwatch_metric_alarm`, `aws_dynamodb_table`, `aws_lambda_event_source_mapping`, `aws_lambda_permission`, `aws_security_group`, `aws_sns_topic`, `aws_sns_topic_policy`, `aws_sns_topic_subscription`, `aws_sqs_queue`, `aws_sqs_queue_policy`, `aws_sqs_queue_redrive_allow_policy`, `aws_sqs_queue_redrive_policy`|[protected_functions](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/protected_functions) → [承認付き運用・保守と費用管理](operations.md)|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/threat_response/tests)|
