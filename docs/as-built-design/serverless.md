# HTTP API と Lambda

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

HTTP API、Lambda、成果物バケット、Secret の構成を共通 Stack に集める。Root が渡す構成と Stack の各呼出条件を対にして確認する。REST 経路や実環境での呼出成功はこの構成から推定しない。

## 関連する実装と仕様

- [infra/stacks/serverless-api](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/serverless-api)

## PROD · [serverless-api](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/serverless-api)

**入力変数**　`artifact_key`, `artifact_key_ref`, `artifact_object_version`, `artifact_receipt`, `aws_account_id`, `binding_witness`, `enable_secret_read`, `lambda_handler`, `lambda_runtime`, `log_deletion_protection`, `project`, `role_boundaries`, `scope`

**既定値が null の入力**　`artifact_key_ref`, `artifact_receipt`, `binding_witness`, `role_boundaries`

**出力**　`api_access_log_group_name`, `api_id`, `api_invoke_url`, `artifact_bucket_name`, `artifact_candidate`, `deployment_binding_check`, `lambda_function_arn`, `lambda_function_name`, `lambda_log_group_name`, `secret_metadata_arn`, `telemetry_log_groups_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[context.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/serverless-api/context.tf)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/serverless-api/main.tf)|`serverless_api`|[serverless-api](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/serverless-api)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/serverless-api/tests)

## Stack · [serverless-api](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/serverless-api)

**入力変数**　`artifact_key`, `artifact_key_ref`, `artifact_object_version`, `aws_account_id`, `enable_secret_read`, `environment`, `lambda_handler`, `lambda_runtime`, `log_deletion_protection`, `permissions_boundary_arn`, `project`

**既定値が null の入力**　`artifact_key_ref`, `permissions_boundary_arn`

**出力**　`api_access_log_group_name`, `api_id`, `api_invoke_url`, `artifact_bucket_name`, `lambda_function_arn`, `lambda_function_name`, `lambda_log_group_name`, `secret_metadata_arn`, `verification`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/serverless-api/main.tf)|`artifact_bucket`|[s3_artifact_bucket](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/s3_artifact_bucket)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/serverless-api/main.tf)|`secret_metadata`|[secrets_manager](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/secrets_manager)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/serverless-api/main.tf)|`lambda_workload`|[lambda_workload](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/lambda_workload)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/serverless-api/main.tf)|`http_api`|[api_gateway_http](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/api_gateway_http)|

## DEV · [serverless-api](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/serverless-api)

**入力変数**　`artifact_key`, `artifact_object_version`, `aws_account_id`, `enable_secret_read`, `lambda_handler`, `lambda_runtime`, `log_deletion_protection`, `project`

**既定値が null の入力**　—

**出力**　`api_access_log_group_name`, `api_id`, `api_invoke_url`, `artifact_bucket_name`, `lambda_function_arn`, `lambda_function_name`, `lambda_log_group_name`, `secret_metadata_arn`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[context.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/serverless-api/context.tf)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/serverless-api/main.tf)|`serverless_api`|[serverless-api](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/serverless-api)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/serverless-api/tests)

## 他の構成から受け取る情報

[依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/dependencies.json) の宣言を受取側ごとに掲載。条件欄の「—」は required_when の指定なし。

|ID|提供元 → 受取先|契約|条件|不足時|
|---|---|---|---|---|
|E021|kms:base → serverless-api:base|key-ref|cmk_serverless_api_base|BLOCK|
|E022|access:base → serverless-api:base|identity-ref|access_serverless_api_base|BLOCK|
|E077|tfstate:bootstrap → serverless-api:base|backend-ref|s3_serverless_api|BLOCK|

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[api_gateway_http](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/api_gateway_http)|`aws_apigatewayv2_api`, `aws_apigatewayv2_integration`, `aws_apigatewayv2_route`, `aws_apigatewayv2_stage`, `aws_cloudwatch_log_group`, `aws_lambda_permission`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/api_gateway_http/tests)|
|[lambda_workload](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/lambda_workload)|`aws_cloudwatch_log_group`, `aws_iam_role`, `aws_iam_role_policy`, `aws_lambda_function`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/lambda_workload/tests)|
|[s3_artifact_bucket](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/s3_artifact_bucket)|`aws_s3_bucket`, `aws_s3_bucket_ownership_controls`, `aws_s3_bucket_policy`, `aws_s3_bucket_public_access_block`, `aws_s3_bucket_server_side_encryption_configuration`, `aws_s3_bucket_versioning`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/s3_artifact_bucket/tests)|
|[secrets_manager](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/secrets_manager)|`aws_secretsmanager_secret`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/secrets_manager/tests)|
