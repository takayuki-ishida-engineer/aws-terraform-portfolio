# EKS・ノード・アドオンと GitOps

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

クラスタとプライベート入口を基盤側に置き、ノード、アドオン、ワークロード権限を別 Root から結ぶ。Argo CD に広い管理権限が付くため、保護対象の名前空間や CRD の変更を Admission で制限し、ポリシーの読戻しを導入条件とする。Node をまたぐ Pod の通信は、PROD の platform Root が技術選択に応じて開く。

## 関連する実装と仕様

- [docs/cluster-protection.md](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/docs/cluster-protection.md)
- [infra/catalog/cluster-access.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/cluster-access.json)
- [kubernetes/platform-bootstrap/admission/render_admission.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/kubernetes/platform-bootstrap/admission/render_admission.py)
- [kubernetes/gitops](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/kubernetes/gitops)
- [kubernetes/addons](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/kubernetes/addons)
- [kubernetes/platform-storage](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/kubernetes/platform-storage)
- [kubernetes/tools](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/kubernetes/tools)

## PROD · [platform](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform)

**入力変数**　`active_workload_az`, `addon_versions`, `address_plan`, `api_client_cidrs`, `aws_account_id`, `bootstrap_admin_role_arn`, `cluster_kms_key_arn`, `cluster_log_kms_key_arn`, `cluster_subnet_keys`, `database_egress_reference`, `deletion_protection`, `gateway_target_port`, `ingress_additional_subnet_keys`, `ingress_subnet_key`, `kubernetes_version`, `namespace_access`, `network_policy_enforcement`, `network_reference`, `node_group`, `node_https_egress_cidrs`, `node_https_egress_prefix_list_ids`, `node_prefix_list_reference`, `pod_addressing`, `project`, `role_boundaries`, `search_egress_reference`, `security_profile`, `selection_receipt_candidate`, `service_ipv4_cidr`, `streaming_egress_reference`, `tags`, `technology_selection_reference`, `w1_consumer_scope`, `warehouse_egress_reference`, `workload_flow_reference`

**既定値が null の入力**　`address_plan`, `cluster_kms_key_arn`, `cluster_log_kms_key_arn`, `database_egress_reference`, `network_policy_enforcement`, `node_prefix_list_reference`, `pod_addressing`, `role_boundaries`, `search_egress_reference`, `selection_receipt_candidate`, `streaming_egress_reference`, `technology_selection_reference`, `w1_consumer_scope`, `warehouse_egress_reference`, `workload_flow_reference`

**出力**　`compute_reference_candidate`, `controller_identity`, `database_egress_candidate`, `effective_selection_candidate`, `node_prefix_list_state`, `platform`, `private_ingress`, `search_egress_candidate`, `w1_selection_boundary_candidate`, `warehouse_egress_candidate`

**直接定義するリソース型**　`aws_vpc_security_group_egress_rule`, `aws_vpc_security_group_ingress_rule`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[address-plan.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform/address-plan.tf)|`address_plan`|[address_plan](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/address_plan) → [VPC・名前解決・通信制御](network.md)|
|[context.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform/context.tf)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[ingress.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform/ingress.tf)|`private_ingress`|[private_ingress](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/private_ingress)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform/main.tf)|`eks_platform`|[eks_platform](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eks_platform)|
|[technology-selection-input.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform/technology-selection-input.tf)|`selection_binding`|[technology_selection_binding](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection_binding) → [構成選択と環境境界](foundation.md)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform/tests)

## PROD · [platform-addons](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons)

**入力変数**　`address_plan`, `cluster_delivery`, `compute_key_ref`, `compute_network_reference`, `compute_reference`, `configuration`, `dbt_execution_candidate`, `dbt_irsa_readback_json`, `dbt_warehouse_reference`, `eck_workload_identity`, `eks_cluster_addons`, `karpenter_controller`, `operator_inputs`, `platform_addon_identities`, `role_boundaries`, `scope`, `selection_receipt_candidate`, `technology_selection_reference`, `vault_aws_dependencies`, `vendor_credential_route_context`, `vendor_secret_sync_identity`, `w1_consumer_scope`, `workload_identity`, `workload_pki_reference`, `zonal_node_groups`

