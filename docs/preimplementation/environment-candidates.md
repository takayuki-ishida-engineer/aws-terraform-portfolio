# Environment candidates for the pre-implementation units (local branch)

DEV keeps its committed defaults: every new root input is `null` behind an M2a
null-only validation, so nothing is activated. STG and PROD have no roots yet (remote
state, accounts and CIDRs come first); their columns are candidates for those future
roots, chosen from the Technology Selection environment defaults and the module
validation. `Owner input` marks values that cannot be derived (accounts, CIDRs, keys,
external contracts); placeholders for them fail validation by design.

| Unit / input | DEV | STG | PROD | Basis |
| --- | --- | --- | --- | --- |
| `eks_cluster_addons` Pod Identity Agent / EBS CSI (platform-addons root) | null (candidate: enable with verified add-on versions) | enabled | enabled | Pod Identity is the identity model for every add-on and workload |
| `zonal_node_groups` (platform-addons root) | none | `sys` 1/1/2 per AZ, two AZs, node repair on | `sys` 1/2/3 per AZ, every active AZ, node repair on | AZ-local ASGs; always-on capacity cost per AZ |
| EBS CSI KMS key | AWS managed `aws/ebs` | customer managed | customer managed | Encryption at rest with key ownership for STG/PROD |
| `karpenter_controller` | null (candidate: zonal shift off, SQS-managed SSE) | zonal shift on, CMK queue | zonal shift on, CMK queue | Karpenter getting-started guide; queue parity with karpenter_prereqs |
| Karpenter application pool | single AZ (DEV pool) | two AZ, DoNotSchedule spread | two AZ Active-Active | `kubernetes/gitops/karpenter/application-pool.parameters.json` |
| `workload_identity` | null (candidate: Secrets Manager default key, IAM DB auth to RDS) | CMK secrets, IAM DB auth to Aurora | CMK secrets, IAM DB auth to Aurora | `relational_database` defaults (DEV RDS, STG/PROD Aurora) |
| `vault_aws_dependencies` / `vault-config` | null (`secrets_management = aws_secrets_manager`) | null | null | Vault is ALT; all defaults are Secrets Manager |
| `network_firewall_rule_group` | null (candidate HOME_NET 10.40.0.0/16, AWS owned key, capacity 1000) | Owner input CIDR | Owner input CIDR, CMK, capacity 2000 | `infra/modules/network_firewall_rule_group/examples/` |
| `network_firewall_policy` | null (candidate: strict order, drop/alert established, no managed groups, AWS owned key) | + MalwareDomains, BotNet C2 domains, CMK | + threat signatures Malware and Botnet, CMK | `infra/modules/network_firewall_policy/examples/` |
| `log_analytics_collection` (observability) | null (candidate: TIMESERIES, retention 14 d, standby off, CMK) | retention 30 d, standby on, CMK | Owner choice (retention per log policy), standby on, CMK | `opensearch_serverless_collection/examples/` dev and stg; OCU cost NOT_VERIFIED |
| `ai_search_collection` (data-warehouse) | null (candidate: VECTORSEARCH, standby off, CMK) | standby on, CMK | standby on, CMK, no index retention (`examples/prod.tfvars.example`) | `amazon_opensearch_service` vector search |
| `cloudwatch_observability_addon` | null (candidate: Application Signals on) | Application Signals off (APM datadog) | off (APM datadog) | `apm` defaults (DEV CloudWatch Application Signals, STG/PROD Datadog) |
| `amp_ingest_identity` | null (DEV `metrics_storage` self-managed Prometheus) | null (STG default self-managed Prometheus) | enabled (PROD `metrics_storage` default AMP) | `metrics_storage` defaults |
| `managed_grafana` | null | Owner choice | Owner choice | `visualization` selection |
| `log_stream_forwarder` | null (`siem = unselected`) | null | Owner selection | `siem` default `unselected` |
| sample-api replicas / HPA / PDB | 1 / 1-3 / maxUnavailable 1 | 2 / 2-6 / minAvailable 1 | 3 / 3-12 / minAvailable 2 | `kubernetes/apps/sample-api/README.md` |
| sample-api secret component | `secrets-aws` | `secrets-aws` | `secrets-aws` | `secrets_management` defaults |
| sample-api metrics component | `metrics` | `metrics` | `metrics` | `prometheus_collector` default true |

Module examples: `infra/modules/network_firewall_rule_group/examples/`,
`infra/modules/workload_identity/examples/`,
`infra/modules/technology_selection/examples/`.

Environment roots and remote State: [environments/](environments/README.md)
(model, STG/PROD network candidates, materializer and patch candidate 0005).
OpenSearch Serverless candidates: `infra/modules/opensearch_serverless_collection/examples/`;
firewall policy candidates: `infra/modules/network_firewall_policy/examples/`.
