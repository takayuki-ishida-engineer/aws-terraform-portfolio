# VPC・名前解決・通信制御

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

通信元と宛先ごとに VPC 内、Interface Endpoint、Gateway Endpoint、検査付き外向き経路を区別する。検査付き経路では同一 AZ の Firewall Endpoint と NAT を経由し、DNS と TLS サーバー名を制限する。下表は許可設計であり、疎通実績は未確認。

下表の通信のうち、別の Node に届き得るものには、送信と受信の Security Group 規則を対で結び付け、規則が不要なものには理由を記録する。対応する規則も理由もない行、ポートが規則と違う行、片方向だけの行は契約試験が拒否する。技術選択による条件と DEV の制約は [EKS のページ](eks.md#node-間と-control-plane-からの通信)に記載した。

## 関連する実装と仕様

- [infra/catalog/network-flows.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/network-flows.json)
- [infra/catalog/address-budget.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/address-budget.json)
- [cicd/contracts/network_flows.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/cicd/contracts/network_flows.py)
- [cicd/contracts/address_budget.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/cicd/contracts/address_budget.py)
- [infra/services/prod/ca-central-1/platform/workload-flows.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/platform/workload-flows.tf)

## 通信経路

|ID|送信元 → 宛先|ポート・プロトコル|経路|認証|
|---|---|---|---|---|
|FL-EKS-01|eks-node → eks-control-plane|443 / tcp|vpc-local|IAM and Kubernetes RBAC|
|FL-EKS-02|eks-control-plane → eks-node|kubelet and reviewed webhooks / tcp|vpc-local|cluster CA|
|FL-EKS-03|operator-access → eks-control-plane|443 / tcp|vpc-local|IAM and Kubernetes RBAC|
|FL-DNS-01|eks-node → vpc-resolver|53 / tcp,udp|vpc-local|none, filtered by the DNS firewall|
|FL-DNS-02|eks-pod → cluster-dns|53 / tcp,udp|vpc-local|none|
|FL-AWS-01|eks-node → aws-apis|443 / tcp|interface-endpoint|IAM role of the node or Pod|
|FL-AWS-02|eks-node → amazon-s3|443 / tcp|gateway-endpoint|IAM, ECR layers without principal|
|FL-AWS-03|vpc-client-dev → aws-apis|443 / tcp|interface-endpoint|IAM|
|FL-ING-01|api-gateway-vpc-link → internal-nlb|443 / tcp|vpc-local|TLS with the backend client certificate|
|FL-ING-02|internal-nlb → istio-ingress-gateway|backend_target_port 8443 / tcp|vpc-local|TLS passthrough to the gateway|
|FL-ING-03|istio-ingress-gateway → sample-api|8080 / tcp|vpc-local|mesh mTLS and AuthorizationPolicy principal|
|FL-ING-04|namespace-default → none| / |vpc-local|default deny in both directions|
|FL-MESH-01|eks-control-plane → aws-load-balancer-controller|9443 / tcp|vpc-local|webhook CA bundle|
|FL-MESH-02|eks-control-plane → istiod|15017 / tcp|vpc-local|webhook CA bundle|
|FL-MESH-03|mesh-proxy → istiod|15012 / tcp|vpc-local|mesh certificate request with a bound token|
|FL-DB-01|eks-pod-with-database-role → postgres|5432 / tcp|vpc-local|IAM database token or Vault credential over TLS|
|FL-DATA-01|eks-pod-with-streaming-role → msk|9098 / tcp|vpc-local|IAM over TLS|
|FL-DATA-02|dbt-pod-or-mwaa → redshift|5439 / tcp|vpc-local|temporary IAM credential over TLS|
|FL-DATA-03|redshift → amazon-s3-and-aws-apis|443 / tcp|gateway-endpoint|COPY role|
|FL-DATA-04|emr-serverless → opensearch|443 / tcp|vpc-local|SigV4 with the writer role|
|FL-DATA-05|eks-pod-with-search-role → opensearch|443 / tcp|vpc-local|SigV4 with the reader role|
|FL-DATA-06|mwaa-and-emr → amazon-s3|443 / tcp|gateway-endpoint|execution role|
|FL-DATA-07|mwaa-and-emr → aws-apis|443 / tcp|interface-endpoint|execution role|
|FL-DATA-08|mwaa → mwaa|443 and 5432 inside the environment / tcp|vpc-local|service managed|
|FL-DATA-09|mwaa → eks-control-plane|443 / tcp|vpc-local|IAM and Kubernetes RBAC (group portfolio:mwaa-dbt)|
|FL-OPS-01|access-host → aws-apis|443 / tcp|interface-endpoint|instance role, IMDSv2|
|FL-CICD-01|codebuild → aws-apis|443 / tcp|interface-endpoint|project role|
|FL-OUT-01|codebuild → reviewed-registries|443 / tcp|inspected-egress|digest pins|
|FL-OUT-02|event-forwarder → selected-vendor|443 / tcp|inspected-egress|vendor key from Secrets Manager|
|FL-OUT-03|telemetry-collector → selected-vendor|443 / tcp|inspected-egress|vendor key from the credential delivery|
|FL-OBS-01|prometheus → sample-api|15020 / tcp|vpc-local|namespace selector|
|FL-OBS-02|k8s-events-collector → kubernetes-api-and-cloudwatch-logs|443 / tcp|vpc-local|service account token and Pod Identity|
|FL-OBS-03|grafana → prometheus-aws-endpoints-and-operator-sign-in|443,9090 / tcp|inspected-egress|Pod Identity and OAuth with PKCE|
|FL-EKS-04|eks-control-plane → metrics-server|10251 / tcp|vpc-local|API service CA bundle|
|FL-EKS-05|metrics-server-and-prometheus → kubelet|10250 / tcp|vpc-local|service account token and kubelet certificate|
|FL-EKS-06|eks-control-plane → policy-controller-and-dynatrace-webhook|8443 / tcp|vpc-local|webhook CA bundle|
|FL-EKS-07|eks-control-plane → webhooks-of-elastic-and-cloudwatch-operators|9443 / tcp|vpc-local|webhook CA bundle|
|FL-OBS-04|prometheus → kube-state-metrics-prometheus-operator-and-config-reloader|8080,10250 / tcp|vpc-local|cluster network, read only metrics|
|FL-OBS-05|prometheus → cluster-dns|9153 / tcp|vpc-local|cluster network, read only metrics|
|FL-OBS-06|prometheus → alertmanager|9093 / tcp|vpc-local|cluster network|
|FL-OBS-07|istio-ingress-gateway → grafana|3000 / tcp|vpc-local|OAuth with PKCE at Grafana|
|FL-OBS-08|sample-api → telemetry-exporter|4318 / tcp|vpc-local|namespace and Pod selector|
|FL-OBS-09|sample-api → cloudwatch-agent|2000,4316 / tcp|vpc-local|namespace and Pod selector|
|FL-OBS-10|sample-api-code-module → dynatrace-tenant|443 / tcp|inspected-egress|tenant token from the credential delivery|
|FL-OBS-11|solarwinds-metrics-collector → kube-state-metrics-and-cluster-dns|8080,9153 / tcp|vpc-local|cluster network, read only metrics|
|FL-OBS-12|datadog-node-agent → datadog-cluster-agent|5005 / tcp|vpc-local|cluster agent token over TLS|
|FL-SUMO-01|sumo-logic-log-collector → sumo-logic-log-metadata|4318 / tcp|vpc-local|cluster network|
|FL-ELASTIC-01|elastic-operator-kibana-and-elastic-agents → elasticsearch|9200 / tcp|vpc-local|TLS with the private CA and Elasticsearch users|
|FL-ELASTIC-02|elasticsearch → elasticsearch|9300 / tcp|vpc-local|mutual TLS of the transport layer|
|FL-ELASTIC-03|elastic-operator-and-fleet-server → kibana|5601 / tcp|vpc-local|TLS with the private CA and Elasticsearch users|
|FL-ELASTIC-04|elastic-agent → fleet-server|8220 / tcp|vpc-local|TLS with the private CA and an enrollment token|
|FL-FLUX-01|flux-controllers → source-and-notification-controller|9090 / tcp|vpc-local|NetworkPolicy of the chart, same namespace only|
|FL-VAULT-01|vault-secrets-operator-and-snapshot-job → vault|8200 / tcp|vpc-local|TLS with the private CA and Kubernetes auth|
|FL-VAULT-02|vault → vault|8200,8201 / tcp|vpc-local|TLS with the private CA, Raft cluster certificate|
|FL-KAFKA-01|kafka-client → kafka-broker|9093 / tcp|vpc-local|mutual TLS and Kafka ACL|
|FL-KAFKA-02|kafka-broker-and-operators → kafka-broker|9090,9091 / tcp|vpc-local|mutual TLS with the cluster CA|
|FL-KAFKA-03|strimzi-cluster-operator → kafka-agent-and-kafka-connect|8083,8443 / tcp|vpc-local|mutual TLS at the agent, NetworkPolicy at Kafka Connect|

FL-OBS-12 は是正 R3b で追加する行で、このページの固定リンク（07b715ce）が指す版には含まれない。

## PROD · [network](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network)

**入力変数**　`active_workload_az`, `aws_account_id`, `database_tier`, `dynamodb_gateway_endpoint`, `gateway_endpoints`, `inspection`, `inspection_binding`, `interface_endpoints`, `nat`, `private_subnets`, `project`, `public_subnets`, `selection_receipt_candidate`, `subnet_capacity_plan`, `tags`, `technology_selection_reference`, `vpc_cidr`, `w1_consumer_scope`, `w2_firewall_observation`, `warehouse_tier`

**既定値が null の入力**　`database_tier`, `dynamodb_gateway_endpoint`, `inspection_binding`, `interface_endpoints`, `selection_receipt_candidate`, `subnet_capacity_plan`, `technology_selection_reference`, `w1_consumer_scope`, `w2_firewall_observation`, `warehouse_tier`

**出力**　`effective_selection_candidate`, `network`, `network_data_tier`, `network_endpoint_connection_candidate`, `network_inspection`, `network_inspection_candidate`, `network_subnet_capacity_candidate`, `network_v2`, `prod_inspection_binding_candidate`, `prod_link_placement_candidate`, `w1_selection_boundary_candidate`, `w2_network_base_for_protection`, `w2_protected_routes_review_projection`, `warehouse_s3_association_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[context.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network/context.tf)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[data-tier.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network/data-tier.tf)|`vpc_database_tier`|[vpc_database_tier](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vpc_database_tier)|
|[data-tier.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network/data-tier.tf)|`vpc_warehouse_tier`|[vpc_database_tier](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vpc_database_tier)|
|[data-tier.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network/data-tier.tf)|`dynamodb_gateway_endpoint`|[dynamodb_gateway_endpoint](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dynamodb_gateway_endpoint)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network/main.tf)|`network`|[vpc](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vpc)|
|[technology-selection-input.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network/technology-selection-input.tf)|`selection_binding`|[technology_selection_binding](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection_binding) → [構成選択と環境境界](foundation.md)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network/tests)

## PROD · [network-protection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network-protection)

**入力変数**　`configuration`, `egress_protection`, `network_firewall_policy`, `network_firewall_rule_group`, `operator_inputs`, `saas_egress_contract`, `scope`, `selection_receipt_candidate`, `technology_selection_reference`, `w1_consumer_scope`

**既定値が null の入力**　`configuration`, `egress_protection`, `network_firewall_policy`, `network_firewall_rule_group`, `operator_inputs`, `saas_egress_contract`, `selection_receipt_candidate`, `technology_selection_reference`, `w1_consumer_scope`

**出力**　`candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `effective_selection_candidate`, `egress_allowlist_reference_candidate`, `egress_protection_candidate`, `network_firewall_policy_candidate`, `network_firewall_rule_group_candidate`, `saas_egress_candidate`, `w1_selection_boundary_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[egress-protection.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network-protection/egress-protection.tf)|`network_firewall_deployment`|[network_firewall_deployment](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/network_firewall_deployment)|
|[egress-protection.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network-protection/egress-protection.tf)|`dns_firewall_policy`|[dns_firewall_policy](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dns_firewall_policy)|
|[egress-protection.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network-protection/egress-protection.tf)|`vpc_traffic_logs`|[vpc_traffic_logs](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vpc_traffic_logs)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network-protection/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network-protection/main.tf.json)|`dns_firewall`|[dns_firewall](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dns_firewall)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network-protection/main.tf.json)|`network_firewall`|[network_firewall](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/network_firewall)|
|[network-firewall-rule-group.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network-protection/network-firewall-rule-group.tf)|`network_firewall_rule_group`|[network_firewall_rule_group](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/network_firewall_rule_group)|
|[network-firewall-rule-group.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network-protection/network-firewall-rule-group.tf)|`network_firewall_policy`|[network_firewall_policy](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/network_firewall_policy)|
|[technology-selection-input.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network-protection/technology-selection-input.tf)|`selection_binding`|[technology_selection_binding](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/technology_selection_binding) → [構成選択と環境境界](foundation.md)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/network-protection/tests)

## DEV · [network](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/network)

**入力変数**　`active_workload_az`, `aws_account_id`, `gateway_endpoints`, `interface_endpoints`, `nat`, `private_subnets`, `project`, `public_subnets`, `tags`, `vpc_cidr`

**既定値が null の入力**　`interface_endpoints`

**出力**　`network`, `network_v2`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[context.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/network/context.tf)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/network/main.tf)|`network`|[vpc](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vpc)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/network/tests)

## DEV · [network-protection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/network-protection)

**入力変数**　`configuration`, `operator_inputs`, `scope`

**既定値が null の入力**　`configuration`, `operator_inputs`

**出力**　`candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/network-protection/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/network-protection/main.tf.json)|`dns_firewall`|[dns_firewall](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dns_firewall)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/network-protection/main.tf.json)|`network_firewall`|[network_firewall](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/network_firewall)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/network-protection/tests)