**既定値が null の入力**　`address_plan`, `cluster_delivery`, `compute_key_ref`, `compute_network_reference`, `compute_reference`, `configuration`, `dbt_execution_candidate`, `dbt_irsa_readback_json`, `dbt_warehouse_reference`, `eck_workload_identity`, `eks_cluster_addons`, `karpenter_controller`, `operator_inputs`, `platform_addon_identities`, `role_boundaries`, `selection_receipt_candidate`, `technology_selection_reference`, `vault_aws_dependencies`, `vendor_credential_route_context`, `vendor_secret_sync_identity`, `w1_consumer_scope`, `workload_identity`, `workload_pki_reference`, `zonal_node_groups`

**出力**　`candidate_dbt_execution`, `candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `cluster_delivery_candidate`, `eck_workload_identity_candidate`, `effective_selection_candidate`, `eks_cluster_addons_candidate`, `karpenter_controller_candidate`, `platform_addon_identities_candidate`, `vault_aws_dependencies_candidate`, `vendor_secret_sync_identity_candidate`, `w1_selection_boundary_candidate`, `workload_identity_candidate`, `workload_pki_issuer_candidate`, `zonal_node_groups_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[address-plan.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/address-plan.tf)|`address_plan`|[address_plan](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/address_plan) → [VPC・名前解決・通信制御](network.md)|
|[cluster-delivery.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/cluster-delivery.tf)|`argocd_delivery`|[argocd_delivery](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/argocd_delivery)|
|[cluster-delivery.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/cluster-delivery.tf)|`cluster_access_entries`|[cluster_access_entries](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cluster_access_entries)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/main.tf.json)|`composition`|[platform-addons](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/platform-addons)|
|[preimpl-addon-identities.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/preimpl-addon-identities.tf)|`platform_addon_identities`|[platform_addon_identities](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/platform_addon_identities)|
|[preimpl-eks-addons.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/preimpl-eks-addons.tf)|`eks_cluster_addons`|[eks_cluster_addons](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eks_cluster_addons)|
|[preimpl-eks-addons.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/preimpl-eks-addons.tf)|`zonal_node_groups`|[eks_zonal_node_groups](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eks_zonal_node_groups)|
|[preimpl-identities.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/preimpl-identities.tf)|`karpenter_controller`|[karpenter_controller](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/karpenter_controller)|
|[preimpl-identities.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/preimpl-identities.tf)|`vault_aws_dependencies`|[vault_aws_dependencies](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vault_aws_dependencies)|
|[preimpl-identities.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/preimpl-identities.tf)|`workload_identity`|[workload_identity](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/workload_identity)|
|[preimpl-identities.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/preimpl-identities.tf)|`vendor_secret_sync_identity`|[workload_identity](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/workload_identity)|
|[preimpl-identities.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/preimpl-identities.tf)|`eck_workload_identity`|[eck_workload_identity](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eck_workload_identity)|
|[technology-selection-input.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/technology-selection-input.tf)|`selection_binding`|[technology_selection_binding](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection_binding) → [構成選択と環境境界](foundation.md)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform-addons/tests)

## Stack · [platform-addons](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/platform-addons)

**入力変数**　`configuration`, `scope`

**既定値が null の入力**　`configuration`

**出力**　`candidate_resources`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/platform-addons/main.tf.json)|`karpenter_prereqs`|[karpenter_prereqs](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/karpenter_prereqs)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/platform-addons/main.tf.json)|`argocd_capability`|[argocd_capability](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/argocd_capability)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/platform-addons/tests)

## DEV · [platform](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/platform)

**入力変数**　`active_workload_az`, `addon_versions`, `api_client_cidrs`, `aws_account_id`, `bootstrap_admin_role_arn`, `cluster_kms_key_arn`, `cluster_subnet_keys`, `deletion_protection`, `gateway_target_port`, `ingress_subnet_key`, `kubernetes_version`, `namespace_access`, `network_reference`, `node_group`, `node_https_egress_cidrs`, `node_https_egress_prefix_list_ids`, `project`, `service_ipv4_cidr`, `tags`

**既定値が null の入力**　`cluster_kms_key_arn`

