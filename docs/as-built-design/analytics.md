# データレイク・DWH・検索とワークフロー

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

Glue のカタログと品質検査、Lake Formation の権限、EMR の処理、Redshift の取込みを段階ごとに分ける。検索には OpenSearch 系の構成を持つ。MWAA への配布と dbt イメージは実行環境・依存物の確認が残る。

## 関連する実装と仕様

- [docs/data-services.md](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/docs/data-services.md)
- [data/dags](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/data/dags)
- [data/dbt](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/data/dbt)
- [data/redshift-migrations](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/data/redshift-migrations)
- [data/spark](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/data/spark)
- [data/search-roles](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/data/search-roles)
- [data/vector-search](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/data/vector-search)
- [images/dbt](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/images/dbt)

## PROD · [data-warehouse](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-warehouse)

**入力変数**　`ai_search_collection`, `configuration`, `data_search_domain`, `lake_access`, `legacy_data_opensearch`, `mwaa_delivery_v2`, `operator_inputs`, `redshift_warehouse`, `scope`, `selection_receipt_candidate`, `service_zone_reference`, `spark_job`, `technology_selection_reference`, `w1_consumer_scope`, `warehouse_compute_reference`, `warehouse_endpoint_reference`, `warehouse_identity_ref`, `warehouse_key_ref`, `warehouse_network_reference`, `warehouse_processing_design`, `warehouse_storage_reference`, `workflow_cluster_access`

**既定値が null の入力**　`ai_search_collection`, `configuration`, `data_search_domain`, `lake_access`, `legacy_data_opensearch`, `mwaa_delivery_v2`, `operator_inputs`, `redshift_warehouse`, `selection_receipt_candidate`, `service_zone_reference`, `spark_job`, `technology_selection_reference`, `w1_consumer_scope`, `warehouse_compute_reference`, `warehouse_endpoint_reference`, `warehouse_identity_ref`, `warehouse_key_ref`, `warehouse_network_reference`, `warehouse_processing_design`, `warehouse_storage_reference`, `workflow_cluster_access`

**出力**　`ai_search_collection_candidate`, `ai_search_reference_candidate`, `candidate_interfaces`, `candidate_mwaa_delivery`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `data_search_reference_candidate`, `effective_selection_candidate`, `lake_access_candidate`, `mwaa_v2_review_status`, `redshift_warehouse_candidate`, `search_boundary_reference_candidate`, `spark_job`, `w1_selection_boundary_candidate`, `warehouse_boundary_reference_candidate`, `warehouse_data_sink_candidate`, `warehouse_processing_candidate`, `workflow_access_candidate`

**直接定義するリソース型**　`aws_security_group`, `aws_vpc_security_group_egress_rule`, `aws_vpc_security_group_ingress_rule`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[lake-access.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-warehouse/lake-access.tf)|`lake_access`|[lake_access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/lake_access)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-warehouse/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-warehouse/main.tf.json)|`composition`|[data-warehouse](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-warehouse)|
|[preimpl-ai-search.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-warehouse/preimpl-ai-search.tf)|`ai_search_collection`|[opensearch_serverless_collection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/opensearch_serverless_collection)|
|[preimpl-redshift-warehouse.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-warehouse/preimpl-redshift-warehouse.tf)|`redshift_warehouse`|[redshift_serverless_warehouse](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/redshift_serverless_warehouse)|
|[technology-selection-input.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-warehouse/technology-selection-input.tf)|`selection_binding`|[technology_selection_binding](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection_binding) → [構成選択と環境境界](foundation.md)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-warehouse/tests)

## Stack · [data-warehouse](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-warehouse)

**入力変数**　`configuration`, `delivery`, `delivery_v2`, `prepared_configuration`, `prepared_search_configuration`, `scope`

**既定値が null の入力**　`configuration`, `delivery`, `delivery_v2`, `prepared_configuration`, `prepared_search_configuration`

