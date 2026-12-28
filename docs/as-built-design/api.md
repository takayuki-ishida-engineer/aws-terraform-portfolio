# REST API・認証とプライベート接続

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

Regional API のオリジン証明書による接続制限とトークンのスコープによるメソッド認可を重ねる。バックエンド側では API Gateway ステージから Istio への接続を別の証明書で制限する。Private REST API には専用のモジュールがある。

PROD の受付認可の関数は、暗号化した状態表を読むため、運用用の鍵を DynamoDB 経由の復号に限って使える。鍵の直接利用、暗号化、データ鍵の生成、Grant の作成は許可しない。

## 関連する実装と仕様

- [docs/certificate-rotation.md](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/docs/certificate-rotation.md)
- [infra/catalog/app-connections.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/app-connections.json)
- [cicd/contracts/app_connections.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/cicd/contracts/app_connections.py)

## PROD · [api](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/api)

**入力変数**　`access_token_minutes`, `approved_scope_names`, `aws_account_id`, `backend_readback`, `binding_witness`, `callback_urls`, `certificate_parameter_name`, `certificate_ref`, `default_redirect_uri`, `deletion_protection`, `feature_plan`, `id_token_minutes`, `logout_urls`, `mfa_configuration`, `password_minimum_length`, `private_candidate`, `prod_origin_authorization`, `project`, `refresh_token_hours`, `resource_server_identifier`, `rest_private_integration`, `scope`, `scopes`, `tags`

**既定値が null の入力**　`backend_readback`, `binding_witness`, `certificate_parameter_name`, `certificate_ref`, `private_candidate`, `prod_origin_authorization`, `rest_private_integration`

**出力**　`api_reference_candidate`, `authentication`, `backend_ready`, `private_integration_receipt_check`, `prod_origin_authorization`, `rest_core`, `rest_private_integration`, `scope_connection`

**直接定義するリソース型**　`aws_cloudwatch_log_group`, `aws_iam_role`, `aws_iam_role_policy`, `aws_lambda_function`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[context.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/api/context.tf)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/api/main.tf)|`api_gateway_rest`|[api_gateway_rest](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/api_gateway_rest)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/api/main.tf)|`cognito_auth`|[cognito_auth](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cognito_auth)|
|[preimpl-rest-private-integration.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/api/preimpl-rest-private-integration.tf)|`rest_private_integration`|[api_gateway_rest_private](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/api_gateway_rest_private)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/api/tests)

## DEV · [api](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/api)

**入力変数**　`access_token_minutes`, `allow_dev_loopback`, `approved_scope_names`, `aws_account_id`, `callback_urls`, `certificate_parameter_name`, `default_redirect_uri`, `deletion_protection`, `feature_plan`, `id_token_minutes`, `logout_urls`, `mfa_configuration`, `password_minimum_length`, `project`, `refresh_token_hours`, `resource_server_identifier`, `scopes`, `tags`

**既定値が null の入力**　`certificate_parameter_name`

**出力**　`authentication`, `rest_core`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[context.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/api/context.tf)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/api/main.tf)|`api_gateway_rest`|[api_gateway_rest](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/api_gateway_rest)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/api/main.tf)|`cognito_auth`|[cognito_auth](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cognito_auth)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/api/tests)

## 他の構成から受け取る情報

[依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/dependencies.json) の宣言を受取側ごとに掲載。条件欄の「—」は required_when の指定なし。

|ID|提供元 → 受取先|契約|条件|不足時|
|---|---|---|---|---|
|E019|kms:base → api:base|key-ref|cmk_api_base|BLOCK|
|E020|access:base → api:base|identity-ref|access_api_base|BLOCK|
|E048|api:base → api:backend-ready|api-ref|—|BLOCK|
|E049|security-baseline:certificate-ready → api:backend-ready|certificate-ref|backend_mtls|BLOCK|
|E050|platform:base → api:backend-ready|platform-ref|api_eks_backend|BLOCK|
|E051|serverless-api:base → api:backend-ready|explicit-serverless-ref|api_explicit_serverless_dependency|BLOCK|
|E076|tfstate:bootstrap → api:base|backend-ref|s3_api|BLOCK|

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[api_gateway_rest](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/api_gateway_rest)|`aws_api_gateway_authorizer`, `aws_api_gateway_rest_api`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/api_gateway_rest/tests)|
|[api_gateway_rest/private_integration](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/api_gateway_rest/private_integration)（未使用の子 Module）|`aws_api_gateway_base_path_mapping`, `aws_api_gateway_domain_name`, `aws_api_gateway_integration`, `aws_api_gateway_method`, `aws_apigatewayv2_vpc_link`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/api_gateway_rest/private_integration/tests)|
|[api_gateway_rest_private](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/api_gateway_rest_private)|`aws_api_gateway_authorizer`, `aws_api_gateway_base_path_mapping`, `aws_api_gateway_deployment`, `aws_api_gateway_domain_name`, `aws_api_gateway_integration`, `aws_api_gateway_method`, `aws_api_gateway_method_settings`, `aws_api_gateway_resource`, `aws_api_gateway_stage`, `aws_apigatewayv2_vpc_link`, `aws_cloudwatch_log_group`, `aws_lambda_permission`, `aws_wafv2_web_acl_association`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/api_gateway_rest_private/tests)|
|[cognito_auth](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cognito_auth)|`aws_cognito_managed_login_branding`, `aws_cognito_resource_server`, `aws_cognito_risk_configuration`, `aws_cognito_user_pool`, `aws_cognito_user_pool_client`, `aws_cognito_user_pool_domain`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cognito_auth/tests)|

`api_gateway_rest/private_integration` はどの Root と Module からも呼ばれず、試験定義だけがある。機能索引の件数には含めない。PROD の API が使うプライベート接続は `api_gateway_rest_private` が担当する。
