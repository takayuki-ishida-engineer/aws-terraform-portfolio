# メッセージングとストリーム処理

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

キューとトピックの通知系を MSK のストリーム処理と分ける。MSK Connect、Firehose、Flink はデータ契約に従って接続する。スキーマと配信先の確認が取れない場合は受入れを保留する。

## 関連する実装と仕様

- [data/flink](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/data/flink)
- [infra/catalog/data-contracts.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/data-contracts.json)
- [cicd/contracts/data_contracts.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/cicd/contracts/data_contracts.py)

## PROD · [data-streaming](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-streaming)

**入力変数**　`address_plan`, `application_messaging`, `configuration`, `connect_artifact`, `flink_artifact`, `flink_route_review`, `operator_inputs`, `scope`, `selection_receipt_candidate`, `self_managed_kafka`, `streaming_compute_reference`, `streaming_design`, `streaming_identity_ref`, `streaming_key_ref`, `streaming_network_reference`, `streaming_schema_design`, `streaming_sink_reference`, `streaming_storage_reference`, `technology_selection_reference`, `w1_consumer_scope`

**既定値が null の入力**　`address_plan`, `application_messaging`, `configuration`, `connect_artifact`, `flink_artifact`, `flink_route_review`, `operator_inputs`, `selection_receipt_candidate`, `self_managed_kafka`, `streaming_compute_reference`, `streaming_design`, `streaming_identity_ref`, `streaming_key_ref`, `streaming_network_reference`, `streaming_schema_design`, `streaming_sink_reference`, `streaming_storage_reference`, `technology_selection_reference`, `w1_consumer_scope`

**出力**　`application_messaging_candidate`, `candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `connect_artifact_candidate`, `effective_selection_candidate`, `flink_artifact`, `flink_route_review_candidate`, `self_managed_kafka_candidate`, `streaming_boundary_reference_candidate`, `streaming_connection_candidate`, `w1_selection_boundary_candidate`

**直接定義するリソース型**　`aws_security_group`, `aws_vpc_security_group_egress_rule`, `aws_vpc_security_group_ingress_rule`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[address-plan.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-streaming/address-plan.tf)|`address_plan`|[address_plan](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/address_plan) → [VPC・名前解決・通信制御](network.md)|
|[application-messaging.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-streaming/application-messaging.tf)|`application_messaging`|[application_messaging](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/application_messaging)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-streaming/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-streaming/main.tf.json)|`composition`|[data-streaming](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-streaming)|
|[technology-selection-input.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-streaming/technology-selection-input.tf)|`selection_binding`|[technology_selection_binding](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection_binding) → [構成選択と環境境界](foundation.md)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/data-streaming/tests)

## Stack · [data-streaming](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-streaming)

**入力変数**　`configuration`, `flink_artifact`, `prepared_configuration`, `scope`

**既定値が null の入力**　`configuration`, `flink_artifact`, `prepared_configuration`

**出力**　`candidate_resources`, `streaming_resource_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-streaming/main.tf.json)|`msk_cluster`|[msk_cluster](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/msk_cluster)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-streaming/main.tf.json)|`msk_connect`|[msk_connect](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/msk_connect)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-streaming/main.tf.json)|`flink_application`|[flink_application](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/flink_application)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-streaming/main.tf.json)|`firehose_stream`|[firehose_stream](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/firehose_stream)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-streaming/tests)

## DEV · [data-streaming](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/data-streaming)

**入力変数**　`configuration`, `flink_artifact`, `operator_inputs`, `scope`

**既定値が null の入力**　`configuration`, `flink_artifact`, `operator_inputs`

**出力**　`candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `flink_artifact`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/data-streaming/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/data-streaming/main.tf.json)|`composition`|[data-streaming](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/data-streaming)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/data-streaming/tests)

## 他の構成から受け取る情報

[依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/dependencies.json) の宣言を受取側ごとに掲載。条件欄の「—」は required_when の指定なし。

|ID|提供元 → 受取先|契約|条件|不足時|
|---|---|---|---|---|
|E013|network:ready → data-streaming:base|network-v2|vpc_data_streaming|BLOCK|
|E039|kms:base → data-streaming:base|key-ref|cmk_data_streaming_base|BLOCK|
|E040|access:base → data-streaming:base|identity-ref|access_data_streaming_base|BLOCK|
|E068|data-streaming:base → data-streaming:delivery|stream-ref|—|BLOCK|
|E069|data-warehouse:base → data-streaming:delivery|data-sink-ref|stream_warehouse_sink|BLOCK|
|E089|tfstate:bootstrap → data-streaming:base|backend-ref|s3_data_streaming|BLOCK|

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[application_messaging](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/application_messaging)|`aws_cloudwatch_metric_alarm`, `aws_iam_role`, `aws_iam_role_policy`, `aws_scheduler_schedule`, `aws_sns_topic`, `aws_sns_topic_policy`, `aws_sns_topic_subscription`, `aws_sqs_queue`, `aws_sqs_queue_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/application_messaging/tests)|
|[firehose_stream](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/firehose_stream)|`aws_cloudwatch_log_group`, `aws_cloudwatch_log_stream`, `aws_kinesis_firehose_delivery_stream`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/firehose_stream/tests)|
|[flink_application](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/flink_application)|`aws_cloudwatch_log_group`, `aws_cloudwatch_log_stream`, `aws_kinesisanalyticsv2_application`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/flink_application/tests)|
|[msk_cluster](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/msk_cluster)|`aws_cloudwatch_log_group`, `aws_glue_registry`, `aws_glue_schema`, `aws_msk_cluster`, `aws_msk_cluster_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/msk_cluster/tests)|
|[msk_connect](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/msk_connect)|`aws_cloudwatch_log_group`, `aws_mskconnect_connector`, `aws_mskconnect_custom_plugin`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/msk_connect/tests)|
