# データベースとオブジェクト保存

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

RDS PostgreSQL と Aurora 用の入力を区別し、接続元の制約は database_access で扱う。S3 は用途別に分ける。DB 接続の TLS 検証、Secret の管理、バックアップからの復旧はそれぞれ別の確認事項。

## 関連する実装と仕様

- [docs/data-services.md](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/docs/data-services.md)
- [data/postgres-bootstrap](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/data/postgres-bootstrap)
- [infra/catalog/data-contracts.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/data-contracts.json)

## PROD · [database](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/database)

**入力変数**　`address_plan`, `configuration`, `database_access`, `database_compute_reference`, `database_key_ref`, `database_network_reference`, `legacy_database_engine`, `operator_inputs`, `postgres_design`, `scope`, `selection_receipt_candidate`, `technology_selection_reference`, `w1_consumer_scope`

**既定値が null の入力**　`address_plan`, `configuration`, `database_access`, `database_compute_reference`, `database_key_ref`, `database_network_reference`, `legacy_database_engine`, `operator_inputs`, `postgres_design`, `selection_receipt_candidate`, `technology_selection_reference`, `w1_consumer_scope`

**出力**　`candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `database_access_candidate`, `database_boundary_reference_candidate`, `database_connection_candidate`, `database_iam_auth_resource_id_candidate`, `database_reference_candidate`, `effective_selection_candidate`, `postgres_candidate`, `prod_database_operating_target`, `w1_selection_boundary_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[address-plan.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/database/address-plan.tf)|`address_plan`|[address_plan](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/address_plan) → [VPC・名前解決・通信制御](network.md)|
|[database-access.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/database/database-access.tf)|`database_access`|[database_access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/database_access)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/database/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/database/main.tf.json)|`rds_postgres`|[rds_postgres](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/rds_postgres)|
|[postgres-cluster.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/database/postgres-cluster.tf)|`postgres_cluster`|[postgres_cluster](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/postgres_cluster)|
|[technology-selection-input.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/database/technology-selection-input.tf)|`selection_binding`|[technology_selection_binding](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection_binding) → [構成選択と環境境界](foundation.md)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/database/tests)

## PROD · [storage](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/storage)

**入力変数**　`aws_account_id`, `prefix_candidate`, `project`, `s3_inventory`

**既定値が null の入力**　`prefix_candidate`, `s3_inventory`

**出力**　`audit_delivery_reference_candidate`, `prefix_policy_candidate`, `s3_inventory`, `storage_purpose_candidate`, `storage_reference_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/storage/main.tf)|`s3_purpose_buckets`|[s3_purpose_buckets](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/s3_purpose_buckets)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/storage/tests)

## DEV · [database](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/database)

**入力変数**　`configuration`, `operator_inputs`, `scope`

**既定値が null の入力**　`configuration`, `operator_inputs`

**出力**　`candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/database/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/database/main.tf.json)|`rds_postgres`|[rds_postgres](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/rds_postgres)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/database/tests)

## 他の構成から受け取る情報

[依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/dependencies.json) の宣言を受取側ごとに掲載。条件欄の「—」は required_when の指定なし。

|ID|提供元 → 受取先|契約|条件|不足時|
|---|---|---|---|---|
|E011|network:ready → database:resource|network-v2|—|BLOCK|
|E031|kms:base → database:resource|key-ref|cmk_database_resource|BLOCK|
|E032|access:base → database:resource|identity-ref|access_database_resource|BLOCK|
|E061|database:resource → database:protected|database-ref|—|BLOCK|
|E064|backup:association → database:protected|backup-coverage|backup_database|BLOCK|
|E085|tfstate:bootstrap → database:resource|backend-ref|s3_database|BLOCK|

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[database_access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/database_access)|`aws_db_parameter_group`, `aws_db_subnet_group`, `aws_rds_cluster_parameter_group`, `aws_security_group`, `aws_vpc_security_group_ingress_rule`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/database_access/tests)|
|[postgres_cluster](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/postgres_cluster)|`aws_cloudwatch_log_group`, `aws_iam_role`, `aws_iam_role_policy_attachment`, `aws_rds_cluster`, `aws_rds_cluster_instance`, `aws_rds_cluster_parameter_group`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/postgres_cluster/tests)|
|[rds_postgres](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/rds_postgres)|`aws_db_instance`, `aws_rds_cluster`, `aws_rds_cluster_instance`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/rds_postgres/tests)|
|[s3_purpose_buckets](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/s3_purpose_buckets)|`aws_s3_bucket`, `aws_s3_bucket_lifecycle_configuration`, `aws_s3_bucket_logging`, `aws_s3_bucket_notification`, `aws_s3_bucket_object_lock_configuration`, `aws_s3_bucket_ownership_controls`, `aws_s3_bucket_policy`, `aws_s3_bucket_public_access_block`, `aws_s3_bucket_server_side_encryption_configuration`, `aws_s3_bucket_versioning`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/s3_purpose_buckets/tests)|
