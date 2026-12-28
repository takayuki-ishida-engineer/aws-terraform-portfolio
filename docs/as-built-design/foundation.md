# 構成選択と環境境界

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

環境・リージョン・アカウントを受け渡す context と、機能別の選択を分離する。PROD の technology-selection は選択候補を出力し、利用側が binding で照合する。候補を選んだだけではリソースは作成されない。PROD の Node 間通信は、確定した選択から開くポートを決める（[EKS のページ](eks.md#node-間と-control-plane-からの通信)）。

## 関連する実装と仕様

- [infra/catalog/capabilities.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/capabilities.json)
- [infra/catalog/interfaces/contracts.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/interfaces/contracts.json)
- [infra/catalog/profiles](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/profiles)
- [infra/catalog/external_prerequisites.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/external_prerequisites.json)
- [cicd/contracts/profile_rules.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/cicd/contracts/profile_rules.py)

## PROD · [technology-selection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/technology-selection)

**入力変数**　`ai_search`, `apm`, `artifact_registry`, `bmc_helix`, `event_streaming`, `gitops`, `kustomize`, `log_analytics`, `metrics_storage`, `opentelemetry_adot`, `pagerduty`, `prometheus_collector`, `relational_database`, `secrets_management`, `selection_scope`, `siem`, `solarwinds_observability`, `sonarqube`, `trivy`, `vault_dynamic_credentials`, `visualization`

**既定値が null の入力**　`ai_search`, `apm`, `artifact_registry`, `event_streaming`, `gitops`, `log_analytics`, `metrics_storage`, `relational_database`, `secrets_management`, `selection_scope`, `siem`, `visualization`

**出力**　`activation`, `addon_candidates`, `deviations_from_environment_default`, `or_implementation`, `reference_only_selections`, `root_bindings`, `selection_projection_candidate`, `selection_reference_candidate`, `technology_selection_reference`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/technology-selection/main.tf)|`technology_selection`|[technology_selection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/technology-selection/tests)

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context)|—|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context/tests)|
|[technology_selection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection)|—|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection/tests)|
|[technology_selection_binding](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection_binding)|—|[technology_selection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection)|—|
