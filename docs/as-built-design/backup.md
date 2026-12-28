# バックアップと隔離復旧

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

バックアップ計画、保護条件、隔離コピーの責務を分離する。復旧時は隔離先ネットワークと保管先を確認する。コピー成功と復元可能性は別々に実環境で確認が必要。

## 関連する実装と仕様

- [docs/data-services.md](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/docs/data-services.md)
- [infra/catalog/runbooks.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/runbooks.json)

## PROD · [backup](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/backup)

**入力変数**　`backup_alarm_reference`, `backup_backend_reference`, `backup_config_reference`, `backup_database_reference`, `backup_explicit_resource_reference`, `backup_isolation`, `backup_key_reference`, `backup_protection`, `backup_restore_isolation_reference`, `backup_search_snapshot_reference`, `backup_storage_reference`, `backup_warehouse_reference`, `configuration`, `operator_inputs`, `scope`

**既定値が null の入力**　`backup_alarm_reference`, `backup_backend_reference`, `backup_config_reference`, `backup_database_reference`, `backup_explicit_resource_reference`, `backup_isolation`, `backup_key_reference`, `backup_protection`, `backup_restore_isolation_reference`, `backup_search_snapshot_reference`, `backup_storage_reference`, `backup_warehouse_reference`, `configuration`, `operator_inputs`

**出力**　`backup_isolation_candidate`, `backup_protection`, `backup_reference_candidate`, `candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `prod_recovery_objectives`, `vault-ref-prod-nolock-v2`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[isolation.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/backup/isolation.tf)|`backup_isolation`|[backup_isolation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/backup_isolation)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/backup/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/backup/main.tf.json)|`backup_plan`|[backup_plan](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/backup_plan)|
|[preimpl-backup-protection.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/backup/preimpl-backup-protection.tf)|`backup_protection`|[backup_protection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/backup_protection)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/backup/tests)

## DEV · [backup](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/backup)

**入力変数**　`configuration`, `operator_inputs`, `scope`

**既定値が null の入力**　`configuration`, `operator_inputs`

**出力**　`candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/backup/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/backup/main.tf.json)|`backup_plan`|[backup_plan](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/backup_plan)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/backup/tests)

## 他の構成から受け取る情報

[依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/dependencies.json) の宣言を受取側ごとに掲載。条件欄の「—」は required_when の指定なし。

|ID|提供元 → 受取先|契約|条件|不足時|
|---|---|---|---|---|
|E037|kms:base → backup:vault|key-ref|cmk_backup_vault|BLOCK|
|E038|access:base → backup:vault|identity-ref|access_backup_vault|BLOCK|
|E062|backup:vault → backup:association|vault-ref|—|BLOCK|
|E063|database:resource → backup:association|backup-target-ref|backup_database|BLOCK|
|E088|tfstate:bootstrap → backup:vault|backend-ref|s3_backup|BLOCK|

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[backup_isolation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/backup_isolation)|`aws_backup_logically_air_gapped_vault`, `aws_backup_plan`, `aws_backup_region_settings`, `aws_backup_selection`, `aws_backup_vault_lock_configuration`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/backup_isolation/tests)|
|[backup_plan](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/backup_plan)|`aws_backup_logically_air_gapped_vault`, `aws_backup_plan`, `aws_backup_restore_testing_plan`, `aws_backup_restore_testing_selection`, `aws_backup_selection`, `aws_backup_vault`, `aws_backup_vault_lock_configuration`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/backup_plan/tests)|
|[backup_protection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/backup_protection)|`aws_backup_framework`, `aws_backup_plan`, `aws_backup_restore_testing_plan`, `aws_backup_restore_testing_selection`, `aws_backup_selection`, `aws_backup_vault`, `aws_backup_vault_lock_configuration`, `aws_backup_vault_notifications`, `aws_backup_vault_policy`, `aws_cloudwatch_event_rule`, `aws_cloudwatch_event_target`, `aws_cloudwatch_metric_alarm`, `aws_iam_role`, `aws_iam_role_policy`, `aws_iam_role_policy_attachment`, `aws_sns_topic`, `aws_sns_topic_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/backup_protection/tests)|
