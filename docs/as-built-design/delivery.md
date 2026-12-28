# コンテナレジストリ・成果物と配信

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

ECR と Artifactory の保管設定を、配信承認を照合する処理から分離する。リリースのダイジェスト、署名、検査結果と現在の観測値を照合する。PROD への昇格は閉鎖中で、候補の処理だけでは配備されない。

## 関連する実装と仕様

- [docs/approved-delivery.md](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/docs/approved-delivery.md)
- [docs/release-contracts.md](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/docs/release-contracts.md)
- [cicd/promotion](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/cicd/promotion)
- [cicd/github-actions](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/cicd/github-actions)
- [scripts/supply-chain](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/scripts/supply-chain)
- [kubernetes/image-manifests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/kubernetes/image-manifests)

## PROD · [artifactory](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/artifactory)

**入力変数**　`artifactory_oidc`, `artifactory_repositories`, `artifactory_url`, `project`, `selection_receipt_candidate`, `technology_selection_reference`, `w1_consumer_scope`

**既定値が null の入力**　`artifactory_oidc`, `artifactory_repositories`, `selection_receipt_candidate`, `technology_selection_reference`, `w1_consumer_scope`

**出力**　`artifactory_oidc_candidate`, `artifactory_repositories_candidate`, `effective_selection_candidate`, `w1_selection_boundary_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/artifactory/main.tf)|`artifactory_repositories`|[artifactory_repositories](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/artifactory_repositories)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/artifactory/main.tf)|`jfrog_platform_oidc`|[jfrog_platform_oidc](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/jfrog_platform_oidc)|
|[technology-selection-input.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/artifactory/technology-selection-input.tf)|`selection_binding`|[technology_selection_binding](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection_binding) → [構成選択と環境境界](foundation.md)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/artifactory/tests)

## PROD · [registry](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/registry)

**入力変数**　`aws_account_id`, `delivery`, `force_delete`, `new_purposes`, `project`, `registry_key_ref`, `reviewed_image_manifest`, `role_boundaries`, `selection_receipt_candidate`, `tags`, `technology_selection_reference`, `w1_consumer_scope`

**既定値が null の入力**　`delivery`, `registry_key_ref`, `reviewed_image_manifest`, `role_boundaries`, `selection_receipt_candidate`, `technology_selection_reference`, `w1_consumer_scope`

**出力**　`artifact_reference_candidate`, `candidate_image_identity`, `delivery`, `effective_selection_candidate`, `registry`, `w1_selection_boundary_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[context.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/registry/context.tf)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[delivery.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/registry/delivery.tf)|`delivery`|[delivery_pipeline](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/delivery_pipeline)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/registry/main.tf)|`repositories`|[ecr_repository](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ecr_repository)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/registry/main.tf)|`new_repositories`|[ecr_repository](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ecr_repository)|
|[technology-selection-input.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/registry/technology-selection-input.tf)|`selection_binding`|[technology_selection_binding](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection_binding) → [構成選択と環境境界](foundation.md)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/registry/tests)

## DEV · [registry](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/registry)

**入力変数**　`aws_account_id`, `force_delete`, `new_purposes`, `project`, `reviewed_image_manifest`, `tags`

**既定値が null の入力**　`reviewed_image_manifest`

**出力**　`candidate_image_identity`, `registry`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[context.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/registry/context.tf)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/registry/main.tf)|`repositories`|[ecr_repository](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ecr_repository)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/registry/tests)

## 他の構成から受け取る情報

[依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/dependencies.json) の宣言を受取側ごとに掲載。条件欄の「—」は required_when の指定なし。

|ID|提供元 → 受取先|契約|条件|不足時|
|---|---|---|---|---|
|E023|kms:base → registry:base|key-ref|cmk_registry_base|BLOCK|
|E024|access:base → registry:base|identity-ref|access_registry_base|BLOCK|
|E078|tfstate:bootstrap → registry:base|backend-ref|s3_registry|BLOCK|

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[artifactory_repositories](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/artifactory_repositories)|`artifactory_local_docker_v2_repository`, `artifactory_remote_docker_repository`, `artifactory_virtual_docker_repository`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/artifactory_repositories/tests)|
|[delivery_pipeline](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/delivery_pipeline)|`aws_cloudwatch_event_rule`, `aws_cloudwatch_event_target`, `aws_cloudwatch_log_group`, `aws_codebuild_project`, `aws_eks_access_entry`, `aws_eks_access_policy_association`, `aws_iam_openid_connect_provider`, `aws_iam_role`, `aws_iam_role_policy`, `aws_security_group`, `aws_vpc_security_group_egress_rule`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/delivery_pipeline/tests)|
|[ecr_repository](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ecr_repository)|`aws_ecr_repository`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ecr_repository/tests)|
|[jfrog_platform_oidc](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/jfrog_platform_oidc)|`platform_group`, `platform_oidc_configuration`, `platform_oidc_identity_mapping`, `platform_permission`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/jfrog_platform_oidc/tests)|
