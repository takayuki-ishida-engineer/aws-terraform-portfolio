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
| Platform node group AZs (platform root, pass 6) | one AZ (committed) | two AZs, each with a same-AZ NAT (`platform.stg.tfvars.candidate`: m6i.large 2/2/4, 50 GiB) | two AZs (`platform.prod.tfvars.candidate`: m6i.xlarge 2/2/6, 50 GiB) | `local.environment` condition in `platform/variables.tf`; zonal failure isolation needs capacity and egress in each AZ |
| Ingress subnets (`ingress_additional_subnet_keys`) | `[]` | `["private2"]` | `["private2"]` | Internal NLB in both node AZs |
| NAT gateways (network root) | one AZ (committed) | one per private AZ, same-AZ routes | one per private AZ, same-AZ routes | `local.environment` condition in `network/variables.tf`; no cross-AZ egress dependency |
| `inspection` (network root, pass 6) | null | fw1/fw2 /28 at 10.41.20.0 and 10.41.20.16, phase 1 (no endpoint map) | 10.42.20.0 and 10.42.20.16, phase 1 | `vpc/inspection.tf`; endpoints come from the network-protection root of the same environment (two-phase apply) |
| `database_tier` / `dynamodb_gateway_endpoint` (network root, pass 6) | null | 10.41.30.0/24, 10.41.31.0/24; endpoint policy limited to the ops table and automation role | 10.42.30.0/24, 10.42.31.0/24; same policy shape | Network owns subnets and endpoints; the database root consumes `network_data_tier` |
| Interface endpoints (network) | committed DEV set | 19 services (grafana-workspace omitted until Managed Grafana is selected) | 19 services | Private reachability of AWS APIs from private subnets (NAT not required for AWS APIs) |
| `instance_schedule` (developer-access, pass 6) | null (candidate: Mon-Fri 08-19 America/Toronto, grace 20 min, watchdog 15 min) | null (developer access is DEV-only by design) | null | Cost: stop the bastion outside working hours; watchdog detects drift |
| `delivery` (registry, pass 6) | null (candidate: gitops mode, `BUILD_GENERAL1_SMALL`, 20/60 min timeouts, logs 30 d) | gitops mode, CMK logs/artifacts, logs 90 d | gitops mode, CMK logs/artifacts, logs 365 d, `image-deploy` environment with required reviewers | GitHub OIDC exact subjects; deploy only signed digests; namespace-scoped EKS access entry |
| sample-api application image | built from `apps/sample-api` (placeholders pinned at adoption) | same digest promoted after verification | same digest promoted after STG | Build once, promote by digest; no per-environment rebuild |
| AppDynamics export (`apm = splunk_appdynamics`, pass 7) | route `otis_direct` (or `otig_gateway`), sampling 100 %, 2 replicas, queue 2000 | `otig_gateway`, 10 %, 2 replicas, queue 2000 | `otig_gateway`, 10 %, 3 replicas, queue 5000 | `kubernetes/gitops/alternatives/apm/appdynamics.parameters.json`; account values are external inputs |
| `event_integration_adapter` (observability, pass 7; `bmc_helix`) | null (candidate: dedupe 3600 s, redrive 5, timeout 5 s, logs 30 d) | same, CMK queue/table, logs 90 d | same, CMK, logs 365 d, table deletion protection | Endpoint, auth and mapping are BMC tenant inputs |
| `delivery.promotion` (registry, pass 7) | null (images built here) | from DEV repositories, GitHub environment `promote-stg` | from STG repositories, `promote-prod` | Build once, promote the same digest and signature |
| sample-api tracing component (pass 7) | `tracing`, `deployment.environment.name=dev` | `stg` | `prod` | `opentelemetry_adot` default true |
| Developer access image (pass 7) | AL2023 public parameter (committed); hardened image after A5 + patch 0012 | — | — | `packer/README.md` |

Module examples: `infra/modules/network_firewall_rule_group/examples/`,
`infra/modules/workload_identity/examples/`,
`infra/modules/technology_selection/examples/`.

Environment roots and remote State: [environments/](environments/README.md)
(model, STG/PROD network and platform candidates, generated registry image lock,
materializer; patch 0005 is integrated in pass 6).
OpenSearch Serverless candidates: `infra/modules/opensearch_serverless_collection/examples/`;
firewall policy candidates: `infra/modules/network_firewall_policy/examples/`.

Value classes (official source, design, real allocation, external input, safety null,
adoption pin): [settings-classification.md](settings-classification.md).