**出力**　`candidate_resources`, `data_search_resources_candidate`, `mwaa_delivery`, `mwaa_v2_review_status`, `warehouse_processing_resources_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-warehouse/main.tf.json)|`redshift_serverless`|[redshift_serverless](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/redshift_serverless)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-warehouse/main.tf.json)|`glue_catalog`|[glue_catalog](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/glue_catalog)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-warehouse/main.tf.json)|`emr_serverless`|[emr_serverless](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/emr_serverless)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-warehouse/main.tf.json)|`mwaa_environment`|[mwaa_environment](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/mwaa_environment)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-warehouse/main.tf.json)|`glue_data_quality`|[glue_data_quality](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/glue_data_quality)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-warehouse/main.tf.json)|`opensearch`|[opensearch](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/opensearch)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-warehouse/tests)

## DEV · [data-warehouse](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/data-warehouse)

**入力変数**　`configuration`, `operator_inputs`, `scope`, `spark_job`

**既定値が null の入力**　`configuration`, `operator_inputs`, `spark_job`

**出力**　`candidate_interfaces`, `candidate_mwaa_delivery`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `spark_job`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/data-warehouse/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/data-warehouse/main.tf.json)|`composition`|[data-warehouse](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-warehouse)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/data-warehouse/tests)

## 他の構成から受け取る情報

[依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/dependencies.json) の宣言を受取側ごとに掲載。条件欄の「—」は required_when の指定なし。

|ID|提供元 → 受取先|契約|条件|不足時|
|---|---|---|---|---|
|E014|network:ready → data-warehouse:base|network-v2|vpc_data_warehouse|BLOCK|
|E041|kms:base → data-warehouse:base|key-ref|cmk_data_warehouse_base|BLOCK|
|E042|access:base → data-warehouse:base|identity-ref|access_data_warehouse_base|BLOCK|
|E070|data-warehouse:base → data-warehouse:mwaa-ready|warehouse-ref|—|BLOCK|
|E071|data-warehouse:mwaa-ready → data-warehouse:dag|mwaa-ref|—|BLOCK|
|E072|platform-addons:workloads → data-warehouse:dag|dbt-execution-ref|mwaa_dbt|BLOCK|
|E073|data-streaming:delivery → data-warehouse:dag|data-route-ref|dag_stream_input|BLOCK|
|E090|tfstate:bootstrap → data-warehouse:base|backend-ref|s3_data_warehouse|BLOCK|

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[emr_serverless](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/emr_serverless)|`aws_cloudwatch_log_group`, `aws_emrserverless_application`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/emr_serverless/tests)|
|[glue_catalog](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/glue_catalog)|`aws_glue_catalog_database`, `aws_glue_catalog_table`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/glue_catalog/tests)|
|[glue_data_quality](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/glue_data_quality)|`aws_glue_data_quality_ruleset`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/glue_data_quality/tests)|
|[lake_access](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/lake_access)|`aws_lakeformation_data_lake_settings`, `aws_lakeformation_permissions`, `aws_lakeformation_resource`, `aws_securitylake_subscriber`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/lake_access/tests)|
|[mwaa_environment](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/mwaa_environment)|`aws_iam_role_policy`, `aws_mwaa_environment`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/mwaa_environment/tests)|
|[opensearch](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/opensearch)|`aws_cloudwatch_log_group`, `aws_cloudwatch_log_resource_policy`, `aws_opensearch_domain`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/opensearch/tests)|
|[opensearch_serverless_collection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/opensearch_serverless_collection)|`aws_opensearchserverless_access_policy`, `aws_opensearchserverless_collection`, `aws_opensearchserverless_lifecycle_policy`, `aws_opensearchserverless_security_policy`, `aws_opensearchserverless_vpc_endpoint`, `aws_security_group`, `aws_vpc_security_group_ingress_rule`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/opensearch_serverless_collection/tests)|
|[redshift_serverless](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/redshift_serverless)|`aws_redshiftserverless_namespace`, `aws_redshiftserverless_workgroup`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/redshift_serverless/tests)|
|[redshift_serverless_warehouse](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/redshift_serverless_warehouse)|`aws_iam_role`, `aws_iam_role_policy`, `aws_redshiftserverless_namespace`, `aws_redshiftserverless_usage_limit`, `aws_redshiftserverless_workgroup`, `aws_security_group`, `aws_vpc_security_group_egress_rule`, `aws_vpc_security_group_ingress_rule`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/redshift_serverless_warehouse/tests)|