**出力**　`controller_identity`, `platform`, `private_ingress`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[context.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/platform/context.tf)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[ingress.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/platform/ingress.tf)|`private_ingress`|[private_ingress](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/private_ingress)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/platform/main.tf)|`eks_platform`|[eks_platform](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eks_platform)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/platform/tests)

## DEV · [platform-addons](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/platform-addons)

**入力変数**　`configuration`, `dbt_execution_candidate`, `dbt_irsa_readback_json`, `operator_inputs`, `scope`

**既定値が null の入力**　`configuration`, `dbt_execution_candidate`, `dbt_irsa_readback_json`, `operator_inputs`

**出力**　`candidate_dbt_execution`, `candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/platform-addons/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/platform-addons/main.tf.json)|`composition`|[platform-addons](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/stacks/platform-addons)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/platform-addons/tests)

## Node 間と Control Plane からの通信

PROD の [workload-flows.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform/workload-flows.tf) が、独自の Node 用 Security Group に送信と受信の規則を対で加える。規則は TCP の単一ポートで、相手は Security Group で指定する。CIDR や全ポートの許可は使わない。

|経路|規則|ポート|開く条件（技術選択）|
|---|---|---:|---|
|Control Plane → Node|`admission`|8443|常時|
|Control Plane → Node|`metrics_api`|10251|常時|
|Node → Node|`application`|8080|常時|
|Node → Node|`kubelet`|10250|常時|
|Node → Node|`app_metrics`|15020|Prometheus|
|Node → Node|`dns_metrics`|9153|Prometheus、SolarWinds|
|Node → Node|`prometheus`|9090|Prometheus、自己管理の Grafana、自己管理の Kafka、Flux CD|
|Node → Node|`alertmanager`|9093|Prometheus、自己管理の Kafka|
|Node → Node|`grafana`|3000|自己管理の Grafana|
|Node → Node|`telemetry`|4318|Datadog、New Relic、AppDynamics、Splunk Observability、Sumo Logic|
|Node → Node|`cluster_agent`|5005|Datadog|
|Node → Node|`vault_api`|8200|Vault|
|Node → Node|`vault_raft`|8201|Vault|
|Node → Node|`kafka_replication`|9091|自己管理の Kafka|
|Node → Node|`kafka_agent`|8443|自己管理の Kafka|
|Node → Node|`kafka_connect`|8083|自己管理の Kafka|
|Node → Node|`elastic_http`|9200|Elastic Stack、Elasticsearch、Elastic Security|
|Node → Node|`elastic_transport`|9300|Elastic Stack、Elasticsearch、Elastic Security|
|Node → Node|`kibana`|5601|Elastic Stack、Elasticsearch、Elastic Security|
|Node → Node|`fleet`|8220|Elastic Security|

「常時」は `workload_flow_reference` を設定した場合を指す。初期値は null で、承認前は null 以外の値を拒否するため、現状の計画では規則を作成しない。設定時は、環境・アカウント・リージョン・VPC の一致と技術選択の確定を求める。利用者がポートを指定する入力はない。

Datadog の Operator は Cluster Agent を必ず作成する。各 Node の Agent が別の Node にある Cluster Agent へ接続するため、`cluster_agent` を Datadog の選択時だけ開く。これは是正 R3b で追加する行で、このページの固定リンク（07b715ce）が指す版には含まれない。

Dynatrace と Application Signals には規則を加えない。Dynatrace の計測モジュールは VPC の外へ送信し、Application Signals の収集エージェントは同じ Node で応答する。

**DEV の既知の制約**　この通信規則は PROD だけに設けた。DEV の platform Root には同じ規則がなく、表の通信は別の Node にある Pod へ届かない場合がある。DEV では対象機能の動作を前提にしない。

## 他の構成から受け取る情報

[依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/dependencies.json) の宣言を受取側ごとに掲載。条件欄の「—」は required_when の指定なし。

|ID|提供元 → 受取先|契約|条件|不足時|
|---|---|---|---|---|
|E009|network:ready → platform:base|network-v1|—|BLOCK|
|E017|kms:base → platform:base|key-ref|cmk_platform_base|BLOCK|
|E018|access:base → platform:base|identity-ref|access_platform_base|BLOCK|
|E043|kms:base → platform-addons:prerequisites|key-ref|cmk_platform_addons_prerequisites|BLOCK|
|E044|access:base → platform-addons:prerequisites|identity-ref|access_platform_addons_prerequisites|BLOCK|
|E055|platform:base → platform-addons:prerequisites|platform-ref|—|BLOCK|
|E056|registry:base → platform-addons:prerequisites|artifact-ref|addons_private_artifacts|BLOCK|
|E057|platform-addons:prerequisites → platform-addons:protected-bootstrap|bootstrap-input|—|BLOCK|
|E058|platform-addons:protected-bootstrap → platform-addons:argo-ready|protected-bootstrap-evidence|—|BLOCK|
|E059|platform-addons:protected-bootstrap → platform-addons:workloads|bootstrap-readiness|—|BLOCK|
|E060|platform-addons:argo-ready → platform-addons:workloads|argo-readiness|managed_argo|BLOCK|
|E075|tfstate:bootstrap → platform:base|backend-ref|s3_platform|BLOCK|
|E091|tfstate:bootstrap → platform-addons:prerequisites|backend-ref|s3_platform_addons|BLOCK|

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[argocd_capability](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/argocd_capability)|`aws_eks_access_policy_association`, `aws_eks_capability`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/argocd_capability/tests)|
|[argocd_delivery](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/argocd_delivery)|`aws_eks_access_policy_association`, `aws_eks_capability`, `aws_iam_role`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/argocd_delivery/tests)|
|[cluster_access_entries](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cluster_access_entries)|`aws_eks_access_entry`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cluster_access_entries/tests)|
|[eck_workload_identity](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eck_workload_identity)|`aws_eks_pod_identity_association`, `aws_iam_role`, `aws_iam_role_policy`|—|—|
|[eks_cluster_addons](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eks_cluster_addons)|`aws_eks_addon`, `aws_iam_role`, `aws_iam_role_policy`, `aws_iam_role_policy_attachment`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eks_cluster_addons/tests)|
|[eks_platform](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eks_platform)|`aws_cloudwatch_log_group`, `aws_eks_access_entry`, `aws_eks_access_policy_association`, `aws_eks_addon`, `aws_eks_cluster`, `aws_eks_node_group`, `aws_iam_openid_connect_provider`, `aws_iam_role`, `aws_iam_role_policy`, `aws_iam_role_policy_attachment`, `aws_launch_template`, `aws_security_group`, `aws_vpc_security_group_egress_rule`, `aws_vpc_security_group_ingress_rule`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eks_platform/tests)|
|[eks_zonal_node_groups](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eks_zonal_node_groups)|`aws_eks_node_group`, `aws_launch_template`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/eks_zonal_node_groups/tests)|
|[karpenter_controller](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/karpenter_controller)|`aws_cloudwatch_event_rule`, `aws_cloudwatch_event_target`, `aws_eks_pod_identity_association`, `aws_iam_instance_profile`, `aws_iam_policy`, `aws_iam_role`, `aws_iam_role_policy_attachment`, `aws_sqs_queue`, `aws_sqs_queue_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/karpenter_controller/tests)|
|[karpenter_prereqs](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/karpenter_prereqs)|`aws_iam_instance_profile`, `aws_iam_role`, `aws_sqs_queue`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/karpenter_prereqs/tests)|
|[platform_addon_identities](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/platform_addon_identities)|`aws_eks_pod_identity_association`, `aws_iam_role`, `aws_iam_role_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/platform_addon_identities/tests)|
|[private_ingress](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/private_ingress)|`aws_iam_role`, `aws_iam_role_policy`, `aws_lb`, `aws_lb_listener`, `aws_lb_target_group`, `aws_security_group`, `aws_vpc_security_group_egress_rule`, `aws_vpc_security_group_ingress_rule`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/private_ingress/tests)|
|[vault_aws_dependencies](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vault_aws_dependencies)|`aws_eks_pod_identity_association`, `aws_iam_role`, `aws_iam_role_policy`, `aws_kms_alias`, `aws_kms_key`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vault_aws_dependencies/tests)|
|[workload_identity](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/workload_identity)|`aws_eks_pod_identity_association`, `aws_iam_role`, `aws_iam_role_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/workload_identity/tests)|