## 他の構成から受け取る情報

[依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/dependencies.json) の宣言を受取側ごとに掲載。条件欄の「—」は required_when の指定なし。

|ID|提供元 → 受取先|契約|条件|不足時|
|---|---|---|---|---|
|E001|network:base → network-protection:dns|network-v2|—|BLOCK|
|E002|network:base → network-protection:firewall|network-v2|—|BLOCK|
|E003|network-protection:dns → network-protection:firewall|dns-policy-ref|—|BLOCK|
|E004|network-protection:firewall → network-protection:ready|firewall-ref|—|BLOCK|
|E005|network-protection:ready → network:protected-routes|firewall-readiness|—|BLOCK|
|E006|network:base → network:protected-routes|network-v2|—|BLOCK|
|E007|network:base → network:ready|network-v2|—|BLOCK|
|E008|network:protected-routes → network:ready|route-readiness|protected_network|BLOCK|
|E015|kms:base → network:base|key-ref|cmk_network_base|BLOCK|
|E016|access:base → network:base|identity-ref|access_network_base|BLOCK|
|E027|kms:base → network-protection:firewall|key-ref|cmk_network_protection_firewall|BLOCK|
|E028|access:base → network-protection:firewall|identity-ref|access_network_protection_firewall|BLOCK|
|E074|tfstate:bootstrap → network:base|backend-ref|s3_network|BLOCK|
|E083|tfstate:bootstrap → network-protection:dns|backend-ref|s3_network_protection|BLOCK|

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[address_plan](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/address_plan)|—|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/address_plan/tests)|
|[dns_firewall](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dns_firewall)|`aws_route53_resolver_firewall_domain_list`, `aws_route53_resolver_firewall_rule`, `aws_route53_resolver_firewall_rule_group`, `aws_route53_resolver_firewall_rule_group_association`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dns_firewall/tests)|
|[dns_firewall_policy](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dns_firewall_policy)|`aws_route53_resolver_firewall_config`, `aws_route53_resolver_firewall_domain_list`, `aws_route53_resolver_firewall_rule`, `aws_route53_resolver_firewall_rule_group`, `aws_route53_resolver_firewall_rule_group_association`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dns_firewall_policy/tests)|
|[dynamodb_gateway_endpoint](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dynamodb_gateway_endpoint)|`aws_vpc_endpoint`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/dynamodb_gateway_endpoint/tests)|
|[network_firewall](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/network_firewall)|`aws_networkfirewall_firewall`, `aws_networkfirewall_firewall_policy`, `aws_networkfirewall_logging_configuration`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/network_firewall/tests)|
|[network_firewall_deployment](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/network_firewall_deployment)|`aws_networkfirewall_firewall`, `aws_networkfirewall_logging_configuration`|[cloudwatch_logs](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cloudwatch_logs) → [監視・ログと外部通知](monitoring.md)|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/network_firewall_deployment/tests)|
|[network_firewall_policy](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/network_firewall_policy)|`aws_networkfirewall_firewall_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/network_firewall_policy/tests)|
|[network_firewall_rule_group](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/network_firewall_rule_group)|`aws_networkfirewall_rule_group`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/network_firewall_rule_group/tests)|
|[vpc](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vpc)|`aws_eip`, `aws_internet_gateway`, `aws_nat_gateway`, `aws_route`, `aws_route_table`, `aws_route_table_association`, `aws_security_group`, `aws_subnet`, `aws_vpc`, `aws_vpc_endpoint`, `aws_vpc_security_group_ingress_rule`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vpc/tests)|
|[vpc_database_tier](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vpc_database_tier)|`aws_route_table`, `aws_route_table_association`, `aws_subnet`, `aws_vpc_endpoint_route_table_association`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vpc_database_tier/tests)|
|[vpc_traffic_logs](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vpc_traffic_logs)|`aws_flow_log`, `aws_route53_resolver_query_log_config`, `aws_route53_resolver_query_log_config_association`|[cloudwatch_logs](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/cloudwatch_logs) → [監視・ログと外部通知](monitoring.md)|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/vpc_traffic_logs/tests)|
